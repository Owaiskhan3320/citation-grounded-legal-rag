"""Optional, metadata-only request tracing. No user text leaves through this module."""

from concurrent.futures import ThreadPoolExecutor, wait
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from functools import wraps
import logging
import math
import os
import re
from threading import BoundedSemaphore, Lock
from time import perf_counter
from uuid import uuid4


LOGGER = logging.getLogger(__name__)
_active = ContextVar("consumer_law_trace", default=None)
_node = ContextVar("consumer_law_span", default=None)
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="consumer-law-telemetry")
_pending = BoundedSemaphore(8)
_lock = Lock()
_submitted = 0
_futures = set()
MAX_REQUESTS_PER_PROCESS = 1000
US_ENDPOINT = "https://api.smith.langchain.com"
TEXT_FIELDS = {"app_version", "corpus_version", "prompt_version", "instrumentation_version", "source_as_of", "environment", "traffic_kind",
               "part_id", "outcome", "error_category", "ls_provider", "ls_model_name"}
COUNT_FIELDS = {"question_chars", "request_parts", "selected_parts", "limited_parts",
                "input_tokens", "output_tokens", "total_tokens"}
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:@-]{0,119}\Z")


def safe_metadata(values):
    clean = {}
    for key, value in values.items():
        if key in TEXT_FIELDS and isinstance(value, str) and IDENTIFIER.fullmatch(value):
            if not value.startswith(("gsk_", "lsv2_", "sk-")):
                clean[key] = value
        elif key in COUNT_FIELDS and type(value) is int and value >= 0:
            clean[key] = value
        elif key == "record_ids" and isinstance(value, list):
            clean[key] = [item for item in value[:24] if isinstance(item, str) and IDENTIFIER.fullmatch(item)
                          and not item.startswith(("gsk_", "lsv2_", "sk-"))]
        elif key == "similarities" and isinstance(value, list):
            clean[key] = [float(item) for item in value[:24]
                          if type(item) in (int, float) and math.isfinite(item)]
    return clean


def record(**metadata):
    node = _node.get()
    if node is not None:
        node["metadata"].update(safe_metadata(metadata))


def record_usage(usage):
    if usage is not None:
        record(input_tokens=getattr(usage, "prompt_tokens", None),
               output_tokens=getattr(usage, "completion_tokens", None),
               total_tokens=getattr(usage, "total_tokens", None))


def error_category(error):
    status = getattr(error, "status_code", None)
    if type(status) is int and 400 <= status < 600:
        return f"http_{status}"
    if isinstance(error, (TimeoutError, OSError)):
        return "connection_or_timeout"
    if isinstance(error, (ValueError, KeyError, TypeError, AttributeError)):
        return "invalid_selection"
    return "internal_error"


@contextmanager
def span(name, run_type="chain", **metadata):
    trace = _active.get()
    if trace is None:
        yield
        return
    node = {"id": uuid4(), "name": name, "run_type": run_type,
            "start_time": datetime.now(timezone.utc), "metadata": safe_metadata(metadata), "error": None}
    token = _node.set(node)
    try:
        yield
    except BaseException as error:
        node["error"] = error_category(error)
        node["metadata"]["error_category"] = node["error"]
        raise
    finally:
        node["end_time"] = datetime.now(timezone.utc)
        trace["children"].append(node)
        _node.reset(token)


def observe(name, run_type="chain"):
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            with span(name, run_type):
                return function(*args, **kwargs)
        return wrapped
    return decorate


def _client(settings):
    from langsmith import Client
    from urllib3.util.retry import Retry

    return Client(api_url=US_ENDPOINT, api_key=settings["LANGSMITH_API_KEY"],
                  auto_batch_tracing=False, timeout_ms=1000, retry_config=Retry(total=0),
                  hide_inputs=True, hide_outputs=True, omit_traced_runtime_info=True)


