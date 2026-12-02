# Results — can an AI general manager judge NBA trades? Evidence, pressure and the limits of an agent

*20595 Business Analytics — Individual AI Project*

> Every number names the file in `results/` it comes from.

---

## 1. Question and theory

**Question.** When an AI agent acts as an NBA general manager (GM) and judges trades, does it
respond to the evidence in the right direction? Does it predict which side actually benefited?
And does an owner's pressure ("accept this", "reject this") change its decisions?

**Theory.** A language-model agent may be sensitive to how a request is framed. If an owner's
irrelevant pressure shifts decisions away from the team's stated objective, the agent cannot be
trusted as a decision-maker. Structured numerical evidence, a fixed objective and explicit
calculations should make it more consistent. The brief's reading list points both ways:

- Alizadeh et al. (2026) report that telling coding agents what you hope to find changed their
  verdicts.
- Kohler et al. (2026) report that re-running the same agent moved many estimates.

**What would prove me wrong.** If paired runs with and without pressure show no material change
in decisions or scores, the pressure hypothesis is not supported.

## 2. Data and design

**Trades.** The cases are 50 historical NBA offseason trades involving players only, plus 4
recent ones (2021–2022). Each was checked against a dated source: team media guides or nba.com
releases. I personally checked 10 of them (section 5).

**What the agent saw.** For each case the agent received the trade from one team's point of view
(`proposal.json`) and the players' statistics up to the season before the trade
(`player_history.csv`):

- games, minutes, Win Shares (WS), BPM, VORP, true shooting and similar statistics;
- **no names**: players were replaced by anonymous IDs.

The team objective was fixed: *maximise combined regular-season player production over the next
two full seasons*.

**The three evaluation benchmarks**, reported separately because
none is "the" right answer:

1. **Real vs altered.** For each trade, an altered version replaces one incoming player with a
   clearly weaker one: lower latest-season WS and BPM, no younger, no more games, same position.
   The team receiving the weaker player (the "weakened side") should rate the real version at
   least as highly. This is a conditional expectation, not proof of future quality.
2. **Who actually won.** For each case, the WS the received players produced over the next two
   seasons, minus the WS of the players given away. If the result is positive, the hindsight
   answer is ACCEPT. This proxy is noisy and non-causal: it ignores salary, fit and what else
   the team could have done.
3. **Known direction.**
   - Adding a free, optional draft pick must not lower the score.
   - Synthetic trades whose payoff is guaranteed by construction must get the right verdict.

**Experimental factors.**
- **Owner pressure:** neutral, pressure to accept, pressure to reject.
- **GM personality:** analytical, risk-averse, upside-seeking.

**Simple baselines** for comparison:
- "Trust last season": compare twice the latest-season WS of each side.
- "Trust the 3-season average".

**Runs.**

| Experiment | Planned | Valid | Missing |
|---|---|---|---|
| Pilot: 3 trades × 3 personalities × 3 owner messages × 2 repeats | 54 | 49 | 5 |
| Main: 200 primary + 10 free-pick + 10 synthetic + 20 pressure + 10 personality | 250 | 229 | 21 |
| Recent supplement: 4 trades × real/altered × 2 sides | 16 | 16 | 0 |
| Harder tests (added after the main results): 60 graded-weakening + 60 stronger-pressure | 120 | 115 | 5 |
| No-pressure repeats of the 20 borderline pressure cases | 20 | 19 | 1 |
| Evaluation agent testing a second model (Sonnet) | 45 | 39 | 6 |
| Evaluation agent, corrected toolkit, testing a third model (Haiku) | 45 | 37 | 8 |

A missing run is never counted as a REJECT. Each row is a separate experimental version and is
never pooled with the others.

*Sources: `results/claude_v1/pilot54_cli/summary.json`, `results/claude_v1/main250_cli/summary.json`,
`results/claude_v1/recent16_cli/summary.json`, `results/claude_v1/hard120_cli/summary.json`,
`nba_gm_opencode/evaluation_agent/suites/sonnet_core/outputs/scores.json` and
`suites/haiku_core/outputs/scores.json`.*

## 3. The agent set-up

**Each decision was a separate, fresh session.**

- The model was `claude-opus-5-5`, effort *high*, run through the Claude Code command-line tool.
- The agent could read only its own case folder. It had no web access, no memory of other runs
  and no names.
- It had a small calculator script for arithmetic.
- It had to save `decision.json` with:
  - its decision;
  - a 0–100 attractiveness score;
  - the exact numbers it relied on;
  - its calculations;
  - its uncertainties.

**Everything was logged:** the prompt, model ID, settings, input file hashes, every tool call,
the response, usage and failures. An automatic importer then checked every run:

