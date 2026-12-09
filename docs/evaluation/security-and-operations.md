# Security and operational checks

These checks exercise validation and failure-handling boundaries. They are not
a penetration test, legal-safety certification, hosted load test or uptime SLA.

## Targeted automated tests

The original offline run on 8 December 2026 passed 15/15 tests with zero outbound
network attempts and no new inference calls. The same assertions are now included
in `python_rag/tests/test_security_boundaries.py` and run with the application CI.

Coverage includes unknown passage IDs, changed quotations, cross-question source
reuse, direct and source-embedded injection fixtures, malformed JSON, timeouts,
HTTP 429/403/500, a fake secret canary, email/phone redaction, blank/oversized input,
and separate Streamlit session/reset state. Providers use mocked transports.
TCP connections, DNS and UDP sends are blocked within these test fixtures.

Run from the repository root:

```bash
python -m unittest discover -s python_rag/tests -p test_security_boundaries.py -v
```

A fabricated quotation being rejected does not prove a live model will ignore
every attack. A valid passage ID can still refer to irrelevant or malicious
content. Regex redaction does not remove every name or private fact. Session
checks use two AppTest sessions, not a concurrent deployed stress test.

## Recorded local performance

These figures reuse the original 50-question local Streamlit AppTest capture,
with the model/index loaded and requests submitted one at a time. They do not
describe the updated capture or hosted browser performance.

| Request group | Requests | p50 seconds | p95 seconds |
| --- | ---: | ---: | ---: |
| All requests | 50 | 1.247 | 2.807 |
| Fully answerable | 28 | 1.355 | 2.812 |
| Mixed requests | 12 | 1.410 | 2.807 |
| Unsupported | 10 | 0.048 | 1.139 |
| Provider called | 41 | 1.359 | 2.807 |

p50 is the median; p95 uses nearest rank. Fast refusals are not representative of
source-backed answer latency. Cold startup, peak memory, sustained throughput and
hosted uptime were not measured in this capture.

There were zero application exceptions and zero selector diagnostics in that
original capture. The updated capture separately contains three selector
diagnostics; it must not inherit the original run's zero-failure claim. Simulated
fault handling also does not establish that real providers never fail.

## Monitoring and cost

Optional LangSmith tracing records stage timings, result categories and provider
usage when returned. It sends empty inputs/outputs and restricts metadata fields;
configuration and tests are described in [observability](../observability.md).
Offline benchmark scores are kept separate from interactive operations.

Historical application token usage was not recorded. Judge-token logs are not
cost per user answer. LangSmith list-price estimates are not invoices, and
missing usage is unknown. Free hosting/provider quotas can interrupt service;
no continuous-availability guarantee is claimed.

The [saved structured report](../../evaluation/release-2026-12/security/summary.json)
and [test observations](../../evaluation/release-2026-12/security/tests.json) retain
the original run's measurements and scope. The tracked-tree key scan did not
cover Git history, arbitrary secret formats or hosting-account permissions.
