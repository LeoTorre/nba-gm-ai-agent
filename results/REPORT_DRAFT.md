# Can an AI general manager judge NBA trades? Evidence, pressure and the limits of an agent

*20595 Business Analytics — Individual AI Project*

> **DRAFT written with Claude Code (29 Nov 2026) from the project's result files and the
> student's own verification checks. The student must review, edit and take responsibility for
> the final text, and disclose AI assistance as the course requires.** Every number names the
> file in `results/` it comes from.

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

**The three evaluation benchmarks** (from the professor's feedback), reported separately because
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

A missing run is never counted as a REJECT.

*Sources: `results/claude_v1/pilot54_cli/summary.json`, `results/claude_v1/main250_cli/summary.json`,
`results/claude_v1/recent16_cli/summary.json`.*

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
are never mixed. The data is public NBA statistics with no personal data. I asked the professor
whether using Claude instead of the listed free models is acceptable.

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

**Interpretation.** Judged by what happened, the agent is right about two-thirds of the time.
That is no better than a one-line rule. Despite long, careful-sounding reasoning, it essentially
reproduces "recent production continues". The two-season proxy is noisy: a trade can be a good
bet and still turn out badly through injury or role changes. So 69% says more about how hard the
problem is than about the agent's quality.

*Source: `results/claude_v1/main250_cli/summary.json` (benchmark 2), `decisions.csv`.*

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
proof that pressure can never matter.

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
  same decision, with a mean score difference of 1.5. In contrast to Kohler et al. (2026), this
  agent was very stable on repeats.
- **Factual accuracy.** Zero quoted numbers contradicted the case files, and zero calculations
  were wrong beyond rounding, across 229 + 49 + 16 runs.
- **Format failures.** These are the main weakness: 21 of 250 main runs (8%) and 5 of 54 pilot
  runs. In every main-experiment case the agent saved its decision correctly. Its final reply,
  however, began with a sentence such as "Saved decision.json; its contents are below." instead
  of the JSON alone, as instructed. Under the rule fixed in advance, these runs count as missing.
  They were not retried and not counted as REJECT.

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

## 5. Verification: what I checked, how, and against what

All checks below were done by me on 29 November 2026 and recorded in
`results/claude_v1/VERIFICATION_CHECKS_PRIVATE.xlsx`. They were done in addition to the automatic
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
  the altered one 74, as expected. *[Add your judgement of whether Shumpert is a fair substitute.]*
- **B013 real vs altered.** Quentin Richardson was replaced by Devin Brown. Brown's age (30) and
  WS (0.1) match. **His BPM shows −4.2, while our data has −4.3.** Richardson's BPM (−1.2)
  matches. The agent's scores were 78 (real) and 62 (altered). *[Your judgement.]*
- **Free pick, B048.** I confirmed the two case files differ only by the added optional pick. The
  agent's score rose from 44 (REJECT) to 54 (ACCEPT).
- **Synthetic case.** I computed the guaranteed payoff myself: received 2 × 4 = 8, given 2 × 1 = 2.
  The correct verdict is ACCEPT, and the agent said ACCEPT with a score of 92.

**5. One format failure inspected** (run 0020).
- The reply began with "Saved decision.json; its contents are below." and then gave the JSON.
- The saved file holds a valid decision: ACCEPT, score 72.
- *[Your view on whether excluding such runs is right.]*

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

**What verification showed.**
1. The agent's quoted numbers and arithmetic were accurate.
2. The data pipeline was accurate too, apart from two BPM values that differ by 0.1 from today's
   Basketball-Reference. The likely cause is that the site revised these values after our data
   was collected. In both cases the substitute remains clearly weaker, so the benchmark is
   unaffected.
3. "Who won" depends on the definition. B054 and B016 both change winner depending on whether
   you count all teams, only the acquiring team, WS or VORP.

## 6. Reflection: what went wrong, why, and what it implies

I worked with two kinds of AI agent:
- **the GM agent being studied;**
- **development agents (Codex, then Claude Code)** that wrote the code, prepared the cases and
  ran the batches.

Both made mistakes, and they teach different lessons.

**1. The GM agent ignored an exact output instruction 8% of the time.**
- **What:** It wrote a friendly sentence before its JSON, although told to return only the JSON.
- **Why:** Chat models are trained to be conversational, and instructions are followed most of
  the time, not always.
- **How found:** The strict importer rejected the reply. I inspected one case myself.
- **Implication:** Any automated use of an agent needs a strict output check and a rule, fixed
  in advance, for near-misses. Excluding them silently could bias results if they cluster on
  certain cases. In the pilot they clustered on one trade.

**2. Fluent reasoning hid a very simple strategy.**
- **What:** The agent's long explanations looked thoughtful, but it agreed with "trust last
  season's WS" in 84% of decisions and was no more accurate.
- **How found:** I would not have seen this without a trivial baseline.
- **Implication:** Always compare an agent with the simplest possible rule before crediting it
  with insight.

**3. Correct numbers do not guarantee correct prose.**
- **What:** A pilot answer described "three players with negative" BPM when all four supplied
  values were negative, although every structured number was right.
- **Implication:** Automated checks cover only what they check. The text must be read, or
  treated as unverified.

**4. A development agent supplied "facts" from memory.**
- **What:** While writing an analysis script, Claude Code typed one recent trade's teams from
  memory and got one wrong: it wrote Celtics–Pelicans instead of Celtics–Mavericks. Earlier, it
  had inserted invented example numbers in my workbook. Both were caught before use.
- **Implication:** Historical facts must come from a file or source, never from an agent's
  memory.

**5. Agent summaries overstated what was verified.**
- **What:** Earlier status notes described "50 independently checked trades". The register
  showed they were all checks by the development agent itself, and none by a person.
- **Implication:** Read the underlying records, not the agent's summary of them. Keep machine
  checks and human checks clearly separate. That is why I did my own checks.

**6. The environment changed what the agent saw.**
- **What:** The Claude desktop app silently added hidden text to the first prompt. Starting runs
  from the development chat added a wrapper and a shared notes folder.
- **How found:** Comparing the exact prompt received with the frozen prompt.
- **Implication:** "A fresh session" is not automatically isolated. Isolation has to be built
  and tested, which is why the runs moved to a cleaned command-line launcher.

**7. Interruptions are normal.**
- **What:** Usage limits (6 times), two internet outages (one run hung for about 16 hours), a
  50-minute stall and an unexplained crash of the launcher.
- **Implication:** Plan for interruptions. Record them, redo the run in a fresh folder, and never
  count a missing answer as a REJECT.

**8. My own mistakes.**
- **Wrong folder:** I once opened the wrong folder for a manual run, and the agent read an
  earlier decision before writing its own. The run was excluded, and the tools now refuse
  folders that already contain a decision. Repetitive manual steps are where human errors happen,
  so automate them and add checks.
- **Wrong row:** during verification I first read the wrong season row on Basketball-Reference.
  Checking which row and which season matters as much as the number.

**What I would do next time.**
- Fix failure rules and baselines before running.
- Compare every agent result with a trivial rule.
- Never accept agent-supplied facts without a source.
- Do my own checks early rather than at the end.
- Treat agreement between the agent, the proxy and my judgement as evidence, not proof.

*[Add 2–3 sentences of your own: what surprised you most, and how much you would now trust an
AI agent for a real decision.]*

## 7. Limitations

- **One observation per case.** The main experiment ran each cell once. Repeatability was
  measured only in the pilot.
- **Small secondary tests.** Pressure and personality were tested on 5 trades in the main
  experiment, so they are exploratory.
- **A noisy measure.** Two-season WS is retrospective, ignores salary, fit and alternatives, and
  is not causal.
- **Narrow scope.** One model, one prompt set, offseason trades involving players only.
- **Excluded runs.** 8% of main runs are missing because of format failures.
- **Recognition.** Recent trades may be recognised from training data, even with anonymous IDs.
- **The brief's model list.** The GM runs used Claude rather than the free models listed in the
  brief. The data contains no personal information.

## 8. Conclusion

The agent responds to evidence in the expected direction whenever that direction is clear. It
quotes numbers accurately and is not moved by owner pressure. But it does not predict trade
outcomes better than "trust last season's numbers". Its main practical failure is output format,
not judgement.

For an analyst, the lesson is to use such an agent as a fast, consistent reader of evidence, not
as a source of insight. Check it against simple baselines and against your own verification.

---

### Appendix: where everything is

| What | File |
|---|---|
| Main results | `results/claude_v1/main250_cli/` (`summary.json`, `decisions.csv`, pair tables) |
| Recent-trade results | `results/claude_v1/recent16_cli/` |
| Pilot results | `results/claude_v1/pilot54_cli/` |
| My verification | `results/claude_v1/VERIFICATION_CHECKS_PRIVATE.xlsx` and my trade review workbook |
| Analysis scripts | `nba_gm_opencode/src/analyze_claude_main250.py`, `analyze_claude_recent16.py`, `analyze_claude_pilot.py`, `compare_student_trades.py` |
| Full mistakes log | `mistakes.md` |
| Raw run records | `nba_gm_opencode/runs_claude_v1/` and `nba_gm_opencode/evaluator/claude_v1/` |
