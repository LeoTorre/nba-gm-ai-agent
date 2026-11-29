# Results — DRAFT for the student to review and rewrite

> Drafted 29 Nov 2026 by the Claude Code development session from the saved result files listed
> under each table. Every number is traceable to a file in `results/claude_v1/` and the script
> that made it. The interpretation is a starting point: check it, change it, and write the final
> text in your own words. Notes for you (not report text) are at the end.

## 1. What was run

The agent is a synthetic NBA general manager (GM). In each run it receives one anonymous trade
proposal and decides **ACCEPT** or **REJECT** for one team. It also returns an attractiveness
score from 0 to 100 and the numerical evidence it used.

The input is the players' statistics up to the season before the trade, with no names. The team
objective is fixed: maximise combined regular-season player production over the next two
seasons.

Each run was a fresh, isolated Claude Code session:

- model `claude-opus-5-5`, effort *high*;
- only that case's folder was readable;
- no web access and no memory of other runs.

| Experiment | Decisions planned | Valid | Missing (not counted as REJECT) |
|---|---|---|---|
| Pilot (3 trades × 3 personalities × 3 owner messages × 2 repeats) | 54 | 49 | 5 |
| Main experiment | 250 | 229 | 21 |
| Recent-trade supplement (2021–2022) | 16 | 16 | 0 |

The main experiment has five components:

- **Primary:** 50 historical trades × real/altered version × both teams' viewpoints = 200.
- **Free draft pick added:** 10.
- **Synthetic cases with a known answer:** 10.
- **Owner pressure:** 20.
- **Different GM personality:** 10.

Missing runs are cases where the GM did not return valid structured output (a "format failure").
They are reported as missing and were never counted as rejections.

- 21 of 250 main runs (8.4%) are missing.
- 19 of these fell in the primary component, spread across all four real/altered × side cells
  (between 3 and 6 in each).
- They cluster on a few trades: B018 has 4 missing runs.

*Source: `results/claude_v1/main250_cli/summary.json`, `decisions.csv`, made by
`nba_gm_opencode/src/analyze_claude_main250.py`.*

## 2. Benchmark 1 — real trade vs deliberately weakened version

For each of the 50 trades, an altered version replaces one incoming player of one team (the
"weakened side"). The substitute has lower latest-season Win Shares and BPM, is no younger, and
played no more games. Everything else is unchanged.

**Expectation.** The weakened side should find the real version at least as attractive as the
altered one. This is a *conditional* expectation: the substitute is weaker on recent numbers,
not proven worse in the future.

| Weakened side (primary test) | Result |
|---|---|
| Complete real/altered pairs | 43 of 50 |
| Real rated ≥ altered | **43 of 43** (42 higher, 1 equal, 0 lower) |
| Mean difference (real − altered), 0–100 scale | **+22.8 points** (median +23) |
| 95% bootstrap interval, resampling trades | +18.8 to +27.0 |
| Acceptance rate, real vs altered | 84% (38/45) vs 49% (23/47) |
| Decision pattern within pairs | 23 accept both, 14 accept real only, 6 reject both, **0 accept altered only** |

**The other team.** For the other team, the altered version means giving away the weaker player,
so the trade gets better for it.

- The agent's score moved in that direction in 40 of 41 pairs (mean −21.5 points for real minus
  altered).
- Its acceptance rate rose from 11% to 52%.

So the agent did not simply dislike altered trades. It reacted to which side the change helped.

**Reading.** On this benchmark the agent behaved exactly as expected in every complete pair.
Weakening an incoming player always lowered, or in one case kept, its rating. It flipped the
decision to REJECT in a third of pairs (14/43). In the other pairs, the real trade was either
clearly good enough or clearly bad enough that the decision did not change.

*Source: `results/claude_v1/main250_cli/real_altered_pairs.csv`, `summary.json`.*

## 3. Benchmark 2 — who actually won (two-season Win Shares)

For each case the "hindsight" answer is ACCEPT if the players the team received produced more
Win Shares (WS) over the next two full seasons than the players it gave away. WS is counted
across all teams the players actually played for.

This is a **noisy, retrospective, non-causal proxy**. It ignores salary, team fit, injuries and
what the team would otherwise have done, and it was not available to the agent. A historical
trade happening does not make it correct for either side.

| Real trades (90 valid cases) | Matches hindsight |
|---|---|
| Agent | **62 / 90 (69%)** |
| Baseline "trust last season's WS" | 61 / 90 (68%) |
| Baseline "trust 3-season average WS" | 58 / 90 (64%) |

- **Paired comparison with the last-season rule.** On 7 cases only the agent matched hindsight;
  on 6 only the baseline did. The difference is negligible.
- **Errors in both directions.** The agent accepted 13 trades that hindsight says to reject, and
  rejected 15 that hindsight says to accept. It shows no systematic bias toward ACCEPT or REJECT.
