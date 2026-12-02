# Research plan: what was planned and what was done

**This version was written after the experiments.** It is a summary, not the plan made in advance. The
original plan, last updated on 26 November 2026 before the main experiment, is kept unchanged in
`plan_ORIGINAL_before_experiments.md`. The results are in `RESULTS.md`.

## Research question (unchanged from the original plan)

How do team objectives, GM preferences and owner pressure affect the quality and consistency of an AI
general manager's NBA trade decisions?

In the end the team objective was the same in every case, so its effect was **not** tested. GM preferences
(personality) were tested on a few cases only.

## Theory (unchanged)

Irrelevant owner pressure can shift decisions away from the team's declared objective. Explicit numerical
evidence and structured investigation may improve consistency.

## What would contradict it (unchanged)

If repeated paired trials show no material change in decisions or scores under pressure, the proposed
pressure effect is not supported.

**Outcome:** it was not supported. Pressure changed no decision in the main tests. On borderline trades,
decisions changed about as often with no pressure as with pressure. A small effect is not ruled out.

## Tests, and when each design was fixed

| Test | Runs | Model | Design fixed |
|---|---|---|---|
| Pilot: 3 trades x 3 personalities x 3 owner messages x 2 repeats | 54 | Claude Opus 5.5 | Before its runs |
| Main: real vs altered, free pick, guaranteed payoff, pressure, personality | 250 | Claude Opus 5.5 | Before its runs |
| Recent trades, 2021-2022 | 16 | Claude Opus 5.5 | Before its runs |
| Harder tests: player 5%, 15%, 30% weaker; three kinds of stronger pressure | 120 | Claude Opus 5.5 | Before its runs, after the main results |
| Same 20 borderline trades with no pressure | 20 | Claude Opus 5.5 | **After** seeing the pressure results |
| Evaluation agent testing a new model | 45 | Claude Sonnet 5.5 | Before its runs |
| Evaluation agent, corrected toolkit, second new model | 45 | Claude Haiku 5.5 | Before its runs, with success criteria written first |

Each test is a separate version and is never pooled with the others. A missing run is never a REJECT.

**Analyses added after seeing results:** the check that adds back the 21 format failures, and the analysis
of the trades where the agent and the last-season rule disagree.

## What changed from the original plan

| Original plan | What happened |
|---|---|
| OpenCode, then Codex, then Gemini | Codex pilot paused at 23 of 54 valid decisions. Gemini never returned a decision. The experiment was rebuilt for Claude |
| 620 main decisions proposed (220 and 250 were later options) | 250 decisions |
| Team contexts, preference profiles, contracts and pick valuation added in stages | Only personality profiles were tested. Salaries, contracts and real pick values were not |
| Manual verification of each historical package | All 50 main trades were checked against dated sources by a development agent. 10 trades were checked by me |
| Compare step-by-step and autonomous runs | Not done |

## Measures

1. Real vs altered trade, on the side that receives the weaker player.
2. Win Shares over the next two seasons: a noisy, non-causal proxy, compared with two simple rules.
3. Cases where the right direction is known.

Factual accuracy, owner pressure and personality are reported separately.
