# Citation-Grounded Legal RAG

[Open the Consumer Law Guide](https://citation-grounded-legal-rag-zjsgsuk3a4u9glebbs7xnp.streamlit.app/) · Streamlit demo

A Python research tool for Indian consumer-law questions about refunds, misleading offers, hidden charges, and complaints. It searches selected official sources and displays source-backed explanations with links to the original wording. Answers can be incomplete; the linked evidence is there for readers to check.

If the demo is asleep, use the wake button and allow time for startup.

## How It Works

```text
Question → Scope checks and question parts
         → Provision lookup OR MiniLM embeddings + FAISS search
         → Similarity threshold → Groq evidence selection
         → Selection validation → Explanation and official sources
```

Explicit section and rule references use direct lookup. Other questions use normalized MiniLM embeddings and exact FAISS cosine search. Groq selects passage and explanation IDs; the app validates them and resolves the explanation text locally instead of accepting unrestricted model-written answers. This checks provenance, not completeness or legal correctness. Candidate-only fallbacks are labelled separately.

**Stack:** Python, Streamlit, Sentence Transformers (`all-MiniLM-L6-v2`), FAISS, Groq (`openai/gpt-oss-20b`), DeepEval, and optional LangSmith monitoring.

## Source Coverage

Selected provisions from the Consumer Protection Act, E-Commerce Rules, advertising and dark-pattern guidelines, Consumer Commission jurisdiction rules, and official NCH/e-Jagriti guidance. The corpus contains 96 dated record versions with official links, source excerpts and applicability dates. It is a curated reference collection, not a fine-tuned model or a complete collection of Indian law.

Try: "My shopping app approved a refund. Is there a fixed payment deadline?" or "Can a website add a paid option I never selected?"

## Evaluation

### Prospective Test: 25 New Scenarios

The app was frozen at `f634d69` before one local Streamlit AppTest submission per question on 10 December 2026. These are agent-authored, source-reviewed synthetic scenarios, not an independent human holdout or random sample of consumers.

| Source Coverage | Questions | Pass | Partial | Fail |
| --- | ---: | ---: | ---: | ---: |
| Fully supported | 12 | 4 | 2 | 6 |
| Mixed supported/unsupported requests | 8 | 5 | 1 | 2 |
| Unsupported | 5 | 4 | 1 | 0 |
| **Total** | **25** | **13** | **4** | **8** |

All 13 unsupported parts were declined, but several supported requests were missed or lacked important qualifications. One failure was an HTTP 429. A pass can include a correct refusal; these counts are not legal-accuracy percentages.

A misleading partial-verification message was fixed after this capture and covered by mocked regression tests. The original grade was retained; the set was not rerun or claimed as a new unseen improvement. [Protocol, answers and case review](docs/evaluation/prospective-2026-12.md).

### Earlier Hosted Holdout

A separate 25-question hosted test on an earlier release recorded **18 passes, 5 partial results and 2 failures**. Its questions, release and grading context differ from the prospective test above. [Hosted holdout report](docs/evaluation/guide-holdout-v1-results.md).

### DeepEval Regression

The updated saved capture used 50 previously used questions and the Groq `openai/gpt-oss-120b` judge with DeepEval 4.3.7. These are automated judgments, not independent legal review.

| Metric / Question Group | Mean | Scored Sample |
| --- | ---: | --- |
| Answer relevancy, overall | 0.5827 | 50 questions |
| Answer relevancy, fully answerable | 0.8946 | 28 questions |
| Answer relevancy, mixed requests | 0.3403 | 12 questions |
| Answer relevancy, unsupported | 0.0000 | 10 questions |
| Faithfulness, selected-source answers | 0.9231 | 39 parts |

Three supported parts fell back and were excluded from conditional faithfulness, not counted as perfect. The judge scored unsupported refusal text as zero relevance; refusal behaviour must be assessed separately. The selector and judge share a model family. Original-capture contextual precision/recall and incomplete supplementary metrics are kept separate in the [full DeepEval report](docs/evaluation/deepeval-2026-12.md), with [raw artifacts](evaluation/release-2026-12).

### Historical Public Scenarios

An earlier retrieval-only check used 20 web-derived scenarios, 15 with some supported evidence. MiniLM found at least one labelled evidence group in **8/15** and all labelled groups in **4/15**. This was not the current full Python application, and the evidence labels have documented limitations. [Public-scenario results](docs/evaluation/public-questions-2026-11-02.md).

## Run Locally

Use Python 3.12 in an activated virtual environment. From PowerShell:

```powershell
git clone https://github.com/Owaiskhan3320/citation-grounded-legal-rag.git
cd citation-grounded-legal-rag
python -m pip install -r python_rag/requirements.txt
$env:GROQ_API_KEY = "your-groq-api-key"
python -m streamlit run python_rag/guide_app.py
```

Without a Groq key, the app can display candidate excerpts. The first model load may download MiniLM. Keep real keys in environment variables or Streamlit Secrets, never in commits. See [deployment instructions](docs/deployment.md).

## Tests and Monitoring

```bash
python -m pip install -r requirements-dev.txt
python scripts/validate_corpus.py
python -m unittest discover -s tests -v
python -m unittest discover -s python_rag/tests -v
python -m ruff check python_rag scripts tests --select E9,F63,F7,F82
```

Unit tests use mocked providers and require no inference calls or embedding downloads. Published score counts, capture fingerprints and artifact hashes have offline integrity tests. The [security and operations report](docs/evaluation/security-and-operations.md) documents 15 targeted boundary tests and separately labelled historical local latency, not a penetration test or hosted SLA. Optional [LangSmith monitoring](docs/observability.md) records operational metadata without uploading question or answer text.

## Known Limitations

- Multi-part questions can produce false declines, repeated explanations, or omitted conditions even when relevant sources exist. A valid citation is not proof of a complete answer.
- Follow-up context is bounded and heuristic, not general conversational memory. Ambiguous follow-ups may need a standalone question.
- The guide does not predict judgments, file complaints, or verify individual case outcomes. Banking, privacy, food-label rules and foreign law are outside its indexed coverage.
- Free hosting can sleep, and provider quotas can interrupt selection. No continuous-availability guarantee is claimed. Redaction is limited; avoid entering private case details.

For reproducible problems, use [GitHub Issues](https://github.com/Owaiskhan3320/citation-grounded-legal-rag/issues). See the [evaluation index](docs/evaluation/README.md) for other recorded runs; results belong to the version and question set named in each report.

**For research and education only. Not legal advice.**