def _upload(trace, settings):
    client = None
    try:
        client = _client(settings)
        root = trace["root"]
        root_order = root["start_time"].strftime("%Y%m%dT%H%M%S%fZ") + str(root["id"])
        for node in [root, *trace["children"]]:
            metadata = {**root["metadata"], **node["metadata"]}
            usage = {key: metadata.pop(key) for key in ("input_tokens", "output_tokens", "total_tokens")
                     if key in metadata}
            if usage:
                metadata["usage_metadata"] = usage
            child = node is not root
            order = root_order + "." + node["start_time"].strftime("%Y%m%dT%H%M%S%fZ") + str(node["id"]) if child else root_order
            client.create_run(name=node["name"], run_type=node["run_type"], id=node["id"],
                              inputs={}, outputs={}, start_time=node["start_time"], end_time=node["end_time"],
                              project_name=settings["LANGSMITH_PROJECT"], trace_id=root["id"],
                              parent_run_id=root["id"] if child else None, dotted_order=order,
                              error=node["error"], extra={"metadata": metadata},
                              tags=["consumer-law", metadata.get("environment", "development"),
                                    metadata.get("traffic_kind", "interactive")])
    except Exception:
        LOGGER.warning("Observability upload unavailable; the answer is unaffected.")
    finally:
        if client is not None and hasattr(client, "session"):
            client.session.close()


def _submit(trace, settings):
    global _submitted
    if not _pending.acquire(blocking=False):
        LOGGER.warning("Observability queue full; trace omitted.")
        return
    with _lock:
        if _submitted >= MAX_REQUESTS_PER_PROCESS:
            _pending.release()
            return
        _submitted += 1
    try:
        future = _executor.submit(_upload, trace, settings)
        with _lock:
            _futures.add(future)
        def finished(done):
            with _lock:
                _futures.discard(done)
            _pending.release()
        future.add_done_callback(finished)
    except Exception:
        _pending.release()
        LOGGER.warning("Observability scheduling unavailable; the answer is unaffected.")


@contextmanager
def request_trace(settings=None, *, question_chars=0):
    config = dict(settings or {})
    enabled = str(config.get("CONSUMER_LAW_TRACE_ENABLED") or os.environ.get("CONSUMER_LAW_TRACE_ENABLED", "false")).lower() == "true"
    key = config.get("LANGSMITH_API_KEY") or os.environ.get("LANGSMITH_API_KEY", "")
    if not enabled or not key:
        yield
        return
    config["LANGSMITH_API_KEY"] = key.strip()
    config["LANGSMITH_PROJECT"] = "consumer-law-guide-ops"
    metadata = safe_metadata({"app_version": "explanation-selection-v1", "corpus_version": "consumer-law-v1",
                              "instrumentation_version": "metadata-tracing-v1",
                              "prompt_version": "explanation-selection-v1", "question_chars": question_chars,
                              "environment": config.get("CONSUMER_LAW_ENVIRONMENT") or os.environ.get("CONSUMER_LAW_ENVIRONMENT", "development"),
                              "traffic_kind": "interactive"})
    trace = {"root": {"id": uuid4(), "name": "consumer-law-request", "run_type": "chain",
                      "start_time": datetime.now(timezone.utc), "metadata": metadata, "error": None}, "children": []}
    active, node = _active.set(trace), _node.set(trace["root"])
    start = perf_counter()
    try:
        yield
    except BaseException as error:
        trace["root"]["error"] = error_category(error)
        raise
    finally:
        trace["root"]["end_time"] = datetime.now(timezone.utc)
        trace["root"]["elapsed_seconds"] = perf_counter() - start
        _node.reset(node)
        _active.reset(active)
        _submit(trace, config)


def record_result(result):
    parts = list(result["parts"].values())
    mode = result["mode"]
    record(outcome="fallback" if result.get("diagnostic") or mode == "excerpts" else mode,
           request_parts=len(parts), selected_parts=sum(bool(p["quotes"]) for p in parts),
           limited_parts=sum(bool(p["limit"]) for p in parts))


def flush(timeout=5):
    """Wait for already queued metadata uploads in CLI checks, never in an answer."""
    with _lock:
        pending = tuple(_futures)
    return not wait(pending, timeout=timeout).not_done if pending else True
