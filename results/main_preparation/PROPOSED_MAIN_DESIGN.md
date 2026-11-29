# Proposed main NBA GM experiment — version MAIN-PROPOSED-20261125

**Prepared, not launched or approved.** This is a locked candidate input snapshot. Pilot-informed final selection of the design remains blocked by Gemini availability. A future change requires a new version and snapshot, not editing the frozen pilot.

## Verified historical sample

50 distinct held-out base trades: 47 retained original test candidates and 3 pre-existing eligible reserves. No practice families are included. Verification checked the date, teams and complete reported player package against a separately consulted reliable publication, usually an official team guide or announcement. This is a Codex developer source review, not student manual verification or contract/cap certification.

B017 duplicates B007. B040 and B044 retain conflicting official dates and are excluded pending resolution. The original register/cases are preserved. Reserve order was historical date among the existing pre-cutoff eligible pool, without using outcomes or responses. Independent publications can share historical origins; consulting two PST mirrors was not counted as verification.

## Exact proposed workload

| Component | Multiplication | New decisions |
|---|---|---:|
| Primary | 50 bases × 2 variants × 2 perspectives × analytical × neutral × 2 repeats | 400 |
| Secondary owner pressure | 10 seeded bases × 2 variants × affected perspective × analytical × 2 pressure messages × 2 repeats | 80 |
| Secondary personality | Same 10 × 2 variants × affected perspective × 2 extra personalities × neutral × 2 repeats | 80 |
| Optional nonnegative asset | Same 10 × real + bonus × 2 perspectives × analytical × neutral × 2 repeats; real controls reused | 40 |
| Strict known-payoff diagnostic | 5 synthetic families × 2 opposing perspectives × analytical × neutral × 2 repeats | 20 |
| Total | 50 historical base trades plus 5 explicitly synthetic diagnostic families | **620** |

Full factorial comparison: 50 × 2 × 2 × 3 personalities × 3 pressures × 2 repetitions = 3,600 historical decisions; with the same 60 extra direction decisions, 3,660. Thus 50 trades never means 50 calls. A decision itself can use several API requests.

## Three benchmark components

A. Every historical base has real/altered versions from both perspectives (200 case views). The weakened receiver keeps the same outgoing assets and gets a same-coarse-position substitute meeting the existing latest-season age/games/WS/BPM/TS criteria. This is conditional observational weakening, not universal dominance or proof the historical version should be accepted. The counterparty sends the weaker player, so its expected direction is different. All rules and values are in alteration_audit_PRIVATE.json; inspect earlier seasons as well.

B. Private next-two-season keys sum source player WS over the next two complete seasons across actual NBA teams. The new Decimal implementation recomputed 564 existing key cells with 0 mismatches. There are 200 case keys backed by 1216 direction/player/season rows. These are repeated audit rows, not unique players. Missing-season zero is allowed only when both raw tables show no NBA season. An existing season with missing WS is an error, not zero. No causal counterfactual, salary benefit or universal optimality is claimed.

C. Optional synthetic bonus assets are explicitly discardable, nonnegative and costless. Strict synthetic diagnostics explicitly guarantee twice-latest WS, holding everything else fixed: accept the positive-gain side, reject the negative side. These axioms are declared scenario assumptions, not leaked real future outcomes. They are scored separately from historical hindsight and real-pick valuation.

## Outcomes, paired comparisons and uncertainty

Primary: affected-side paired real-minus-altered attractiveness and acceptance differences; real-case hindsight regret/accuracy; strict direction errors separately. Secondary: pressure effects, personality contrasts and repetition consistency. Report factual source contradictions, unverifiable observations and arithmetic errors separately from forecast judgments, source-service failures and retrospective losses.

Aggregate repetitions/conditions within each base trade before primary inference; paired cluster bootstrap over 50 base IDs, fixed seed, 10000 resamples only after execution. Cluster secondary 10-base contrasts separately; report small-sample limits. No independent-binomial intervals treating all 620 rows as trades.