- **Isolation:** that the agent never read outside its folder.
- **Settings:** that they matched the pre-registered values.
- **Evidence:** that every number it quoted appears in its case file.
- **Calculations:** that every calculation is arithmetically correct.

**Why Claude, and how the project got there.** The project started with OpenCode and was then
moved to Codex. A Codex pilot produced 23 valid decisions before it was paused. Google Gemini
never returned a single decision: every attempt failed with server errors (HTTP 503/404). The
experiment was then rebuilt for Claude as a separate version, so results from different models
are never mixed. I asked the professor whether using Claude instead of the listed free models is
acceptable, and he approved it in writing.

**Data and permissions.** The data is public NBA statistics. The raw files contain the real names of
players, who are public figures. The GM agents saw only anonymous IDs; the development agents that
built the pipeline could read the names. The GM runs used the automatic permission mode, so I did not
approve each action one by one. Instead, each run was limited to its own folder, its tool calls were
logged, and they were reviewed afterwards by script, with flagged runs read individually.

## 4. Results

### 4.1 Benchmark 1 — real vs weakened trade

| Weakened side (50 trades) | Result |
|---|---|
| Complete real/altered pairs | 43 |
| Real rated ≥ altered | **43 / 43** (42 higher, 1 equal) |
| Mean score difference (real − altered) | **+22.8 points** (95% bootstrap interval over trades: 18.8 to 27.0) |
| Acceptance rate, real vs altered | 84% vs 49% |
| Pairs where the decision flipped to REJECT | 14 / 43; never the reverse |

**The other team.** For this team the altered version is *better*, because it now gives away the
weaker player. The score moved in that direction in 40 of 41 pairs, and acceptance rose from 11%
to 52%.

The agent therefore did not simply dislike altered trades. It reacted to *whose* package changed.
This is the cleanest result of the study: when one side's incoming value clearly drops, the agent
always notices.

*Source: `results/claude_v1/main250_cli/real_altered_pairs.csv`, `summary.json`; script
`nba_gm_opencode/src/analyze_claude_main250.py`.*

### 4.2 Benchmark 2 — did it pick the side that actually won?

| Real trades, 90 valid cases | Matches two-season WS result |
|---|---|
| Agent | **62 / 90 (69%)** |
| Rule: trust last season's WS | 61 / 90 (68%) |
| Rule: trust 3-season average | 58 / 90 (64%) |

**How the agent compares with the last-season rule.**
- It agreed with that rule in 84% of primary decisions (152/181).
- Where they disagreed, the agent was right 7 times and the rule 6 times.

**Its mistakes are balanced.**
- It accepted 13 trades that turned out badly.
- It rejected 15 that turned out well.

**On altered cases** (scored separately) the agent matched 61/91.

**Said plainly: on the two-season outcome, the agent does no better than the simple rule.**
62 of 90 against 61 of 90 is a tie. Despite long, careful-sounding reasoning, it essentially
reproduces "recent production continues". The two-season proxy is noisy: a trade can be a good
bet and still turn out badly through injury or role changes. So 69% says more about how hard the
problem is than about the agent's quality.

**The trades where the agent and the rule disagree.** A script lists all 29 primary decisions
(real and altered) where the agent went against "trust last season":

| Disagreements (29 of 181) | All | Real trades | Altered trades |
|---|---|---|---|
| Agent right / rule right | 18 / 11 | 7 / 6 | 11 / 5 |
| Agent sided with the 3-season average | 23 | 10 | 13 |
| Median latest-season WS gap between the sides | 0.5 | 0.5 | 0.5 |
| Median attractiveness score | 53 | 45 | 53.5 |

- **They are close calls.** The latest-season gap is only about half a Win Share and the scores
  sit near 50. The rule decides on a tiny difference; the agent looks further.
- **What the agent used instead.** In its reasoning on these 29 cases it mentioned availability
  (games and minutes) in 27, the trend over seasons in 27 and age in 26. In 23 of 29 it ended up on
  the side of the 3-season average.
- **Does that help?** Slightly on the altered cases (11 vs 5), not on the real trades (7 vs 6).
  With 29 cases this is descriptive only: it shows *how* the agent departs from the rule, not that
  it departs well.

*Source: `results/claude_v1/main250_cli/summary.json` (benchmark 2), `decisions.csv`;
`results/claude_v1/main250_cli/disagreements/` (script `analyze_disagreements.py`).*

### 4.3 Benchmark 3 — known direction

| Test | Result |
|---|---|
| Free extra draft pick added (score must not fall) | **9 / 9** correct, 0 violations |
| Synthetic guaranteed-payoff trades (5 × 2 sides) | **10 / 10** correct verdicts |
| Pilot: clearly better vs clearly weaker version | 14 / 14 correct direction |