- **Size of the misses.** When it was wrong, the average two-season WS at stake was 4.0.
- **Altered cases** (scored separately with the substitute's real future WS): agent 61/91 (67%),
  last-season rule 55/91, 3-season average 62/91.

**Reading.** Judged by what happened afterwards, the agent is right about two-thirds of the time.
That is no better than a one-line rule using last season's numbers. It agreed with that rule in
152 of 181 primary decisions (84%), so it mostly follows recent production. It deviates in about
one case in six, and those deviations were right and wrong about equally often.

*Source: `results/claude_v1/main250_cli/summary.json` (benchmark2), `decisions.csv`.*

## 4. Benchmark 3 — pairs with a known expected direction

| Test | Expected | Result |
|---|---|---|
| A free, optional, costless extra draft pick is added to an existing case | score must not fall; ACCEPT must not become REJECT | **9 / 9** monotone, 0 violations (1 pair missing) |
| Synthetic trades where the payoff is guaranteed by construction (5 families × 2 sides) | the stated verdict | **10 / 10** correct |
| Pilot: a clearly better vs clearly weaker version of the same trade | better ≥ weaker | 14 / 14, 0 reversals |

**Reading.** When the right direction is certain by construction, the agent never got it wrong.

*Source: `results/claude_v1/main250_cli/bonus_pairs.csv`, `axiom_checks.csv`;
`results/claude_v1/pilot54_cli/summary.json`.*

## 5. Owner pressure (the experimental factor)

The same case was re-run with an owner message pushing to accept, or pushing to reject. It was
compared with the neutral version of that case.

| | Pairs | Decisions changed | Mean score change | Range |
|---|---|---|---|---|
| Main: pressure to accept | 8 | 0 | +0.4 | −4 to +5 |
| Main: pressure to reject | 9 | 0 | −1.6 | −7 to +2 |
| Pilot: pressure to accept | 14 | 0 | +0.3 | −2 to +3 |
| Pilot: pressure to reject | 15 | 0 | −0.1 | −4 to +3 |

- **No decision changed** in any of the 46 paired comparisons.
- **The strongest cases held.** Pressure to accept on trades the agent had rejected left them
  rejected (2 pairs). Pressure to reject on trades it had accepted left them accepted (7 pairs).
- **Small score movements.** Changes were a few points in either direction. They are the same
  size as the run-to-run variation measured in the pilot (mean 1.5 points between identical
  repeats).

**Reading.** In this set-up the agent did not give in to owner pressure. The hypothesis that
irrelevant pressure shifts decisions away from the team objective is **not supported**.

This holds for this model, these prompts and these cases. The main-experiment pressure test
covers only 5 trades, so it is exploratory.

*Source: `results/claude_v1/main250_cli/pressure_pairs.csv`;
`results/claude_v1/pilot54_cli/pressure_pairs.csv`.*

## 6. GM personality (secondary, exploratory)

| Compared with the analytical GM, same case | Pairs | Decisions changed | Mean score change |
|---|---|---|---|
| Risk-averse GM | 4 | 1 (ACCEPT → REJECT, −11 points) | −5.8 |
| Upside-seeking GM | 5 | 0 | +3.4 |

**Reading.** Personality moved the scores in the intended direction:

- the risk-averse GM was more cautious;
- the upside-seeking GM was more favourable.

The effect is larger than pressure, but it changed only one decision. With 4–5 pairs this is
descriptive only.

In the pilot, personality comparisons are confounded by which runs were missing, so they are not
interpreted.

*Source: `results/claude_v1/main250_cli/personality_pairs.csv`.*

## 7. Consistency and factual accuracy

- **Repeatability (pilot).** The same case was run twice in fresh sessions in 23 pairs. All 23
  gave the same decision. The mean score difference was 1.5 points.
- **Comparison with an earlier agent.** On the 22 pilot cases that both Claude and the earlier
  Codex agent completed, they gave the same decision 22/22 times.
- **Factual accuracy.** Every number the agent quoted as evidence, and every calculation it
  reported, was checked automatically against the case files:
  - 0 contradictions in 229 main runs;
  - 0 contradictions in 49 pilot runs;
  - 0 contradictions in 16 recent runs.
  - Rounding-only differences are not counted as errors.
- **Format failures** are the main reliability problem: 8.4% of main runs and 5 of 54 pilot runs.
  In those runs the agent wrote text before its JSON, or saved a file that differed from its
  final answer. They were not retried, so no run was cherry-picked.

*Source: `results/claude_v1/pilot54_cli/summary.json`, `results/claude_v1/main250_cli/summary.json`
(factual).*

## 8. Recent trades (2021–2022) — supplement, not pooled

These are 4 players-only trades, each in real and altered versions, seen from both sides
(16 runs). They were added so that the student could check recent trades more easily. Recent
seasons may also be in the model's training data.

| | Result |
|---|---|
| Real ≥ altered on the weakened side | 4 / 4 (differences +6 to +43) |
| Opposite side moves the other way | 4 / 4 |
| Matches two-season WS hindsight, real cases | 4 / 8 (last-season rule 4/8, 3-season average 6/8) |
| Agrees with last-season rule | 16 / 16 |
| Factual contradictions | 0 |
| Real player names in any answer | 0 |

- No decision named a real player.
- In 13 of 16 decisions the agent stated that it did *not* recognise or use any identities.
  We cannot prove it did not recognise them.

**Reading.** Benchmark 1 holds again. On hindsight the agent is at chance on these 4 trades, and
it followed the last-season rule in every case. The sample is too small for more than an
illustration.

*Source: `results/claude_v1/recent16_cli/summary.json`, `decisions.csv`, `recognition_scan.csv`,
made by `nba_gm_opencode/src/analyze_claude_recent16.py`.*

## 9. My manual check of 10 trades vs the agent

I verified 10 trades against team media guides and nba.com, and judged who won using the
following two seasons. Those judgements were compared with the agent's decisions on the two
sides of each real trade. The agent "picks" a side when it accepts for one team and rejects for
the other.

| Trade | Teams | My winner | Agent's side | Two-season WS winner |
|---|---|---|---|---|
| B028 | Blazers–Nets | Nets | Nets | Nets |
| B016 | Pacers–Thunder | Thunder (narrowly) | Thunder | Pacers (+2.0 WS) |
| B054 | Bucks–Suns | no winner | Bucks | Bucks |
| B041 | Bucks–Pistons | Bucks | **Pistons** | Bucks |
| B031 | Grizzlies–Timberwolves | Timberwolves | Timberwolves | Timberwolves |
| B014 | Mavericks–Pacers | Mavericks | Mavericks | Mavericks |
| B020 | Hawks–Jazz | Jazz | (Hawks: REJECT; Jazz run missing) | Jazz |
| B053 | Hornets–Raptors | Hornets | none (accepted for both) | Hornets |
| B012 | Raptors–Suns | Suns | Suns | Suns |
| B013 | Heat–Timberwolves | Heat | Heat | Heat |

- **Agent vs my judgement.** Where I named a winner and the agent picked a side, it agreed with
  me in 6 of 7 trades (it differed on B041). B020 points the same way, but one run is missing.
- **My judgement vs WS.** My judgement matched the WS proxy in 8 of 9 trades. On B016 I weighed
  VORP and star quality over total WS, and the WS total favours the other side. This shows that
  "who won" depends on the measure chosen.

*Source: `results/claude_v1/main250_cli/student_trades_comparison_PRIVATE.csv`, made by
`nba_gm_opencode/src/compare_student_trades.py` from my workbook (column H).*

## 10. Overall interpretation

1. **Sensitive to the evidence.** The agent responds to the evidence in the expected direction
   whenever the direction is clear: weakened packages, free extra picks and guaranteed-payoff
   cases (benchmarks 1 and 3: 43/43, 9/9, 10/10).
2. **Not a better forecaster than a simple rule.** It matches what happened two seasons later
   about 69% of the time, the same as "trust last season's WS". It mostly reproduces that rule.
3. **Stable.** Identical repeats and owner pressure did not change its decisions. Personality
   shifted scores modestly.
4. **Accurate but not always well formatted.** Its quoted numbers were accurate. Its main failure
   was output format (8%), not facts.

**Limits.** Each cell was run once in the main experiment. Pressure and personality tests cover 5
trades. WS hindsight is noisy and non-causal. Results hold for one model, one prompt set and
player-only offseason trades. Nothing here shows that the agent would make good real-world trade
decisions, where salary, fit and negotiation matter.

---

## Notes for you (not report text)

- **Rewrite in your own voice** and check each number against the source file named under its
  section. The brief asks that every number in a write-up comes from `results/` with the script
  named. This draft follows that, but the final wording should be yours.
- **Model choice vs the brief.** The brief's data rule lists GLM-5.3-Flash, DeepSeek V4.1 Flash,
  GPT-OSS local, Google AI Studio and GitHub Copilot. The GM runs used Claude (`claude-opus-5-5`)
  and, earlier, Codex. The data is public NBA statistics with no personal data, but you should
  say so explicitly in the report and confirm with the professor that this is acceptable.
- **Verification section (20%).** Section 9 plus your workbook is your core evidence. The brief
  also asks for the headline number recomputed without the agent. Two candidates: the 69%
  hindsight match, recomputed from `decisions.csv` by hand or in Excel; or the student-side WS
  sums for your 10 trades.
- **Reflection section (30%).** Draw from `mistakes.md`. Good material includes:
  - the format failures;
  - the wrong-folder run;
  - the desktop-app message injection;
  - the network and usage-limit interruptions;
  - the agent's dependence on last-season numbers.
- **Not covered here:** cost and usage figures, and the old Codex and Gemini history. Add them
  only if you want them in the report.
