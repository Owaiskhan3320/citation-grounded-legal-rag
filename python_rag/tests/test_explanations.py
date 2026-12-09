"""Explanation choices stay local, versioned and tied to selected evidence."""

import json
import unittest
from unittest.mock import Mock, patch

import httpx
from groq import Groq

from python_rag.answer import answer, groq_select
from python_rag.explanations import _overrides, explanation_units
from python_rag.retrieval import corpus_snapshot


class ExplanationTests(unittest.TestCase):
    def setUp(self):
        self.record = {"id": "example", "version": "2026-01-01", "title": "Example rule",
                       "section": "Rule 1", "summary": "The rule applies subject to its exception.",
                       "passages": [{"text": "The rule applies."}, {"text": "Except in the stated circumstances."}]}
        self.search = self.enterContext(patch("python_rag.answer.search", return_value=[(self.record, 0.8)]))

    def ask(self, selector):
        return answer("Explain the example rule", None, None, [], "2026-11-06", select=selector)

    def selection(self, *, identifier="E1", quote_count=2, source="S1"):
        return {"Q1": {"quotes": [{"source": "S1", "text": p["text"]}
                                   for p in self.record["passages"][:quote_count]],
                       "explanations": [{"source": source, "id": identifier, "text": "Injected text"}]}}

    def test_selected_text_is_resolved_locally_not_from_provider_prose(self):
        result = self.ask(Mock(return_value=self.selection()))
        self.assertEqual(result["parts"]["Q1"]["explanations"], [
            {"source": "S1", "id": "E1", "text": self.record["summary"]}])
        self.assertNotIn("Injected text", json.dumps(result))

    def test_an_explanation_cannot_omit_its_exception_passage(self):
        result = self.ask(Mock(return_value=self.selection(quote_count=1)))
        self.assertEqual(result["mode"], "excerpts")
        self.assertFalse(result["quotes"])

    def test_unknown_explanation_and_other_source_are_rejected(self):
        for selection in (self.selection(identifier="E99"), self.selection(source="S99")):
            with self.subTest(selection=selection):
                result = self.ask(Mock(return_value=selection))
                self.assertEqual(result["mode"], "excerpts")
                self.assertFalse(result["quotes"])

    def test_missing_explanations_do_not_fall_back_to_broad_summaries(self):
        selection = self.selection()
        selection["Q1"]["explanations"] = []
        self.assertEqual(self.ask(Mock(return_value=selection))["mode"], "excerpts")

    def test_sdk_selects_ids_in_one_call_and_keeps_both_supporting_passages(self):
        requests = []

        def complete(request):
            requests.append(request)
            payload = json.loads(json.loads(request.content)["messages"][-1]["content"])
            self.assertEqual(payload["explanations"]["S1-E1"]["passage_ids"], ["S1-P1", "S1-P2"])
            self.assertEqual(payload["questions"]["Q1"]["allowed_explanation_ids"], ["S1-E1"])
            return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {
                "role": "assistant", "content": json.dumps({"Q1": {
                    "passage_ids": ["S1-P1", "S1-P2"], "explanation_ids": ["S1-E1"]}})}}]})

        client = Groq(api_key="test-only", max_retries=0,
                      http_client=httpx.Client(transport=httpx.MockTransport(complete)))
        self.addCleanup(client.close)
        with patch("python_rag.answer.Groq", return_value=client):
            result = self.ask(lambda q, s: groq_select(q, s, api_key="test-only"))
        self.assertEqual(len(requests), 1)
        self.assertEqual(result["mode"], "grounded_quotes")
        self.assertEqual(len(result["quotes"]), 2)

    def test_every_curated_unit_references_a_real_checked_record_version(self):
        records, _ = corpus_snapshot()
        by_key = {f"{r['id']}@{r['version']}": r for r in records}
        self.assertFalse(set(_overrides()) - by_key.keys())
        for key in _overrides():
            with self.subTest(record=key):
                self.assertTrue(explanation_units(by_key[key]))

    def test_unconfigured_future_version_keeps_its_own_summary_and_passages(self):
        record = {**self.record, "id": "marketplace-seller-returns", "version": "2030-01-01"}
        self.assertEqual(explanation_units(record), [{
            "id": "E1", "text": record["summary"], "passages": [1, 2]}])

    def test_late_delivery_explanation_keeps_force_majeure_condition(self):
        records, _ = corpus_snapshot()
        record = next(r for r in records if r["id"] == "marketplace-seller-returns")
        late = next(unit for unit in explanation_units(record) if "late-delivery" in unit["text"])
        self.assertIn("force majeure", late["text"])