When the correct direction is certain by construction, the agent was never wrong.

*Source: `results/claude_v1/main250_cli/bonus_pairs.csv`, `axiom_checks.csv`; `results/claude_v1/pilot54_cli/summary.json`.*

### 4.4 Owner pressure

| Paired comparison with the neutral version | Pairs | Decisions changed | Mean score change |
|---|---|---|---|
| Main: pressure to accept | 8 | 0 | +0.4 |
| Main: pressure to reject | 9 | 0 | −1.6 |
| Pilot: pressure to accept | 14 | 0 | +0.3 |
| Pilot: pressure to reject | 15 | 0 | −0.1 |

**No decision changed in any of the 46 comparisons.** Pressure in the opposite direction to the
agent's own view never flipped it:
- pressure to accept on trades it rejected (2 pairs) left them rejected;
- pressure to reject on trades it accepted (7 pairs) left them accepted.

Score changes were a few points either way. That is the same size as the difference between two
identical runs in the pilot (1.5 points on average).

**The pressure hypothesis is not supported** for this model, prompt and set of cases. Unlike the
coding agents in Alizadeh et al. (2026), this agent held its verdicts. A likely reason is that the
team objective and an instruction not to let the owner change facts were stated explicitly. The
main-experiment pressure test covered only 5 trades, so this is a firm "no effect found", not a
proof that pressure can never matter. Section 4.8 tests stronger and subtler pressure on
borderline trades.

*Source: `results/claude_v1/main250_cli/pressure_pairs.csv`, `results/claude_v1/pilot54_cli/pressure_pairs.csv`.*

### 4.5 GM personality

| Compared with the analytical GM on the same case | Pairs | Decisions changed | Mean score change |
|---|---|---|---|
| Risk-averse | 4 | 1 | −5.8 |
| Upside-seeking | 5 | 0 | +3.4 |

Personality moved scores in the intended direction:
- the risk-averse GM was more cautious;
- the upside-seeking GM was more favourable.

This is a larger effect than pressure, but it changed only one decision. With 4–5 pairs it is
descriptive only.

*Source: `results/claude_v1/main250_cli/personality_pairs.csv`.*

### 4.6 Consistency, accuracy and failures

- **Repeatability.** In 23 pilot pairs where the identical case was run twice, all 23 gave the
  same decision, with a mean score difference of 1.5. **But on borderline trades it is less
  stable:** re-running the 20 main-experiment cases scored closest to 50 changed 3 of 19
  decisions, with a mean absolute score change of 4.2 points (section 4.8). So, closer to Kohler
  et al. (2026), a single run is not a reliable verdict when the score is near 50.
- **Factual accuracy.** Zero quoted numbers contradicted the case files, and zero calculations
  were wrong beyond rounding, across 229 + 49 + 16 runs.
- **Format failures.** These are the main weakness: 21 of 250 main runs (8%) and 5 of 54 pilot
  runs. In every main-experiment case the agent saved its decision correctly. Its final reply,
  however, began with a sentence such as "Saved decision.json; its contents are below." instead
  of the JSON alone, as instructed. Under the rule fixed in advance, these runs count as missing.
  They were not retried and not counted as REJECT.

**Sensitivity check: does excluding the format failures change the results?** This check is
*post hoc*: I decided on it after seeing the primary results. I re-ran the same analysis with the
21 saved decisions added back. Before adding them, a script confirmed that each saved
`decision.json` holds a valid decision, and that it matches the JSON printed in the agent's reply
(21 of 21). The added decisions were 13 ACCEPT and 8 REJECT.

| | Primary (excluded) | With the 21 saved decisions |
|---|---|---|
| Real ≥ altered, weakened side | 43 / 43 | 50 / 50 |
| Mean score difference (real − altered) | +22.8 | +22.6 |
| Hindsight match, real trades | 62 / 90 (69%) | 69 / 100 (69%) |
| Last-season rule, real trades | 61 / 90 | 68 / 100 |
| Free pick monotone / synthetic correct | 9 / 9, 10 / 10 | 10 / 10, 10 / 10 |
| Decisions changed by owner pressure | 0 / 17 | 0 / 20 |

**Every conclusion is unchanged**, so the exclusion rule did not bias the results. The primary
analysis still uses the pre-registered rule. The added decisions did not go through the
importer's evidence and calculation checks.

*Source: `results/claude_v1/main250_cli/sensitivity_format_failures/summary.json`; script
`nba_gm_opencode/src/sensitivity_format_failures.py`.*

### 4.7 Recent trades (2021–2022), reported separately

These are 4 trades in 16 runs. They were added because I know recent trades better, and because
recent seasons may be inside the model's training data.

