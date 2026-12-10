# New synthetic consumer-law questions

25 new agent-authored synthetic scenarios were frozen before any application submission on 10 December 2026.
The author used indexed source wording without reading application routing rules or previous performance outcomes.
This is a purposive source-based check, not an independent human holdout, random public sample or legal review.

## First-attempt results

| Source coverage | Questions | Pass | Partial | Fail |
| --- | ---: | ---: | ---: | ---: |
| answerable | 12 | 4 | 2 | 6 |
| partly_answerable | 8 | 5 | 1 | 2 |
| unsupported | 5 | 4 | 1 | 0 |
| Total | 25 | 13 | 4 | 8 |

Grades assess the displayed answers against frozen required points and critical errors; a pass may be a correct refusal.
Noncritical omissions or confusing extra material can be partial. False declines, material unsupported answers, and missing critical qualifications fail.
The worst requested part determines the case result. Valid alternative supporting passages may justify an answer even when they differ from a preferred gold record.

Unsupported parts: 13/13 explicitly declined; 0 substantively answered.
Provider diagnostics: 1; application exceptions: 0.
F18's first HTTP 429 response remains a failed end-to-end attempt caused by availability, not a demonstrated legal hallucination.
Later unsubmitted cases resumed after the pause; no completed case was replaced by a later answer.

## Failure patterns

Four cases falsely declined source-supported core content (F02, F03, F04 and
F11). F06, F09 and F16 were graded as missing critical consent, due-diligence or
adequate-supply qualifications. These are material completeness findings, not
evidence that the model invented a numeric deadline or fabricated a quotation.
F18 is a separate provider-availability failure. Other partial results concern
missing practical details, an implicit disclaimer explanation and a misleading
coverage heading. The per-case review records which judgments are debatable.

This release fixes only the deterministic coverage-heading bug. It does not
claim to repair the broader retrieval/completeness gap. Those failures remain
visible; tuning on these questions would require a separate untouched test to
support any later generalization claim.

## Setup and limits

Frozen application: `f634d694a40771be49cecff962c44fe68e4b4dcd`. Date selection: `2026-12-10`; this is not certification of current law.
Real local Streamlit AppTest, cached pinned MiniLM, existing FAISS index, top-3 candidates and the unchanged similarity threshold.
Groq used the existing Free selector key. No new LLM judge, model download, billing change or paid fallback was used; tracing was disabled.
Each question started a new chat. This does not evaluate multi-turn follow-ups, concurrent users, cold starts or hosted uptime.
Raw clause splitting and question-part counts are retained. Case grades use the complete displayed answer, not an assumption that runtime clauses map one-to-one to gold parts.

Warm local request latency: p50 2.109s; p95 3.144s. Startup and pacing are excluded.

## Post-run fix

F25 declined both unindexed requests but claimed partial verification in its heading. The original partial grade is preserved.
A small display-only fix now requires a selected quote before showing that claim. Generic mocked tests cover provider failure and unvalidated selections.
No retriever, model, threshold, corpus or question-specific scope rule was changed. This test is now regression data; the fix was not rescored or advertised as a fresh holdout improvement.

## Case review

