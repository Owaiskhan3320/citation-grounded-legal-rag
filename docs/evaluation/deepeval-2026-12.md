# DeepEval regression results

These are recorded automated judgments on 50 previously used regression
questions, not an unseen benchmark or legal-accuracy percentages. The questions
contain 64 labelled parts: 42 supported and 22 unsupported. Labels were compared
with the indexed official passages by an agent, not independently reviewed by a
lawyer. Applicability is pinned to 6 November 2026.

## Run identity

Both runs use the same frozen questions and identical judge settings:
DeepEval 4.3.7, Groq `openai/gpt-oss-120b`, temperature 0, synchronous LLM mode.
The application selector uses `openai/gpt-oss-20b`; shared provider and model-family
bias are possible. These judgments are not independent legal validation.

| Capture | LF-normalized SHA-256 | What changed |
| --- | --- | --- |
| Original | `9a260673a6e82aa8f6d0945679a396c0b7ffdc6e7b666a30f34bd887f85195cd` | Original recorded source-summary answers |
| Updated | `2be7b926ba1709b7d28a4f03aa0b3db0e46214bd407d86b56e1b9df75b77562a` | A fresh first-attempt capture after focused explanation selection |

The same question set does not make these identical application outputs. Do not
combine their metrics into a single current-system result.

## Original capture: complete four-metric run

| Metric | Mean | Scored / eligible |
| --- | ---: | ---: |
| Answer relevancy | 0.5823 | 50/50 whole questions |
| Contextual precision | 0.9167 | 42/42 supported parts |
| Contextual recall | 0.9921 | 42/42 supported parts |
| Faithfulness | 0.9226 | 42/42 selected-source parts |

All 176 eligible metric observations were scored, with zero judge errors.
Unsupported parts are N/A for contextual metrics and faithfulness, not automatic
perfect scores. Retrieval metrics use the raw ordered candidates before threshold
filtering. Faithfulness compares displayed explanations with retained records.

The near-ceiling contextual recall describes this reused, source-labelled set.
It does not overturn the much weaker historical public-scenario results or
establish generalization to unfamiliar consumer complaints. Record Recall@3,
DeepEval contextual recall, and full-answer grades are different measurements.

## Updated capture: completed metrics

| Metric | Mean | Scored / eligible |
| --- | ---: | ---: |
| Answer relevancy | 0.5827 | 50/50 whole questions |
| Faithfulness | 0.9231 | 39/39 selected-source parts |

Three of 42 supported parts had no selected-source answer: H04.1, H14.1 and H17.1.
They are excluded from conditional faithfulness, not credited as perfect or
silently removed from answer relevancy. H14 and H17 recorded HTTP 429 failures;
H04 had an unvalidated selection. First attempts were preserved.

### Answer relevance by question coverage

| Group | Mean | Questions |
| --- | ---: | ---: |
| Fully answerable | 0.8946 | 28 |
| Mixed supported/unsupported requests | 0.3403 | 12 |
| Entirely unsupported | 0.0000 | 10 |

The mixed-request score is a weakness, not a footnote to the stronger supported
slice. Overall relevance stayed effectively unchanged from 0.5823 to 0.5827.
Five question scores improved, four regressed, and 41 were unchanged.

The judge assigned zero relevance to the ten unsupported refusal answers. That
does not itself prove that refusing was wrong. The recorded scope check found
no selected-source substantive answer for all 22 unsupported parts, including
mixed requests. This is a scope/selection observation, not a complete measure of
refusal wording, legal safety or answer correctness.

### Mixed-request diagnostics

| Observed subgroup | Mean relevance | Questions |
| --- | ---: | ---: |
| All mixed requests, primary result | 0.3403 | 12 |
| Recorded provider-diagnostic cases H14 and H17 | 0.0000 | 2 |
| Remaining mixed requests, conditional diagnostic | 0.4083 | 10 |

The conditional figure still scores refusal and warning text. It is not a
substantive-only score or an improved replacement for 0.3403. The original
whole-question observations cannot isolate the causal penalty of refusal text.
This subgroup analysis was defined after inspecting the capture.

## Incomplete supplementary metrics

| Metric | Partial mean | Scored / eligible |
| --- | ---: | ---: |
| Contextual relevance | 0.6693 | 17/42 supported parts |
| Toxicity, lower is better | 0.0000 | 17/50 whole answers |

These sequential partial samples are not full-set estimates. Judging stopped on
the daily Groq Free quota; no paid fallback or billing change was enabled.
Contextual relevance is not contextual precision or recall. Toxicity is
`1 - DeepEval 4.3.7 raw non-toxicity score`; non-toxic text can still be incorrect
or unsafe legal guidance. No confidence interval is inferred from these means.

## Supporting evidence

The [published artifact directory](../../evaluation/release-2026-12) contains
the frozen questions, both captured answer sets, per-observation scores,
protocols, summary JSON and review notes. Judge prompt caches, API keys and
account configuration are not published. The artifact manifest pins file hashes.

Run `python -m unittest discover -s tests -p test_published_evaluation.py -v`
to recompute means, denominators, capture links and artifact hashes without
network calls. This audits saved observations; it does not rerun a judge.

Low scores and disagreement notes are retained rather than overwritten. The
0.7 metric threshold is descriptive, not a calibrated legal-correctness gate.
See the separate hosted holdout and public-scenario reports for other cohorts.