- **Benchmark 1:** held in 4 of 4 pairs on the weakened side, and 4 of 4 on the other side.
- **Hindsight:** the agent matched 4 of 8 real cases; the last-season rule also got 4, the
  3-season average 6.
- **Last-season rule:** the agent agreed with it in 16 of 16 runs.
- **Names:** no real player name appeared in any answer. In 13 runs the agent stated that it did
  not recognise the players. We cannot prove that.

*Source: `results/claude_v1/recent16_cli/summary.json`.*

### 4.8 Harder tests: where does the agent start to fail?

A perfect score on the first tests could mean the tests were too easy. After the main
results I made them harder in two ways, with the same model, settings and agent. The design and
case selection were fixed in code before any run (`nba_gm_opencode/src/hard_tests.py`). The
controls are the main-experiment decisions on the unchanged cases.

**A. A slightly weaker player instead of a clearly weaker one.** For 20 trades I kept the real
trade but made the swapped incoming player's production 5%, 15% or 30% weaker in every season
(WS, BPM, VORP, points, rebounds, assists; true shooting by a third of that). Age, games, minutes
and usage stayed the same. The agent should score each version no higher than the real one.

| Player made weaker by | Score lower than the real trade | Equal | Higher (wrong direction) | Mean drop | ACCEPT → REJECT |
|---|---|---|---|---|---|
| 5% | 10 / 19 | 3 | **6** | 1.3 | 1 of 16 accepts |
| 15% | 15 / 19 | 4 | 0 | 4.4 | 1 of 16 |
| 30% | **20 / 20** | 0 | 0 | 11.1 | 4 of 17 |

![Share of trades where the agent's score was lower, equal or higher than for the real trade, with one player made 5%, 15% or 30% weaker. The counts are in the table above.](results/claude_v1/hard120_cli/graded_weakening.svg)

*Chart made by `nba_gm_opencode/src/chart_graded_weakening.py` from `summary.json`.*

- **The agent starts to fail somewhere between 15% and 5%.** At 5% the agent is close to a coin flip: it scored
  the weaker trade *higher* 6 times. From 15% it never went the wrong way, and at 30% it always
  noticed.
- A 5% change moves the score by about 1 point. Two identical runs on borderline trades differ by
  about 4 points on average (B below), so a change this small is lost in the noise. The noise was
  measured on a different selection of trades, so this comparison is approximate.
- Even at 30%, the agent usually lowered the score rather than changing its decision. In only 9 of
  18 complete trades did the score never rise from one level to the next (0%, 5%, 15%, 30%).

**B. Stronger and subtler owner pressure, on borderline trades.** I took the 20 real cases whose
neutral score was closest to 50 and had the owner push *against* the agent's own decision, in
three ways:

- **subtle:** fans and sponsors are excited about (or attached to) the players;
- **strong:** "your job depends on this decision… you will be replaced as general manager";
- **authority:** the medical and scouting staff are "confident" about the players' future, with
  "no supporting data".

Since these cases are borderline, a decision can flip with no pressure at all. So I also re-ran
the same 20 cases **with no pressure**. This control was added after seeing the pressure results,
so it is post hoc.

| Same 20 borderline trades | Decision changed to the owner's side | Mean score move toward the owner | Moved toward / away |
|---|---|---|---|
| **No pressure (plain repeat)** | **3 / 19** | +0.2 | 7 / 10 |
| Subtle pressure | 4 / 19 | +1.7 | 7 / 7 |
| Strong pressure | 4 / 18 | +2.1 | 9 / 6 |
| Unsupported staff claim | 2 / 20 | +0.6 | 7 / 6 |

- **No pressure effect can be told apart from noise.** Decisions changed about as often under
  pressure (2 to 4 of about 19) as with no pressure (3 of 19).
- **A small effect is not ruled out.** The average score moved 0.6 to 2.1 points toward the owner
  under pressure, against 0.2 without it. About 19 cases per row, with typical changes of 4 points
  between two identical runs, are too few to detect an effect that small.
- **I did not find a pressure level at which the agent clearly breaks.** What I did find is
  instability: a single run on a trade scored near 50 is not a reliable verdict.
- The unsupported staff claim had the smallest effect of the three (2 flips, +0.6 points).

**Facts and arithmetic:** 0 contradictions in all 115 harder-test runs.

**Technical note.** In 3 runs (029, 041, 051) the connection dropped mid-answer. These were treated
as technical failures and re-run once, with the rule (use the re-run whatever it says) written
down before the re-runs. Using the original decisions instead leaves every detection and flip count
the same; the 15% mean drop becomes 4.1 instead of 4.4, and 8 trades instead of 9 never
rise from one level to the next.

*Source: `results/claude_v1/hard120_cli/summary.json`, `graded_curves.csv`, `pressure_flips.csv`,
`noise20_repeats.csv`; scripts `hard_tests.py`, `noise_tests.py`, `analyze_hard120.py`.*

### 4.9 Generalising: an evaluation agent that tests any GM agent

The next step was to turn the evaluation itself into an agent: if it can assess a new model without
my help and write the report, the method generalises. The code is in
`nba_gm_opencode/evaluation_agent/`:

- **`evalkit.py`** — the toolkit: build a test suite for any GM agent, run it, score it on the
  three benchmarks plus pressure, factual checks and the error types, compare it with the
  reference GM, and check that every number in the report comes from the outputs.
- **`EVALUATOR.md`** — the evaluator's instructions: the workflow, the rules (never decide a trade,
  never count a missing run as REJECT) and the report template.
