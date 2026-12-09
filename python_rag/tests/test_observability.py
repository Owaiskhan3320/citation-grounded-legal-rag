"""Telemetry must be optional, bounded and unable to upload user wording."""

from concurrent.futures import Future, ThreadPoolExecutor
import json
from threading import Barrier, BoundedSemaphore
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from python_rag import observability as obs


class ObservabilityTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict("os.environ", {"CONSUMER_LAW_TRACE_ENABLED": "false", "LANGSMITH_API_KEY": ""}))
        self.settings = {"CONSUMER_LAW_TRACE_ENABLED": "true", "LANGSMITH_API_KEY": "test-only-key"}

    def capture(self, action=None):
        with patch.object(obs, "_submit") as submit:
            with obs.request_trace(self.settings, question_chars=50):
                if action:
                    action()
            return submit.call_args.args

    def test_disabled_tracing_does_not_construct_client_or_submit(self):
        with patch.object(obs, "_client") as client, patch.object(obs, "_submit") as submit:
            with obs.request_trace():
                with obs.span("retrieval"):
                    obs.record(question="Private question")
            client.assert_not_called()
            submit.assert_not_called()

    def test_enabled_without_key_is_a_noop(self):
        with patch.object(obs, "_submit") as submit:
            with obs.request_trace({"CONSUMER_LAW_TRACE_ENABLED": "true"}):
                pass
            submit.assert_not_called()

    def test_environment_switch_is_not_shadowed_by_empty_secret_values(self):
        with patch.dict("os.environ", {"CONSUMER_LAW_TRACE_ENABLED": "true", "LANGSMITH_API_KEY": "test-only"}), patch.object(obs, "_submit") as submit:
            with obs.request_trace({"CONSUMER_LAW_TRACE_ENABLED": "", "LANGSMITH_API_KEY": ""}):
                pass
            submit.assert_called_once()

    def test_metadata_allowlist_rejects_text_secrets_and_unknown_fields(self):
        def action():
            obs.record(question="Private legal facts", api_key="lsv2_secret_canary", answer="Private answer",
                       app_version="gsk_secret_canary", question_chars=50, environment="development")
        trace, _ = self.capture(action)
        serialized = json.dumps(trace, default=str)
        self.assertNotIn("Private", serialized)
        self.assertNotIn("secret_canary", serialized)
        self.assertEqual(trace["root"]["metadata"]["question_chars"], 50)

    def test_nested_stage_restores_root_metadata(self):
        def action():
            with obs.span("retrieval", "retriever", part_id="Q1"):
                obs.record(record_ids=["consumer-rights@2020-07-20"])
            obs.record(outcome="grounded_quotes")
        trace, _ = self.capture(action)
        self.assertEqual(trace["root"]["metadata"]["outcome"], "grounded_quotes")
        self.assertEqual(trace["children"][0]["metadata"]["record_ids"], ["consumer-rights@2020-07-20"])
        self.assertIsNone(obs._active.get())
        self.assertIsNone(obs._node.get())

    def test_sdk_upload_has_empty_inputs_outputs_and_linked_children(self):
        def action():
            with obs.span("selection", "llm"):
                obs.record(ls_provider="groq", ls_model_name="openai/gpt-oss-20b")
                obs.record_usage(SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=15))
        trace, settings = self.capture(action)
        client = Mock()
        with patch.object(obs, "_client", return_value=client):
            obs._upload(trace, settings)
        root, child = [call.kwargs for call in client.create_run.call_args_list]
        self.assertEqual(root["inputs"], {})
        self.assertEqual(child["outputs"], {})
        self.assertEqual(child["parent_run_id"], root["id"])
        self.assertEqual(child["trace_id"], root["id"])
        self.assertEqual(child["extra"]["metadata"]["usage_metadata"]["total_tokens"], 15)
        self.assertIn("development", child["tags"])

    def test_unknown_usage_is_missing_not_a_fabricated_zero(self):
        trace, _ = self.capture(lambda: obs.record_usage(SimpleNamespace()))
        self.assertNotIn("total_tokens", trace["root"]["metadata"])

    def test_client_disables_io_and_runtime_collection(self):
        with patch("langsmith.Client") as factory:
            obs._client(self.settings)
        options = factory.call_args.kwargs
        self.assertTrue(options["hide_inputs"])
        self.assertTrue(options["hide_outputs"])
        self.assertTrue(options["omit_traced_runtime_info"])
        self.assertFalse(options["auto_batch_tracing"])
        self.assertEqual(options["api_url"], obs.US_ENDPOINT)
        self.assertEqual(options["retry_config"].total, 0)

    def test_two_concurrent_requests_do_not_share_metadata(self):
        barrier = Barrier(2)

        def request(number):
            with obs.request_trace(self.settings, question_chars=number):
                with obs.span("retrieval", part_id=f"Q{number}"):
                    barrier.wait(timeout=5)

        with patch.object(obs, "_submit") as submit, ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(request, (1, 2)))
        for call in submit.call_args_list:
            trace = call.args[0]
            number = trace["root"]["metadata"]["question_chars"]
            self.assertEqual(len(trace["children"]), 1)
            self.assertEqual(trace["children"][0]["metadata"]["part_id"], f"Q{number}")

    def test_negative_and_nonfinite_numbers_are_not_exported(self):
        metadata = obs.safe_metadata({"question_chars": -2, "total_tokens": True,
                                      "similarities": [float("nan"), float("inf"), 0.8]})
        self.assertEqual(metadata, {"similarities": [0.8]})

    def test_provider_error_is_sanitized_without_changing_the_exception(self):
        error = RuntimeError("Private provider text test-secret-canary")
        error.status_code = 429
        with patch.object(obs, "_submit") as submit:
            with self.assertRaises(RuntimeError) as raised:
                with obs.request_trace(self.settings):
                    with obs.span("selection", "llm"):
                        raise error
        self.assertIs(raised.exception, error)
        trace = submit.call_args.args[0]
        self.assertEqual(trace["children"][0]["error"], "http_429")
        self.assertNotIn("test-secret-canary", json.dumps(trace, default=str))

    def test_upload_failure_logs_no_exception_body_or_key(self):
        trace, settings = self.capture()
        with patch.object(obs, "_client", side_effect=RuntimeError("test-secret-canary")), self.assertLogs(obs.LOGGER, "WARNING") as logs:
            obs._upload(trace, settings)
        self.assertNotIn("test-secret-canary", " ".join(logs.output))

    def test_process_budget_drops_excess_traces(self):
        with patch.object(obs, "_pending", BoundedSemaphore(1)), patch.object(obs, "_submitted", obs.MAX_REQUESTS_PER_PROCESS), patch.object(obs, "_executor") as executor:
            obs._submit({}, self.settings)
            executor.submit.assert_not_called()
            self.assertTrue(obs._pending.acquire(blocking=False))

    def test_full_queue_drops_without_blocking(self):
        semaphore = BoundedSemaphore(1)
        semaphore.acquire()
        with patch.object(obs, "_pending", semaphore), patch.object(obs, "_executor") as executor, self.assertLogs(obs.LOGGER, "WARNING"):
            obs._submit({}, self.settings)
            executor.submit.assert_not_called()

    def test_completed_upload_releases_queue_and_future(self):
        future = Future()
        future.set_result(None)
        with patch.object(obs, "_pending", BoundedSemaphore(1)), patch.object(obs, "_submitted", 0), patch.object(obs, "_futures", set()), patch.object(obs, "_executor") as executor:
            executor.submit.return_value = future
            obs._submit({}, self.settings)
            self.assertFalse(obs._futures)
            self.assertTrue(obs._pending.acquire(blocking=False))
            self.assertTrue(obs.flush())

    def test_result_records_fallback_and_partial_counts_not_the_answer(self):
        result = {"mode": "partial", "diagnostic": "HTTP 429", "parts": {
            "Q1": {"quotes": [], "limit": None}, "Q2": {"quotes": [], "limit": "outside"}}}
        trace, _ = self.capture(lambda: obs.record_result(result))
        self.assertEqual(trace["root"]["metadata"]["outcome"], "fallback")
        self.assertEqual(trace["root"]["metadata"]["limited_parts"], 1)


if __name__ == "__main__":
    unittest.main()
