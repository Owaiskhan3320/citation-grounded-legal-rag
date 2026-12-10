# Consumer Law Guide

Citation-Grounded Legal RAG for Indian Consumers

Ask about refunds, misleading offers, hidden charges or filing a consumer complaint in India. The guide searches selected official provisions and shows them with a short explanation and a link to the original text.

**[Open the live demo](https://citation-grounded-legal-rag-zjsgsuk3a4u9glebbs7xnp.streamlit.app/)**

The demo runs on free hosting. If it is asleep, use the wake button and allow time for startup.

This is a research project, not legal advice. Answers can be incomplete or wrong. The sources are shown so you can check them yourself.

## Try These

- My shopping app approved a refund. Is there a fixed payment deadline?
- Can a website add a paid option I never selected?
- Where can I file a consumer complaint online?

## How It Works

**Stack:** Python, Streamlit, MiniLM embeddings, FAISS, Groq, DeepEval and optional LangSmith monitoring.

```text
Question
  -> Split into parts and check scope
  -> Section/rule lookup, or MiniLM embeddings + FAISS search
  -> Similarity threshold
  -> Groq selects passage and explanation IDs
  -> App validates the selections
  -> Explanation and official sources
```

1. Explicit section and rule references use direct lookup. Other questions use MiniLM embeddings and FAISS cosine-similarity search. If the match is too weak, the app declines to provide a source-backed answer. The corpus might still contain a useful source that retrieval missed.
2. Groq selects supporting passage and explanation IDs from the candidates. The app checks that the IDs are allowed for that question part and that each selected explanation has its required supporting passages.
3. Explanation text comes from source-checked text stored in the repository, not unrestricted model-written prose. If selection fails, retrieved excerpts are labelled as unverified candidates.

This design limits what the model can write, but makes answers less flexible than free-form generation. A citation shows where the text came from. It does not mean the answer is complete or correct.

## Data and Coverage

The corpus contains 96 dated record versions covering selected provisions from the Consumer Protection Act, E-Commerce Rules, advertising and dark-pattern guidelines, Consumer Commission jurisdiction rules, and official National Consumer Helpline and e-Jagriti guidance.

Records include official wording, source links, page references where available, and effective dates. The guide selects applicable versions among the records it contains; it does not check for later amendments missing from the corpus. The embedding model is not fine-tuned on these records.

The guide does not predict judgments, file complaints or verify individual case outcomes. Banking, privacy, food-label rules and foreign law are outside its indexed coverage.

## Evaluation

The test sets below have different questions, application versions and purposes. Their results should not be combined into one accuracy figure.

### New Synthetic Questions: One Attempt Each

The application was frozen at commit `f634d69` before 25 new questions were submitted once each through Streamlit's built-in test runner (AppTest), running locally, on 10 December 2026.

| Question Type | Questions | Pass | Partial | Fail |
| --- | ---: | ---: | ---: | ---: |
| Fully supported by the sources | 12 | 4 | 2 | 6 |
| Mixed supported/unsupported requests | 8 | 5 | 1 | 2 |
| Unsupported by the sources | 5 | 4 | 1 | 0 |
| **Total** | **25** | **13** | **4** | **8** |

- Questions and grades used agent-assisted source review, not independent human or professional legal review. This was not a random sample of real consumer requests.
- One failure was a provider rate-limit error (HTTP 429). It counts as a fail because the requested answer was unavailable, not because a wrong legal answer was shown.
- All 13 unsupported parts were declined. A pass can include a correct refusal.
- Several supported questions were missed or omitted important conditions.
- The unsupported partial result (F25) declined both requests but incorrectly claimed that part had been verified. That message was fixed after the run. The original grade stands; no rerun was presented as a new unseen improvement.

[Questions, protocol, captured answers and case review](docs/evaluation/new-synthetic-questions-2026-12.md).

### Earlier Evaluations

- **Hosted holdout, earlier release:** 25 questions produced 18 passes, 5 partial results and 2 failures. This is a separate question set and application version. [Report](docs/evaluation/guide-holdout-v1-results.md).
- **Historical retrieval-only public scenarios:** Of 20 web-derived scenarios, 15 contained supported requests. MiniLM found at least one labelled evidence group in 8/15 and all labelled groups in 4/15. This was not the current full Python app, and the labels have documented limitations. [Report](docs/evaluation/public-questions-2026-11-02.md).

Earlier development experiments compared keyword, BM25 and MiniLM retrieval. The Python FAISS comparison reused the saved keyword/BM25 baselines. See the [original comparison](docs/evaluation/retrieval-comparison-2026-11-02.md) and [Python results](python_rag/README.md#week-2-development-comparison).

### DeepEval Regression: 50 Questions

Both runs used the same 50 previously used questions and the same judge settings: DeepEval 4.3.7 with `openai/gpt-oss-120b`. The recorded answers differ between runs. The judge shares a provider and model family with the `openai/gpt-oss-20b` selector, so the scores are not independent legal validation.

**Original recorded answers: all four metrics completed**

| Metric | Mean | Scored Sample |
| --- | ---: | --- |
| Answer relevancy | 0.5823 | 50 questions |
| Contextual precision | 0.9167 | 42 supported parts |
| Contextual recall | 0.9921 | 42 supported parts |
| Faithfulness | 0.9226 | 42 selected-source parts |

The high contextual recall describes this reused, source-labelled set, not performance on unfamiliar consumer problems. These are the original run's results, not measurements of the updated answers.

**Updated recorded answers: completed metrics**

| Metric | Mean | Scored Sample |
| --- | ---: | --- |
| Answer relevancy | 0.5827 | 50 questions |
| Faithfulness | 0.9231 | 39 selected-source parts |

Three other supported parts fell back and were excluded from faithfulness, not counted as perfect answers. Contextual precision and recall were not rerun on this capture.

**Updated answer relevancy by source coverage**

| Question Group | Answer Relevancy | Questions |
| --- | ---: | ---: |
| Fully answerable | 0.8946 | 28 |
| Mixed requests | 0.3403 | 12 |
| Unsupported | 0.0000 | 10 |

In this capture, the judge assigned zero relevance to the unsupported refusal answers. Refusal behaviour is assessed separately. Mixed-request relevance remains a weakness.

Supplementary contextual-relevance and toxicity runs are incomplete and are not included as final results here. Their partial scores and the completed runs are documented in the [DeepEval report](docs/evaluation/deepeval-2026-12.md), with [raw scores and capture artifacts](evaluation/release-2026-12).

## Operations

These measurements come from the new 25-question local test, before the coverage-message fix. Warm request times exclude model startup and pacing between questions; they are not hosted browser latency.

| Measure | Recorded Result |
| --- | --- |
| Warm request latency, p50 | 2.109 seconds |
| Warm request latency, p95 | 3.144 seconds |
| Groq selector attempts | 22 across 25 questions, including the failed attempt |
| Provider failures | 1 HTTP 429 across 25 questions |
| Application exceptions | 0 across 25 questions |
| Hosted cold-start time and uptime | Not measured |
| Application tokens per question | Not recorded |
| Actual cost per question | Not measured |

The run used existing Groq Free quota, with no new judge calls, paid fallback or billing changes. Judge usage is separate from application usage, and token-price estimates are not invoices. See the [recorded run](evaluation/prospective-v1/summary.json) and [security and operations report](docs/evaluation/security-and-operations.md).

## Known Limitations

- Multi-part questions can be declined incorrectly, repeat explanations or omit important conditions even when supporting sources exist.
- Follow-ups use bounded, rule-based context, not general conversational memory. Ask a standalone question when the topic is unclear.
- Free hosting can sleep, and provider quotas can interrupt selection. There is no uptime guarantee.
- Redaction covers only some personal details. Avoid entering private case information.

## Run Locally

Use Python 3.12. These commands are for PowerShell:

```powershell
git clone https://github.com/Owaiskhan3320/citation-grounded-legal-rag.git
cd citation-grounded-legal-rag
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r python_rag/requirements.txt
$env:GROQ_API_KEY = "your-groq-api-key"
python -m streamlit run python_rag/guide_app.py
```

Without a Groq key, the app can display candidate excerpts. The first model load may download MiniLM if it is not cached. Keep real keys in environment variables or Streamlit Secrets and never commit them.

## Tests

With the application dependencies installed and the virtual environment active:

```powershell
python -m pip install -r requirements-dev.txt
python scripts/validate_corpus.py
python -m unittest discover -s tests -v
python -m unittest discover -s python_rag/tests -v
python -m ruff check python_rag scripts tests --select E9,F63,F7,F82
```

Tests use mocked providers and require no inference calls or embedding downloads. They include 15 targeted checks for invalid IDs, changed quotations, injection fixtures, provider failures, redaction, input limits and session isolation. Published evaluation artifacts also have offline hash and score-integrity checks.

These checks are not a security audit. The [security and operations report](docs/evaluation/security-and-operations.md) separates their scope from historical local latency measurements.

## How This Was Built

I chose a narrow Indian consumer-law scope and a Python-based retrieval pipeline. An AI coding assistant helped with implementation, tests, documentation and source-based evaluation. I checked the demo's visible answers during development; detailed source checks and grading were agent-assisted, not independent legal review.

## Documentation

[Deployment](docs/deployment.md) · [Source data](docs/source-data.md) · [Monitoring](docs/observability.md) · [Evaluation reports](docs/evaluation/README.md)

Report reproducible problems through [GitHub Issues](https://github.com/Owaiskhan3320/citation-grounded-legal-rag/issues), without including private case details.

**For research and education only. Not legal advice.**