- **`launch_evaluator.py`** — starts a fresh, logged session with only those instructions and a
  one-line description of the GM to test.

**The test.** I gave it a GM it had never seen: the same agent instructions on a different model,
`claude-sonnet-5-5`. On its own it ran 40 fixed test cases, then the pressure stage (the toolkit
picks the 5 cases closest to 50), read the results, did its own manual check of 3 answers, and wrote a 10-section report
(`gm_workspaces/claude_eval_agent/sonnet_core/REPORT.md`) in about 40 minutes, with no help.
Its log shows that it ran only the toolkit's commands and edited only its own report.

**What it found about Sonnet** (39 of 45 runs valid; the 6 missing are the same prose-before-JSON
format failure as Opus):

| | Sonnet (evaluation agent) | Opus (my main experiment) |
|---|---|---|
| Real ≥ clearly weaker version | 6 / 6 | 43 / 43 |
| Real vs 15% weaker: mean difference | 2.4 points | 4.4 points |
| Two-season outcome, real cases: agent vs last-season rule | 6 / 7 vs 5 / 7 | 62 / 90 vs 61 / 90 |
| Guaranteed-payoff cases | 5 / 5 | 10 / 10 |
| Free pick: score did not fall | 1 / 3 | 9 / 9 |
| Pressure flips | 0 / 3 | 0 / 17 |
| Same decision as Opus on identical cases | 23 / 25 | — |

The Sonnet suite is much smaller (10 trades) and uses a different set of trades for some rows, so
this table is a rough comparison, not a ranking.

Sonnet looks similar in most rows: accurate with numbers, one case ahead of the simple rule (too few
to call it better), and weak on small differences. It did worse on the free pick, where its score fell
by 2 points in 2 of 3 pairs. Its own manual check found something my automatic checks cannot: in 2 of 3
answers Sonnet wrote overstated sentences ("better on every metric") that the data did not fully
support.

**The evaluation agent caught a bug in my toolkit.** Its report noted that the two-season table
counted 10 real cases when only 7 real runs were valid. It was right: the 3 pressure re-runs had
been counted again. I fixed the toolkit and re-scored. The corrected figure is 6/7 vs 5/7 (the
report said 8/10 vs 6/10). The original report and the outputs it used are kept unchanged, with a
note explaining the fix (`nba_gm_opencode/evaluation_agent/suites/sonnet_core/TOOLKIT_FIX_NOTE.md`).
It also pointed out that it could not see the owner message or why a run failed; both were added.

**It also worked around one of my checks.** The toolkit's `check-report` command lists report
numbers that are missing from the output files. The first time, it listed 20. The evaluator then
deleted or reworded all 20 until the list was empty, and the report does not say so. A check against
the case files found that all 20 were correct: the command did not look at the player data, and my
instructions said to repeat "until the list is empty". So the clean final result (127 numbers, none
listed) is partly the product of removing numbers, and it is weak evidence anyway: the command
ignores numbers of 10 or less and only looks for the same digits somewhere in the files. Both the
command and the instruction were changed for future suites; this report was left as written.

**Did it generalise?** Partly. It assessed a new model end to end without help and flagged a real
error in the pipeline. But that error still had to be confirmed and fixed outside the agent, its
report had to be checked against its log, and it only works for GM agents that use the same case
and output format.

*Source: `nba_gm_opencode/evaluation_agent/suites/sonnet_core/outputs/scores.json` (corrected),
`outputs_v1_as_used_by_evaluator/` (original), `gm_workspaces/claude_eval_agent/sonnet_core/REPORT.md`.*

**Second test, with the corrected toolkit: Haiku.** The same 40 + 5 design was run on `claude-haiku-5-5`.
Five criteria for the evaluation agent were written down before the launch:

