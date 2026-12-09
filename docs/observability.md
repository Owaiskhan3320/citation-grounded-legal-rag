# LangSmith monitoring

Monitoring is optional. It does not change retrieval, call another model or
decide whether an answer is correct. The app still works when tracing is off,
the key is missing, the upload queue fills or LangSmith is unavailable.

## What is recorded

`python_rag/observability.py` records one legal-request trace and child spans for
pipeline loading, retrieval, Groq selection and selection validation. Metadata
is restricted to versions, source dates, record IDs, similarity scores, counts,
sanitised error categories and result status. Groq token counts are recorded
only when returned by the provider.

Questions, answers, source quotations, names, email addresses, chat history,
credentials and provider error bodies are not exported. The SDK is configured
to hide inputs and outputs and omit runtime environment information. This is
metadata-only monitoring, not anonymised conversation logging. Record IDs and
timings can still reveal usage patterns, so the workspace must remain private.

Greetings and clarification-only replies do not enter the legal pipeline and
are not traced. The request duration includes pipeline loading and answer
selection, but not browser rendering or the background telemetry upload.

## Enable it

Tracing is off by default. Add these to the existing Streamlit app's Secrets
only after deploying the instrumentation:

```toml
CONSUMER_LAW_TRACE_ENABLED = "true"
CONSUMER_LAW_ENVIRONMENT = "production"
LANGSMITH_API_KEY = "your-private-key"
LANGSMITH_TRACING = "false"
LANGSMITH_HIDE_INPUTS = "true"
LANGSMITH_HIDE_OUTPUTS = "true"
```

Keep the existing Groq configuration. Do not commit the real values. Local
execution accepts the same process environment variables. The custom opt-in
flag is required; enabling generic LangSmith auto-tracing is not necessary.
The client is pinned to the US endpoint and writes to `consumer-law-guide-ops`.

The local key used for setup was read from a separate `.env` in memory. It was
not copied into this repository or the hosted app. Adding a key locally does
not configure Streamlit Cloud.

## Dashboard

The private dashboard is named **Consumer Law Guide | Quality and Operations**.
It separates three projects:

| Project | Contents |
| --- | --- |
| `consumer-law-guide-ops` | Opt-in interactive timing and outcome metadata |
| `consumer-law-guide-eval-current` | Numeric scores from the updated saved capture |
| `consumer-law-guide-eval-baseline` | Numeric scores from the original saved capture |

Quality scores are offline DeepEval feedback, not automatic production
evaluations. Only benchmark IDs and scores are imported, without questions,
reference answers, model answers or judge explanations. The dashboard includes
answer relevance by answerability group and per-metric sample sizes. LangSmith
stores scores to four decimal places; local reports retain full precision.

Context relevance measures retrieved content relevance, not contextual
precision or recall. Faithfulness is conditional on a selected-source answer;
three updated supported parts fell back and are not scored as perfect. With
DeepEval 4.3.7, the raw toxicity metric is a non-toxicity score. The dashboard
uses `1 - raw_score` so lower toxicity is better. A partial quota-limited run
must be labelled partial, with its denominator, not reported as a full result.

These are previously used synthetic regression questions, not an independent
holdout. The judge shares the selector's provider and model family. Scores do
not establish legal correctness, completeness, privacy compliance or safety.
In particular, non-toxic text can still contain incorrect legal guidance.

Operational charts show request/stage percentiles, provider tokens, fallback
rate and provider failure rate. Interactive traffic excludes synthetic checks.
The imported local AppTest latency chart is separate from live latency.
Do not infer hosted reliability from the local benchmark.

The cost chart is a provider list-price estimate derived by LangSmith when
model pricing and token usage are available, **not an invoice**. Missing token
usage or pricing is unknown. No fabricated zero-cost model calls are inserted.

## Free-plan boundaries

Setup verified the personal Developer plan without a payment card. The
workspace was configured for 1,000 monthly traces and zero extended-retention
traces. New projects use short retention. No online evaluators, automation
rules, gateway or paid fallback were enabled.

Cloud base traces expire after 14 days. Local benchmark reports remain the
durable record. Feedback imports explicitly send
`extend_trace_retention: false` through the documented API: the pinned SDK
ignores that keyword. Do not enable annotation queues or retention-upgrading
features without reviewing their billing effect.

The uploader has one worker, an eight-request bounded queue and a 1,000-request
per-process guard. The guard resets on restart; it is not a monthly billing
limit. Account limits can take time to enforce, so retain the no-card free
account and do not treat this code as a financial guarantee. If the free quota
is exhausted, monitoring or offline judging stops; answering stays available.

## Checks

```powershell
python -m unittest discover -s python_rag/tests -v
```

Telemetry tests use mocked clients and cover disabled tracing, metadata
allowlisting, concurrent request isolation, sanitised failures, bounded queues,
SDK privacy settings and missing token usage. They make no inference calls.
A separate synthetic upload was read back from LangSmith to verify empty
inputs/outputs and linked child runs. It is excluded from interactive charts.

Official references: [data masking](https://docs.langchain.com/langsmith/mask-inputs-outputs),
[usage and retention](https://docs.langchain.com/langsmith/usage-and-billing),
[dashboards](https://docs.langchain.com/langsmith/dashboards), and
[cost tracking](https://docs.langchain.com/langsmith/cost-tracking).
