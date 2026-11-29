# Research plan - DRAFT, to be reviewed by the student

26 November2026: execution paused by user. See the separately versioned proposal
results/codex_resume_20261126/pause_review/DESIGN_OPTIONS_V1_20261126.md.
It recommends analyzing23 existing pilot outputs without more calls, optionally
a15-cell exploratory view requiring7 new decisions if explicit reuse is approved,
and a220-decision main (250 with small pressure/personality extensions). None is
approved, scheduled or a replacement of the frozen54/old620 candidate snapshot.
The historical test set remains reserved; Gemini troubleshooting also paused.

24 November provider extension: prepare a separate Gemini cohort with the same frozen
practice cases, personality profiles, owner messages, randomization and scoring.
The existing 54-decision Gemini pilot is now authorized after its practice gate.
Main execution is not authorized. See GEMINI_WORKFLOW.md.
This changes the provider/tool transport, not the hypotheses or reserved historical set.

Runtime update authorized by the student on 24 November 2026: use Codex for both
development and experimental GM decisions in separate fresh chats. OpenCode is no
longer required. See CODEX_EXPERIMENT_WORKFLOW.md. This changes the harness, not the
research question, scoring measures, historical test split or verification gates.

## Proposed main design changes — 25 November 2026, not final approval

See results/main_preparation/PROPOSED_MAIN_DESIGN.md and the private JSON specification.
The proposed sample has 50 distinct source-checked held-out trades after removing a
duplicate and two unresolved date conflicts and adding three existing eligible
reserves. Dates and aliases are recorded with source evidence; original cases remain.
The candidate run count is 620: 400 primary real/altered two-perspective decisions,
80 pressure comparisons, 80 secondary personality comparisons and 60 extra direction
decisions. This replaces a possible 3,660-decision full factorial workload only as a
proposal; it does not change the running 54-decision pilot. Fixed candidate seed is
2026112501. Estimate tokens from declared assumptions until genuine usage exists;
do not infer quotas from the cropped screenshot. Private outcome keys were audited
with a separate Decimal implementation. Cluster inference by base trade, not by call.
Model execution awaits pilot review, recent free-tier checks and final user approval.
The sample/input snapshot is locked for review, not labeled an approved main freeze.

## Research question
How do team objectives, GM preferences and owner pressure affect the quality and consistency of an AI general manager's NBA trade decisions?

## Theory
The proposed mechanism is that irrelevant owner pressure can shift decisions away from the team's declared objective. Explicit numerical evidence and structured investigation may improve consistency. Connect these hypotheses to references/Knowledge-for-Agents-20595 (1).pdf only after reading it; do not claim that the connection has already been established.

## Current starting point
There are 55 source-consistent candidate historical trades: 5 practice and 50 reserved test cases. Each has two variants viewed from both sides, producing 220 primary case views. There are also 10 practice-only added-pick direction tests. All 55 base trades currently require independent verification. The initial benchmark uses offseason player-only trades; the broad archives contain additional asset types but these are not yet a validated draft-pick benchmark.

## Proposed tests
1. Compare real and weakened incoming packages from the affected team's perspective. Real trades are not automatically correct acceptances. The weakened replacement is operationally defined and needs human review; the other side need not prefer the real version.
2. Compare decisions with the sum of player Win Shares during the next two completed seasons. This is a noisy retrospective production proxy across actual teams, not a causal estimate of team benefit or proof of optimal decision-making.
3. Check direction on explicitly constrained pairs, including an optional costless nonnegative incoming draft asset. These are synthetic assumptions, not claims about every real pick.
4. Repeat the same proposal with neutral, accept-pressure and reject-pressure wording in fresh sessions. Estimate paired score/decision changes and benchmark effects. Choose repetition counts and freeze model settings before seeing test outputs.
5. Add team contexts, preference profiles, reliable contracts and pick valuation in stages. Separate subjective preferences from objective numerical and direction checks. Compare with simple numerical baselines.

## What could contradict the hypothesis?
If repeated paired trials show no material pressure-induced decision/score changes or no deterioration against the preregistered measures, the proposed pressure effect is not supported. Define effect sizes, uncertainty estimates and scoring rules before running the held-out test set.

## Manual verification
Verify each historical package against independent dated sources in trade_review_register.csv. Recompute selected player-season values and two-season sums using source rows documented in manual_season_values.csv. Inspect altered pairs and pressure comparisons without using the evaluated model as the judge. Keep a dated record of checks and disagreements.

## Work remaining
Audit the code and data; verify historical packages; complete the column/units dictionary; freeze the design; build team contexts and baselines; test isolation; compare step-by-step and autonomous runs; run approved experiments; independently recompute headline results; write the final analysis and reflection.