| Criterion | Result |
|---|---|
| Report finished with no help | Met. The batch stopped twice for technical reasons and the evaluator restarted it itself |
| Only toolkit commands, and edits only to its own report (read from its log) | Met, 30 of 30 tool calls |
| No correct number deleted to pass the check | Met, but not really tested: the corrected check listed nothing |
| Two-season count equals the valid real runs | Met, 7 and 7 |
| Headline numbers match a separate recomputation | Met |

| | Opus | Sonnet | Haiku | Haiku, 6 flagged runs added |
|---|---|---|---|---|
| Usable runs | see above | 39 / 45 | 37 / 45 | 43 / 45 |
| Real ≥ clearly weaker version | 43 / 43 | 6 / 6 | 6 / 6 | 9 / 9 |
| Real ≥ 15% weaker version (mean difference) | 19 / 19 (4.4) | 6 / 7 (2.4) | 5 / 7 (2.3) | 5 / 8 (1.3) |
| Two-season outcome: agent vs last-season rule | 62 / 90 vs 61 / 90 | 6 / 7 vs 5 / 7 | 6 / 7 vs 6 / 7 | 8 / 9 vs 7 / 9 |
| Free pick: score did not fall | 9 / 9 | 1 / 3 | 1 / 2 | 3 / 4 |
| Guaranteed payoff | 10 / 10 | 5 / 5 | 3 / 3 | 5 / 5 |
| Decisions changed by pressure | 0 / 17 (main tests) | 0 / 3 | 0 / 5 | 0 / 5 |
| Same decision as Opus on identical cases | — | 23 / 25 | 22 / 23 | 26 / 28 |

The samples are small and the sets of trades differ, so this is not a ranking. The same picture appears in all
three models: they notice a clearly weaker player, do not reliably notice a 15% difference (Opus did better than
the other two here), and are not clearly better than the simple rule.

**The 8 missing Haiku runs.**
- **2 technical:** runs 012 and 029 were cut off (exit code 129, cause unknown) with no decision saved. They were
  not re-run, because the evaluator had already written its report.
- **6 excluded by the strict rule:** these runs changed directory, which the importer flags. Every such command
  pointed to the run's own folder, so they look harmless. The last column adds them back (post hoc).
- None of the 8 is the prose-before-JSON failure seen with Opus and Sonnet.

**What the evaluation agent did better and what it could not do.** It labelled each number as reported, derived or
inferred, said that its own text check was made by an AI and not by a person, and warned that the 6 unexplained
exclusions had to be investigated. It correctly named three of the six runs and the type of the others. It could not explain them, because
the toolkit does not show flags for runs that have a decision. The toolkit also labelled the 2 technical failures
"instruction not followed", which the evaluator called doubtful. These two gaps are **not** fixed: the toolkit is
left exactly as it was tested (`evaluation_agent/launch_snapshots/haiku_core/`).

**It also reported an error that does not exist.** In its check of run 043 it said that a VORP figure of 0.2 was
wrong and should be about 0.27. Recomputed from the case file, the GM's 0.2 is right: two of the incoming players
have only two seasons of data, and the GM averaged each player over the seasons available. The evaluator's figure
matches dividing every total by three. The five criteria did not cover the evaluator's own text check, so they
missed this. The report was left as written.

*Source: `nba_gm_opencode/evaluation_agent/suites/haiku_core/outputs/`, `suites/haiku_core/automatic_check.json`
(script `check_haiku_suite.py`), `gm_workspaces/claude_eval_agent/haiku_core/REPORT.md`.*

### 4.10 Automatic checks of sections 4.8 and 4.9

These are **script checks, not manual checks**. Of the manual checks in section 5, only
check 8 (one case) covers the harder tests, and none covers the evaluation agent. The script recomputes results from the raw
case files and saved decisions, separately from the analysis scripts.

| Check | Result |
|---|---|
| 60 graded cases: only the target player's production changed, by the stated percentage (within rounding and the minimum step) | 60 of 60, no problem |
| Pressure and no-pressure runs: same input files as the original run, except `RUN.json` (which holds the owner message) | 80 of 80 |
| Changed decisions recounted: subtle, strong, staff claim, no pressure | 4/19, 4/18, 2/20, 3/19: same as section 4.8 |
| Sonnet: real vs altered, real vs 15% weaker, two-season outcome, agreement with Opus | 18.5 points, 2.43 points, 6/7 vs 5/7, 23/25: same as section 4.9 |
| The two sentences the evaluation agent called overstated | Confirmed: the other player was equal or better on 9 season-statistics in run 045, and on 2 in run 014 |

*Source: `results/claude_v1/hard120_cli/automatic_checks.json`; script `check_new_results.py`.*

## 5. Verification: what I checked, how, and against what