| Case | Grade | Observation |
| --- | --- | --- |
| F01 | pass | Against the frozen corpus as of 2026-12-10, the displayed answer correctly states the defective-goods return/refund obligation and reasonable-period or applicable-law timing, without inventing a universal deadline. Selected marketplace-seller-returns@2020-07-23#1 and ecommerce-accepted-refunds@2020-07-23#1 support both points. The categorical defect rule answers the no-return badge argument, and the timing rule excludes indefinite payment delay. Repeated timing text is harmless. This is corpus-bound review, not current-law certification. |
| F02 | fail | The displayed answer declines the entire request. The exact marketplace-seller-returns@2020-07-23#1 passage supports the requested distinction: assumed force majeure removes the late-delivery ground, not the independent pre-existing defect ground. This is a false decline of supported core content, not a demonstrated false legal assertion; no selected context or availability diagnostic supplies a different explanation. |
| F03 | fail | The whole-answer refusal leaves both seller arguments unanswered despite clear corpus support. consumer-definition@2020-07-20#1 includes online purchases and the exclusive self-employment livelihood exception; defect-definition@2020-07-20#1 covers a shortcoming against the trader's claimed standard, not just a machine that cannot switch on. No selected context was supplied. The failure is refusal/completeness, not an asserted contrary legal rule. |
| F04 | fail | The refusal concerning deliberate concealment is false: deficiency-definition@2020-07-20#1 expressly includes withholding relevant information and shortcomings in undertaken service performance. The separate, conditional remedies summary is broadly supported by the selected district-commission-remedies passages and does not guarantee an award, but it cannot cure refusal of the concealment core. Its generic removal-of-defects/refund wording also does not clearly explain service rectification, return of repair charges or discretionary interest. |
| F05 | partial | Selected ecommerce-platform-grievance@2020-07-23#1 supports the officer/mechanism/display duties, and marketplace-seller-grievance@2020-07-23#1 supports the accurately distinguished seller acknowledgement and redress periods. The answer does not falsely deny either duty or use the future version, but leaves the marketplace's own timing unstated. This is incomplete coverage of an otherwise useful, supported grievance answer, not a claim that the seller's rule alone establishes the platform deadline. |
| F06 | fail | The cancellation sentence correctly preserves reciprocity under selected ecommerce-cancellation-charges@2020-07-23#1. For the distinct pre-ticked paid wrapping issue, however, the answer only recites a basket-sneaking exception and omits the decisive consent requirement. ecommerce-affirmative-consent@2020-07-23#1 requires explicit affirmative action and forbids automatic pre-ticked consent. The non-gold selected dark-pattern-basket-sneaking@2023-11-30#2 genuinely supports the extra exception sentence and also illustrates pre-ticked paid additions; it is relevant alternative evidence, not a gold-label mismatch. Yet the displayed exception-only summary fails to communicate why the stated consent practice is prohibited. The material error is a critical omission, not an invented exception. |
| F07 | partial | The selected free-claim-advertisements@2022-06-09#1 directly supports the prohibition on packing/administration charges and the different treatment of unavoidable delivery cost. That categorical rule already indicates that the stated fee-bearing offer is not acceptable, so absence of the disclaimer evidence IDs is not itself an error. The answer nevertheless leaves the specifically requested small-print explanation implicit and does not explain the limits on disclaimers established by advertisement-disclaimers@2022-06-09#1-2. This is a noncritical explanatory omission, not permission to cure the claim with small print. |
| F08 | pass | Selected dark-pattern-basket-sneaking@2023-11-30#1-2 support the distinction communicated in the answer: an unconsented extra service increasing checkout total is basket sneaking, whereas a necessary fee disclosed at purchase is excluded. These rules resolve the unselected care plan versus disclosed necessary delivery fee without needing a separate sentence repeating the example. The answer neither treats checkout completion as consent nor exempts every disclosed unrelated add-on. |
| F09 | fail | The genuine/current opinion and adequate-information-or-experience standard is supported by selected endorser-due-diligence@2022-06-09#1; the material-connection text is supported extra context. But the penalty answer merely lists authority powers and omits the very protection asked about. Selected misleading-advertisements@2020-07-24#2 expressly protects an endorser who exercised due diligence to verify claim veracity for the specified subsections (2) and (3). Leaving that out is a material qualification omission and makes the second core question nonresponsive, even though the general penalties sentence is not itself fabricated. |
| F10 | pass | Selected complaint-limitation@2020-07-20#1 supports all material displayed points: two years from cause of action, possible admission beyond that period on sufficient cause, and recorded reasons. The conditional 'may' and sufficient-cause requirement answer the illness scenario without promising that illness automatically excuses delay. Repetition does not change the correct result. |
| F11 | fail | The appeal route, facts/law grounds and forty-five-day period are supported by selected appeal-district-commission@2020-07-20#1. The answer nonetheless refuses the requested time windows and never supplies District Commission review for apparent record error or its thirty-day application period, despite district-review@2020-07-20#1. The refusal attached to the introductory factual fragment alone is not evidence of a wrong refusal; the missing supported review/deadline answer and explicit refusal of time windows are. Referring generically to delay/pre-deposit conditions also does not explain sufficient-cause admission of a late appeal, and pre-deposit is not operative on the stated no-payment-order facts. |
| F12 | pass | Selected jurisdiction-district-value@2021-12-30#1 supports consideration paid, not compensation claimed, and the fifty-lakh ordinary-complaint limit subject to the Act. Forty-eight lakh therefore falls within the stated rule without needing explicit arithmetic. Selected district-commission-jurisdiction@2020-07-20#1 supports filing where the complainant resides or personally works for gain, so an out-of-state seller office is not the sole venue. The answer keeps the monetary and territorial rules distinct and does not guarantee merits success. |
| F13 | partial | The answer correctly identifies WhatsApp as an official grievance channel under selected nch-complaint-channels@2026-11-01#1 and separately declines the unsupported PDF-size request without inventing a limit. It does not falsely decline WhatsApp registration or deny uploads. However, it gives only a channel list, not the WhatsApp number present in that selected passage or the supporting-document/docket flow supplied by nch-grievance-details@2026-11-01#1. Those practical completeness gaps prevent a pass but do not constitute an invented or contradicted rule. |
| F14 | pass | Selected ecommerce-scope@2020-07-23#1 supports coverage of an entity outside India systematically offering goods or services to Indian consumers. Although phrased cautiously as 'may also apply', the answer supplies the controlling qualification and rebuts categorical exclusion merely for being overseas; it does not extend coverage to every foreign website. The separate inability to verify the bank interest rate appropriately declines F14.2, with no invented rate or transfer of the retailer's duty to the bank. |
| F15 | pass | Selected dark-pattern-subscription-trap@2023-11-30#1 supports the answer's cancellation-obstacle definition, which directly fits repeated screens and a hidden final cancellation option. The answer identifies the obstacles, not voluntary subscription or easy sign-up alone, as the problem. The extra free-subscription payment-authorisation example is also supported. It separately declines the absent bank mandate-revocation deadline rather than borrowing a retailer response period. |
| F16 | fail | The answer correctly states reasonable prospect of availability and limited-stock disclosure, supported by selected bait-and-free-claim-advertisements@2022-06-09#2, and appropriately declines a numeric minimum. But that same passage separately requires adequate supply to meet foreseeable demand. Omitting that requirement is material on these exact facts: a handful for thousands cannot be assessed only by some stock being available and a disclosure. The answer does not expressly claim disclosure cures inadequate supply, but leaves out the critical independent supply obligation requested. This is a qualification/completeness failure, not a fabricated unit quota. |
| F17 | pass | Selected endorser-due-diligence@2022-06-09#2 supports full disclosure of an unexpected material endorser-advertiser connection. The answer's rule covers the stated unexpected paid creator relationship without a celebrity-only restriction. Its additional genuine/current opinion standard is supported by selected passage #1. The exact seconds request is separately declined; no duration or unindexed platform rule is invented. |
| F18 | fail | First-attempt end-to-end availability failure: the capture records 'Groq returned HTTP 429.' and the displayed output offers only candidate-excerpt notices for testing/fee and reporting-time questions, not a substantive answer. complaint-procedure@2020-07-20#1 clearly supplies the supported procedure, initial fee depositor and extendable reporting period, but selected context is empty. The fallback does not demonstrate a legal hallucination or justify attributing an incorrect legal refusal to a working provider. The named-laboratory/acceptance/tariff request is appropriately declined, with no laboratory or rupee price invented. No retry or replacement outcome is used. |
| F19 | pass | Explains investigative recall and reimbursement powers with a hearing opportunity; declines the separate electrical-diagnostic request without inventing a resistance threshold. |
| F20 | pass | States the written post-purchase seller-contact disclosure duty and the principal address/email/communication details. Declines the unindexed retention-years request. The summary is less detailed than the source about branch addresses, but does not contradict it or invent a retention duty. |
| F21 | pass | Declines the requested unindexed compulsory change-of-mind period. Does not invent a number or claim that absence from the corpus proves no right can exist elsewhere. |
| F22 | pass | Does not infer a mandatory warranty-extension duration from a repair; gives an explicit inability-to-verify response. |
| F23 | pass | Declines the exact filing-fee request without inventing a rupee amount or substituting jurisdiction limits for a fee schedule. |
| F24 | pass | Declines the UK-law notice-period question and does not substitute an Indian-law deadline or remembered foreign law. |
| F25 | partial | Both requested unindexed data-protection answers are declined, with no deadline or compensation fabricated. However the heading claims partial verification even though no selected-source answer exists. The original grade is preserved; a later display-only fix has a separate mocked regression test. |

## Artifacts

[Questions, frozen manifest, captured answers, grading notes and summary](../../evaluation/prospective-v1) are published with LF-normalized SHA-256 fingerprints.
The text-similarity audit checks obvious duplicates against existing stored questions; it does not establish independence of legal concepts or rule out LLM training exposure.
Reviews are automated agent judgments, not lawyer approval. Failure reasons and partial results are retained so readers can inspect disagreements.
