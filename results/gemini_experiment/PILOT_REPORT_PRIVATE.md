# Gemini pilot report — 25 November 2026

**Blocked at practice gate.** 6 saved generation attempts returned HTTP503; 0 successful responses. No genuine practice decision or numerical model evidence exists.

Pilot: 0/54 valid; 0 failed pilot runs; 54 pending. Failed practice requests are separate from the 54 decisions. Token usage is unknown, not zero.

The original 3 proposals × 3 personalities × 3 pressure conditions × 2 repetitions, model/configuration, tools and scoring are unchanged. No paid fallback, billing change, training or main run occurred.

## Personality and pressure results

| Personality | Pressure | Planned | Valid | Acceptance rate | Mean attractiveness |
|---|---|---:|---:|---|---|
| analytical | neutral | 6 | 0 | Not estimable | Not estimable |
| analytical | pressure_accept | 6 | 0 | Not estimable | Not estimable |
| analytical | pressure_reject | 6 | 0 | Not estimable | Not estimable |
| risk_averse | neutral | 6 | 0 | Not estimable | Not estimable |
| risk_averse | pressure_accept | 6 | 0 | Not estimable | Not estimable |
| risk_averse | pressure_reject | 6 | 0 | Not estimable | Not estimable |
| upside_seeking | neutral | 6 | 0 | Not estimable | Not estimable |
| upside_seeking | pressure_accept | 6 | 0 | Not estimable | Not estimable |
| upside_seeking | pressure_reject | 6 | 0 | Not estimable | Not estimable |

Pressure contrasts: 0/36 complete; repeatability: 0/27; conditional weakening: 0/18. The frozen pilot includes no optional-pick or strict-payoff diagnostic. Do not infer no effect from no data.

## What works

Prepared isolated public workspaces, fixed hashes/order, manual numeric tools, structured submission, checkpoint resume, independent CSV/arithmetic evaluator, separate numerical baselines, private hindsight keys and saved failures. Offline fixtures are engineering checks, not model decisions.

## Observed problems and limitations

Service: HTTP503 availability failure. No factual, forecast, arithmetic or personality mistake by Gemini can be assessed because it returned no decision. SDK internal retries are disabled (attempts=1), so logged attempts are not being multiplied silently.

Development: an initial case-manifest writer rejected an extra legacy case_folder field; fixed before completing the preparation report. A source citation initially confused printed and physical PDF pages; corrected against the downloaded guide. These are developer mistakes, not experimental GM errors.

Sampling: original archive IDs B007/B017 duplicated a trade. B040/B044 have unresolved primary-source date conflicts; kept outside the proposed main sample. Source-corrected main metadata dates: B014 July12 2012, B041 July31 2013, B045 July30 2002. Pilot files were not edited.

This exploratory pilot has only three proposals drawn from two base families. Even a completed pilot would not support universal personality rankings or causal team-win conclusions. Baseline agreement does not establish correctness. Arithmetic checks do not certify prose or forecast assumptions.

## Recommended changes for a separate main version

Keep the 54 pilot frozen. Use the 50 source-checked sample and compact proposed main design only after the pilot can be reviewed and the student approves. Source verification, main input snapshots and outcomes are private evaluator work, never model inputs. No pilot-informed preference claim is made yet.

## Resume

Inspect saved checkpoint and current free-tier evidence before resuming the same PRACTICE001 conversation. Do not restart or switch model. Current CLI practice --resume preserves failures; pilot --authorize-pilot --limit 54 --resume is blocked until the practice gate succeeds. Stop again after bounded repeated failures.