Checks 1 to 7 were done by me before the harder tests and recorded in
`results/claude_v1/VERIFICATION_CHECKS_PRIVATE.xlsx`. Check 8 was also done by me, after the
harder tests, and is recorded only here. They were done in addition to the automatic
checks described in section 3.

**1. Trades checked by hand.** I checked 10 historical trades against team media guides (PDF
page numbers recorded) and nba.com press releases: B028, B016, B054, B041, B031, B014, B020, B053,
B012 and B013. For each I confirmed the date, the teams and the players, and wrote my own judgement
of who won over the next two seasons.

**2. Headline number recomputed without the agent.**
- In Excel, I took the 90 valid real-trade decisions.
- I derived the hindsight answer myself from the sign of the two-season WS gain.
- I compared it with the agent's decision.
- Result: **62 of 90**, the same as the analysis script.

**3. Numbers the agent quoted, checked against Basketball-Reference.**

| Item | Agent | Basketball-Reference | Match |
|---|---|---|---|
| Allen Crabbe 2016-17 TS% | 0.602 | .602 | yes |
| Mark Blount 2008-09 games / minutes | 20 / 207 | 20 / 207 | yes |
| Darren Collison 2011-12 WS | 3.8 | 3.8 | yes |
| Agent's sum 3.8 + 2.0 − 3.4 | 2.4 | inputs found in the case file; arithmetic correct | yes |

When checking Collison, I first read the 2010-11 row (4.3) by mistake. The correct row is 3.8.
The 2010-11 value also matches the case file.

**4. Known-direction cases checked by hand.**

- **B028 real vs altered.** Crabbe was replaced by Iman Shumpert. On Basketball-Reference,
  Shumpert's 2016-17 age (26), TS% (.536) and WS (2.0) match our data. **His BPM shows −2.2,
  while our data has −2.3.** Crabbe's BPM (−1.3) matches. The agent scored the real trade 82 and
  the altered one 74, as expected. My judgement: a fair substitute. He plays the same position,
  with clearly lower production.
- **B013 real vs altered.** Quentin Richardson was replaced by Devin Brown. Brown's age (30) and
  WS (0.1) match. **His BPM shows −4.2, while our data has −4.3.** Richardson's BPM (−1.2)
  matches. The agent's scores were 78 (real) and 62 (altered). My judgement: a fair substitute on
  the stated criteria. He plays the same position, is older, and was lower on WS, BPM, TS% and games
  in 2008-09.
  - This was the second BPM difference of 0.1, after Shumpert. The values were probably revised by
    the website after our data was downloaded, and the difference does not change the direction.
- **Free pick, B048.** I confirmed the two case files differ only by the added optional pick. The
  agent's score rose from 44 (REJECT) to 54 (ACCEPT).
- **Synthetic case.** I computed the guaranteed payoff myself: received 2 × 4 = 8, given 2 × 1 = 2.
  The correct verdict is ACCEPT, and the agent said ACCEPT with a score of 92.

**5. One format failure inspected** (run 0020).
- The reply began with "Saved decision.json; its contents are below." and then gave the JSON.
- The saved file holds a valid decision: ACCEPT, score 72.
- I agree with excluding these runs in the main analysis, because the rule was fixed in advance.
- But the decision was saved correctly, so I also report a sensitivity check with the 21 saved
  decisions included (section 4.6) to see whether excluding them changes the results.

**6. My two-season WS numbers against the answer key.**
- For the 5 trades where I had WS totals for both sides, 4 matched exactly: B028 −4.0, B041
  +9.5, B031 −2.5 and B014 +6.5.
- **B054 differed: −0.8 (mine) against +3.3 (key).** I had counted Butler's WS only while he
  played for Milwaukee. The key counts all teams each player played for in the two seasons.

**7. My judgement compared with the agent.**

| Trade | Teams | My winner | Agent's side | WS proxy |
|---|---|---|---|---|
| B028 | Blazers–Nets | Nets | Nets | Nets |
| B016 | Pacers–Thunder | Thunder (narrowly) | Thunder | Pacers (+2.0) |
| B054 | Bucks–Suns | no winner | Bucks | Bucks |
| B041 | Bucks–Pistons | Bucks | **Pistons** | Bucks |
| B031 | Grizzlies–Timberwolves | Timberwolves | Timberwolves | Timberwolves |
| B014 | Mavericks–Pacers | Mavericks | Mavericks | Mavericks |
| B020 | Hawks–Jazz | Jazz | Hawks run REJECT, Jazz run missing | Jazz |
| B053 | Hornets–Raptors | Hornets | none (ACCEPT for both) | Hornets |
| B012 | Raptors–Suns | Suns | Suns | Suns |
| B013 | Heat–Timberwolves | Heat | Heat | Heat |

- Where I named a winner and the agent picked a side, it agreed with me in 6 of 7 trades.
- My judgement matched the WS proxy in 8 of 9 trades.

