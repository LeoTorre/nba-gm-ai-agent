# Research plan

**Clean copy of the original plan, last updated on 26 November 2026, before the main experiment.** The text
below is copied word for word. Two parts of the original are left out here: the notes about Codex and Gemini,
and the 25 November proposal for 620 runs. The full original is in `plan_ORIGINAL_before_experiments.md`.
What was really done, and what changed, is in `plan_AND_WHAT_CHANGED.md`.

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