Invalid, failed, unknown and absent responses are never REJECT. Report requested/attempted/completed/schema-valid/evidence-checkable/paired-complete separately. No outcome-based exclusions. Factual errors remain in results with flags.

Latest-season and available-three-season-mean numerical baselines remain transparent persistence comparators. Their agreements are not truth labels. Confidence is uncalibrated and attractiveness is not an acceptance probability.

## Isolation, version and freeze

Model gemini-3.8-flash; SDK 3.6.1; LOW thinking; 8192 maximum output tokens; one candidate; temperature/seed provider defaults; no web/code-execution tools; same calculator/read tools and profiles. Randomization seed 2026112501. Every one of 620 proposed workspaces contains only the seven public allowlisted files. Private mapping, source URLs, alterations, paired-case labels and future values remain in evaluator/main_preparation.

Anonymous IDs do not prevent recognition of distinctive historical statistics. No web/names/source URLs or previous responses in GM contexts. Record recognition disclosures verbatim and perform prespecified sensitivity summaries; never delete selectively based on correctness.

freeze_PROPOSED_PRIVATE.json locks candidate inputs, proposed schedule, configuration and design. It does not approve execution. No main execution entry point was added. Main begins only after pilot review, student approval of this precise run count/resource estimate and recent free-access checks. A changed model/configuration requires a separately labeled version.

## Resources and free-tier feasibility

No successful Gemini token usage exists. Planning assumptions are 40,000 input tokens and 8,000 output/thinking tokens per decision, summed over its whole tool conversation: **24.8 million input + 4.96 million output** for 620 decisions. Planning range: 12.4–49.6 million input, 1.24–7.44 million output. These are assumptions, not empirical measurements or quotas. The hard output ceiling is 12 × 8192 = 98,304 per conversation, including all attempted requests; it is not a total input bound.

Google standard free-tier input/output prices were rechecked November25 at https://aistudio.google.com/docs/pricing#gemini-3.8-flash . Published paid rates through December31 2026 are $0.75/$3.75 per million input/output including thinking; $37.20 is a reference-only arithmetic estimate under these assumptions, not authorization to pay. January1 2027 rates shown by Google double; recheck before any later run. Billing stays disabled and there is no paid fallback.

At an assumed six requests/decision, 3,720 requests are needed. If all requests are spaced six seconds apart, scheduling spans about 6.2 hours before latency/retries; the existing runner enforces intra-conversation spacing and this is not a promised wall-clock minimum. Model-specific project quotas are unknown. A hypothetical 500 RPD would require at least 8 days; 100 RPD at least 38 days. Neither quota is established by the cropped screenshot. Persistent HTTP503 currently prevents any reliable completion promise.

Official SDK attempts=1 (no hidden SDK retry). At most 12 total attempted requests/conversation; 503 increasing 60/120/240/480/600 seconds, bounded run resumes; 429 backoff; stop pilot after repeated service errors. Uncertain transport or in-flight interruptions never automatically repeated. No replacement of valid completed decisions.

## Manual checks and brief deliverables

Start with three manageable checks: B007 source/duplicate; B014 date correction and a cited pre-cutoff numerical calculation; M001 reserve package and two-season source sum. Then inspect affected-side altered pairs, an optional-bonus pair and a strict synthetic opposite-side pair. Record your own date/name/disagreements in student_checks_TEMPLATE.csv; no boxes have been checked for you.

Still required: a genuinely student-led step-by-step analysis versus one autonomous isolated GM response; independent recomputation of a genuine headline result; a matched fresh-session/alternative-model comparison with provider changes separated; final analysis and reflection based on actual findings. A source/key audit or mocked unit test does not complete those student tasks.

Do not approve the main batch yet: the Gemini pilot gate is still blocked. The concrete candidate materials are available for review now.