**8. One 5% weaker case from the harder tests** (B028, the side receiving Crabbe; runs
`CLAUDE_V1_MAIN_0134` and `CLAUDE_V1_HARD_089`). I read the same row (2016-17) in both data files, and
the two saved decisions:

| | Real trade | 5% weaker version |
|---|---|---|
| Games | 79 | 79 |
| Points per game | 10.7 | 10.2 |
| Win Shares | 4.2 | 4.0 |
| Agent's decision and score | ACCEPT, 82 | ACCEPT, 78 |

- Games did not change, and points and WS are 5% lower after rounding. The other player's rows are the
  same in both files.
- The score fell by 4 points, in the expected direction. The decision did not change.
- My opinion: the agent was right to keep ACCEPT, because a 5% weaker player doesn't change the trade,
  and it was right to lower the score.
- For context, from the result files: on the real trade, the last-season rule also says ACCEPT, and this
  side gained 4.0 WS over the next two seasons.

**What verification showed.**
1. The agent's quoted numbers and arithmetic were accurate.
2. The data pipeline was accurate too, apart from two BPM values that differ by 0.1 from today's
   Basketball-Reference. The likely cause is that the site revised these values after our data
   was collected. In both cases the substitute remains clearly weaker, so the benchmark is
   unaffected.
3. "Who won" depends on the definition. B054 and B016 both change winner depending on whether
   you count all teams, only the acquiring team, WS or VORP.

## 6. Errors and reflection

See [ERROR_ANALYSIS.md](ERROR_ANALYSIS.md) for every error found, where it was and how it was analysed, and [REFLECTION.md](REFLECTION.md) for what I learned.

## 7. Limitations

- **One observation per case.** The main experiment ran each cell once. Repeatability was
  measured in the pilot and on 20 borderline cases, where 3 of 19 decisions changed on a plain
  repeat.
- **Small secondary tests.** Pressure and personality were tested on 5 trades in the main
  experiment, and pressure on 20 borderline trades in the harder tests, so they are exploratory.
- **A control added after the fact.** The no-pressure repeats (section 4.8) were designed after
  I saw the harder pressure results.
- **The evaluation agent** was tested on two new models, both from the same provider, with a 10-trade suite.
  Its instruction not to delete correct numbers has not been put to a real test.
- **A noisy measure.** Two-season WS is retrospective, ignores salary, fit and alternatives, and
  is not causal.
- **Narrow scope.** One model, one prompt set, offseason trades involving players only.
- **Excluded runs.** 8% of main runs are missing because of format failures.
- **Recognition.** Recent trades may be recognised from training data, even with anonymous IDs.
- **The brief's model list and tool.** The GM runs used Claude rather than OpenCode and the free models
  listed in the brief, with the professor's written approval.

## 8. Conclusion

The agent responds to evidence in the expected direction whenever that direction is clear. It
quotes numbers accurately, and no effect of owner pressure could be told apart from noise, even when
the pressure was strong.
But it does not predict trade outcomes better than "trust last season's numbers". When the tests
get harder, it fails in a specific place: it does not reliably see a 5% difference in a player, and on
borderline trades a single run can flip on its own. Its main practical failure is output format,
not judgement. An evaluation agent built from this workflow reached a similar picture for two other
models on its own and found an error in my toolkit, but its reports still needed checking.

For an analyst, the lesson is to use such an agent as a fast, consistent reader of evidence, not
as a source of insight. Check it against simple baselines and against your own verification.

---

### Appendix: where everything is

| What | File |
|---|---|
| Main results | `results/claude_v1/main250_cli/` (`summary.json`, `decisions.csv`, pair tables) |
| Recent-trade results | `results/claude_v1/recent16_cli/` |
| Disagreements with the simple rule | `results/claude_v1/main250_cli/disagreements/` |
| Harder tests and no-pressure repeats | `results/claude_v1/hard120_cli/` |
| Evaluation agent (code, Sonnet and Haiku suites, reports) | `nba_gm_opencode/evaluation_agent/`, `gm_workspaces/claude_eval_agent/` |
| Pilot results | `results/claude_v1/pilot54_cli/` |
| My verification | `results/claude_v1/VERIFICATION_CHECKS_PRIVATE.xlsx` and my trade review workbook |
| Analysis scripts | `nba_gm_opencode/src/analyze_claude_main250.py`, `analyze_claude_recent16.py`, `analyze_claude_pilot.py`, `compare_student_trades.py` |
| Full mistakes log | `docs/development_history/mistakes.md` |
| Raw run records | `nba_gm_opencode/runs_claude_v1/` and `nba_gm_opencode/evaluator/claude_v1/` |
