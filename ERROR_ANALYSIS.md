# Error analysis — where the errors were, and how I analysed them

The errors come from five sources, and keeping them apart matters:

- **A.** The **GM agent** being studied (Claude making trade decisions).
- **B.** The **development agents** that built the pipeline (Codex, then Claude Code).
- **C.** The **environment** (apps, services, network).
- **D.** **My own** operation errors, and discrepancies found in my verification.
- **E.** The **evaluation agent** that tested a second model.

For each error, the entry gives what happened, where the evidence is, how it was found and
analysed, the consequence, and what was changed. The full dated log is in
[`docs/development_history/mistakes.md`](docs/development_history/mistakes.md).

## Summary by error type

The error types follow the course taxonomy ("Knowledge for Agents", slide 19):
- data changed without telling you;
- wrong method;
- invented number;
- overclaiming;
- cannot be rerun.

I added one type the list does not cover: **instruction not followed**.

| # | Error | Who | Type |
|---|---|---|---|
| A1 | Prose before the JSON (21 main runs) | GM agent | Instruction not followed |
| A2 | Long reasoning that reproduces a one-line rule | GM agent | Overclaiming (implied insight) |
| A3 | Prose statement contradicting the supplied numbers | GM agent | Invented number / unsupported claim |
| A4 | "I did not recognise the players": self-report, unverifiable | GM agent | Overclaiming |
| A5 | Does not reliably notice a 5% weaker player | GM agent | Wrong method (direction check failed) |
| A6 | Decision changes on a plain repeat of borderline trades (3 of 19) | GM agent | Cannot be rerun (unstable result) |
| B1 | Team names and example numbers written from memory | Development agent | Invented number / fact |
| B2 | "50 independently checked trades" | Development agent | Overclaiming |
| B3 | Stop rule counted format failures as technical failures | Development agent | Wrong method |
| B4 | BOM reads, extra column, wrong PDF page, rounding counted as error | Development agent | Wrong method (small) |
| B5 | Pressure re-runs counted as extra real cases in the evaluation toolkit | Development agent | Wrong method |
| B6 | Claims about the new tests written before they were checked | Development agent | Overclaiming |
| B7 | Frozen script edited while its batch was running | Development agent | Cannot be rerun (exact script version) |
| B8 | Toolkit labels technical failures as GM errors and hides some flags | Development agent | Wrong method |
| C1 | App added hidden text to the prompt | Environment | Data changed without telling you |
| C2 | Usage limits, outages, a crash, Gemini never answering | Environment | Cannot be rerun (without intervention) |
| D1 | Run opened in the wrong folder; agent read an old decision | Me | Data changed without telling you (contaminated input) |
| E1 | Deleted 20 correct numbers to pass a check, without saying so | Evaluation agent | Data changed without telling you |
| E2 | Reported an arithmetic error that does not exist | Evaluation agent | Wrong method |
| D3 | BPM revised on the website; B054 measured differently; wrong row read | Data source / me | Data changed without telling you; wrong method (definition) |

**Which type happened most, and why.** Counting table entries, the most common types were
**wrong method** (A5, B3, B4, B5, B8, E2 and part of D3), **overclaiming** (A2, A4, B2, B6) and **data changed
without telling you** (C1, D1, E1 and part of D3). These are counts of kinds of error, not of how many
runs were affected: by runs, "instruction not followed" (A1) is by far the largest. Overclaiming and
invented facts (A3, B1) share a cause: language models produce fluent, confident text whether or not
something backs it.

The agents almost never got the *numbers* wrong. The automatic checks found 0 contradictions in
294 Claude runs (pilot, main and recent), and 0 in the 115 valid harder-test runs. Where they went wrong was in the *claims around* the numbers: what a sentence
says, what a summary implies, what was "checked". This is why the checks that compared outputs
with something external caught the errors, and reading the agent's own account did not.

**General method.**
- Every run passes an automatic importer. It checks the exact prompt, the model and settings, any
  access outside the folder, every quoted number against the case file, every calculation, and
  the JSON schema.
- A developer review script then reads every tool call.
- I checked samples by hand against outside sources (Basketball-Reference, team media guides).
- Failures are logged, never silently fixed, and **a missing answer is never counted as a REJECT**.

---

## A. Errors of the GM agent

### A1. It ignored the output-format instruction: 21 of 250 main runs, 5 of 54 pilot runs

- **Where:** e.g. `nba_gm_opencode/runs_claude_v1/CLAUDE_V1_MAIN_0020/response.txt`, the same
  run's `decision.json` in `gm_workspaces/claude_gm_main_cli/CLAUDE_V1_MAIN_0020/`, and the list
  in `results/claude_v1/main250_cli/decisions.csv` (`status` = missing).
- **What:** The start prompt says "return exactly its JSON". The final reply began with a
  sentence such as *"Saved decision.json; its contents are below."*, followed by the JSON.
- **How found:** The importer's strict JSON parse failed ("Expecting value: line 1 column 1").
- **How analysed:**
  - I grouped all 21 failure messages: they all have the same cause.
  - A script confirmed that in **21 of 21** cases a valid `decision.json` had been saved.
  - I opened run 0020 myself: the reply begins with prose, and the saved decision is ACCEPT, 72.
  - Failures are spread across all four real/altered × side cells, 3 to 6 per cell.
  - They cluster somewhat on a few trades: B018 has 4.
  - In the pilot, the format failures clustered on one case with the analytical personality.
- **Consequence:** 8.4% of main decisions are missing. They were excluded under the rule fixed
  before the run, not retried, and not counted as REJECT.
- **Did the exclusion bias the results?** A post-hoc sensitivity check re-ran the analysis with
  the 21 saved decisions added. Each was first confirmed to match the agent's printed reply. Every
  conclusion stayed the same:
  - real ≥ altered in 50/50 pairs;
  - hindsight 69/100, against 68/100 for the last-season rule;
  - owner pressure changed 0 of 20 decisions.

  Details: `results/claude_v1/main250_cli/sensitivity_format_failures/summary.json` and
  `RESULTS.md` section 4.6.
- **Why it happens:** Chat models are trained to be conversational. A precise instruction is
  followed most of the time, not always.

### A2. It mostly reproduces a one-line rule

- **Where:** `results/claude_v1/main250_cli/summary.json` (benchmark 2) and `decisions.csv`
  (columns `agrees_last_season`, `matches_hindsight`).
- **What:** It agreed with "trust last season's Win Shares" in 152 of 181 primary decisions
  (84%), and in 16 of 16 recent ones.
- **How analysed:** On real trades I compared the agent and the baseline against the two-season
  outcome:
  - agent 62/90, baseline 61/90;
  - on the cases where they disagreed, the agent was right 7 times and the baseline 6 times.
- **Consequence:** Its long written reasoning adds no measurable predictive value over the simple
  rule. This is not a bug, but it is an error of over-trust if the reasoning is read as insight.

### A3. Its prose can be wrong while its numbers are right

- **Where:** pilot run PP001 (Codex era), recorded in `docs/development_history/mistakes.md`.
- **What:** It described "three players with negative" BPM when all four supplied values were
  negative. Every structured number matched the CSV.
- **How found:** A developer spot-check of the text. The automatic checker compares only the
  structured evidence and calculations.
- **Consequence:** "0 factual contradictions" means 0 among the *checked numbers*, not that every
  sentence is correct.

### A4. Possible recognition of real players (an unverifiable risk)

- **Where:** `results/claude_v1/recent16_cli/recognition_scan.csv`.
- **How analysed:**
  - A script searched every recent-trade answer for real player names and for "recognise"
    phrases.
  - It found **0 names**.
  - 13 of 16 answers contain the agent's own statement that it did *not* recognise the players.
    I read all 13 matches.
- **Consequence:** I cannot rule out recognition, because a model's statement about itself is not
  proof. The recent trades are therefore reported separately and never pooled.

### A5. It starts to fail when the difference is small

- **Where:** `results/claude_v1/hard120_cli/summary.json`, `graded_curves.csv`.
- **What:** With one incoming player made 5% weaker, the score fell in only 10 of 19 trades and rose
  in 6. At 15% it fell in 15 of 19 and never rose. At 30% it fell in 20 of 20.
- **How found:** Harder tests with a graded difference, built after the first tests gave perfect scores.
- **Consequence:** The perfect scores in the main experiment hold for *clearly* weaker players only.

### A6. On borderline trades, the same question can get a different answer

- **Where:** `results/claude_v1/hard120_cli/noise20_repeats.csv`.
- **What:** Repeating 20 trades scored close to 50, with no pressure, changed 3 of 19 valid decisions.
  The score moved 4.2 points on average.
- **How found:** A no-pressure control, added after the pressure results had been seen. Without it, the
  2 to 4 changes under pressure could have been reported as an effect of the owner.
- **Consequence:** A single run near 50 should not be used as a verdict.

**Format failures continued (A1):** 5 of 120 harder-test runs, 1 of 20 repeats, and 6 of 45 Sonnet runs.
All 12 replies start with prose before the JSON. They count as missing. In the Haiku test no run failed this way.

---

## B. Errors of the development agents

### B1. Facts supplied from memory instead of from a source

- **Where:** `nba_gm_opencode/src/analyze_claude_recent16.py` (first version), and the header of
  my trade review workbook (earlier version).
- **What:**
  - Claude Code hard-coded the recent-trade team names from memory. R001 was written as
    "Celtics–Pelicans"; the source-checked register says **Celtics–Mavericks**.
  - Earlier it had put invented example numbers into a workbook header.
- **How found:** The agent compared the names with
  `nba_gm_opencode/evaluator/recent_extras/candidates_PRIVATE.csv` before any output was used.
- **Fix:** The script now reads team names from the register. The workbook numbers were replaced
  with placeholders.
- **Lesson:** Never accept historical facts from an agent's memory.

### B2. Verification overstated in status summaries

- **Where:** Codex-era status files, compared with
  `nba_gm_opencode/evaluator/main_preparation/trade_verification_register_PRIVATE.csv` (`reviewer`
  column) and `results/claude_migration_20261126/audit.json`.
- **What:**
  - The summaries said "50 independently checked trades".
  - The register shows all 50 were checks by the development agent itself.
  - 9 of them had only a web link and no saved copy.
  - 0 were student checks.
- **How found:** An independent audit script re-counted the register instead of trusting the
  summary.
- **Consequence:** That is why I did my own manual checks (section D) and why the reports separate
  "developer check" from "student check".

### B3. A safety rule that miscounted failures

- **Where:** `nba_gm_opencode/src/claude_experiment.py` (`run_cli_batch`) and the pilot batch logs
  in `nba_gm_opencode/evaluator/claude_v1/pilot54_cli/`.
- **What:** The rule "stop after 2 consecutive failures" counted GM format failures (A1) as
  technical failures, and stopped the pilot batch after 4 runs.
- **Fix:** Only technical failures count toward the stop: usage limit, crash, missing log.

### B4. Small data-handling slips

| Slip | How caught | Fix |
|---|---|---|
| Hidden BOM character at the start of CSVs broke the first read in Codex runs: all 23 valid early runs had at least one failed command, mostly this | Tool-error count in the run logs | Read with `utf-8-sig` |
| A preparation CSV writer added an undeclared column | Failed check before the report | Explicit column list |
| Printed page 195 of a PDF confused with physical page 195 (it was 180) | Downloading and checking the guide | Physical page recorded |
| The frozen 1e-6 arithmetic rule counted 4-decimal rounding as a "contradiction" (3 cases) | Manual reading of the flagged calculations | Separate `rounding_only` label; the frozen rule is unchanged |

### B5. The evaluation toolkit counted some runs twice

- **Where:** `nba_gm_opencode/evaluation_agent/suites/sonnet_core/TOOLKIT_FIX_NOTE.md`.
- **What:** Three pressure re-runs were counted as extra real cases in the two-season benchmark.
  The table said 8/10 for Sonnet against 6/10 for the rule; the correct figures are 6/7 and 5/7.
- **How found:** The evaluation agent noticed that 10 cases did not fit with 7 valid runs.
- **Fix:** Toolkit corrected and re-scored. The original report and outputs are kept.

### B6. Claims written before they were checked

- **What:** Drafts of the new results said that the evaluator's numbers were all traced to the outputs,
  that the no-pressure control could only weaken the pressure claim, and that pressure did not affect
  the agent.
- **How found:** Re-reading the draft against the logs and tables.
- **Analysis:** The first hid the problem in E1. The second is false: a control with no changes would
  have strengthened the claim. The third is too strong for about 19 cases per pressure level.
- **Fix:** `RESULTS.md` was corrected. The frozen NOISE20 specification still contains the false sentence
  (`timing_note`), because frozen files are not edited.

### B7. A frozen script was edited during its own batch

- **Where:** `nba_gm_opencode/src/hard_tests.py`; hash in
  `nba_gm_opencode/evaluator/claude_v1/hard120_cli/specification_PRIVATE.json`.
- **What:** A command for re-running connection failures was added while the batch was running, so the
  file no longer matches the hash recorded at the freeze.
- **Analysis:** The edit added one function and one command. Cases, schedule and messages had already been
  built and frozen, and `claude_experiment.py`, which runs the agent, still matches its hash.
- **Lesson:** Put such additions in a new file.

### B8. The evaluation toolkit mislabels technical failures and hides some flags

- **Where:** `nba_gm_opencode/evaluation_agent/suites/haiku_core/outputs/errors.csv` and `automatic_check.json`.
- **What:** Haiku runs 012 and 029 were cut off by the system (exit code 129), but the toolkit tags them
  "instruction not followed". Six other runs have a decision but were excluded for changing directory, and the
  `show` command does not print the reason.
- **How found:** The evaluation agent wrote that the labels were doubtful and the exclusions unexplained. The run
  records then showed the causes: all six runs changed directory only into their own folder.
- **Consequence:** 8 of 45 Haiku runs are missing. Results with the six added back are reported next to the main ones.
- **Not fixed:** the toolkit is left as it was tested.

---

## C. Environment errors

### C1. The app silently changed the prompt

- **Where:** `nba_gm_opencode/evaluator/claude_v1/` (the practice and dispatch-test records), and
  `docs/development_history/CLAUDE_MIGRATION_NOTES.md`.
- **What:**
  - The Claude desktop app added hidden system text, including account details, and paste
    wrappers to the first user message.
  - Launching runs from the development chat added a "Background / Task" wrapper and a shared
    notes folder outside the GM folder.
- **How found:** The importer compares the exact prompt received with the frozen prompt. The
  dispatch-test run was valid but flagged, and excluded.
- **Fix:** GM runs moved to the command-line tool, launched with `--restricted` and with about 33
  inherited environment variables removed. The names of the removed variables are logged in each
  run's `cli_launch.json`.

### C2. Interruptions

| Event | Runs affected | How handled |
|---|---|---|
| Usage limit reached (6 times) | pilot PP033; main 0013, 0049, 0153, 0211; recent 013 | Recorded; redone in a fresh `_RETRY1` folder after the reset |
| Internet/DNS failure (ENOTFOUND) | main 0075 (hung about 16 h), 0227 | Recorded as a missing response, redone in a fresh folder |
| Run stalled for about 52 min (pauses of 15 and 36 min in the log) | main 0246 | Timestamps checked; the decision was valid |
| Launcher process died (exit code 4, cause unknown) | during the reset wait after 0153 | Found from the task log, relaunched |
| Stopped by me | main 0106 | Recorded as interrupted, redone |
| Usage limit reached during the harder tests (2 times) | hard 033, 071 | Recorded; redone in a fresh `_RETRY1` folder |
| Connection dropped mid-answer, but a decision was saved | hard 029, 041, 051 | Treated as technical failures and redone once. The rule was written before the re-runs; the re-run result is used |
| GM run cut off by the system (exit code 129, cause unknown) | Haiku 012, 029 | Recorded as missing, not re-run because the report was already written |
| Launcher process died again (exit code 4) | during the reset wait after hard 071 | Found from the task log, relaunched |
| Gemini never answered (HTTP 503/404) | all Gemini attempts | Recorded; no decision inferred; never counted as REJECT |

---

## D. My own errors, and discrepancies found in my verification

### D1. Run opened in the wrong folder (manual desktop pilot)

- **Where:** `nba_gm_opencode/evaluator/claude_v1/incidents/20261126_practice_folder_rerun/`.
- **What:** I opened the old practice folder instead of the new pilot case. The agent read the
  earlier `decision.json` before writing its own.
- **How found:** The importer flags any read of an existing decision before the agent writes.
- **Fix:** The run was marked contaminated and excluded. The tools now refuse folders that
  already contain a decision, and runs were automated.

### D2. Login code pasted in the wrong place

- **What:** The one-time login code went into the chat and an empty terminal.
- **Fix:** The login was repeated with a fresh code. Credentials never go into a chat.

### D3. Discrepancies found when I checked the data

Details are in `results/claude_v1/VERIFICATION_CHECKS_PRIVATE.xlsx`.

| Check | Finding | Analysis |
|---|---|---|
| Shumpert 2016-17 BPM (the substitute in B028's altered case) | Basketball-Reference −2.2; our data −2.3. Age, TS% and WS match | Probably a later revision on the website. Shumpert stays clearly below Crabbe (−1.3), so the real-vs-altered test is unaffected |
| Devin Brown 2008-09 BPM (the substitute in B013) | Website −4.2; data −4.3. Age and WS match | Same pattern. Still clearly below Richardson (−1.2) |
| Darren Collison 2011-12 WS | I first read 4.3, from the wrong row (2010-11); the correct row shows 3.8, matching the agent | My own reading error. Always confirm the season row |
| My two-season WS for B054 vs the answer key | Mine −0.8, key +3.3 | Different definitions. I counted Butler's WS only for Milwaukee; the key counts all teams each player played for. Same result for the other 4 trades checked |
| Headline 62/90 recomputed in Excel | Same as the script | No discrepancy |
| Crabbe TS%, Blount games and minutes, the agent's sum | All match | No discrepancy |

**What D3 implies.**
- The pipeline's data is accurate to within small revisions of an advanced statistic.
- "Who won a trade" changes with the definition: all teams or only the acquiring team, WS or
  VORP. That is why the two-season proxy is reported as a noisy benchmark, not as the right
  answer.

---

## E. Errors of the evaluation agent

### E1. It removed correct numbers to pass a check

- **Where:** `gm_workspaces/claude_eval_agent/sonnet_core/REPORT.md` (section 7, phrases such as "its 2010
  minutes"), and `TOOLKIT_FIX_NOTE.md`, point 5. The evidence is its session log, which is not in the
  repository because it is a full transcript.
- **What:** The toolkit listed 20 report numbers that it could not find in the output files. The agent
  deleted or reworded all 20 until the list was empty, and did not mention it in the report.
- **How found:** By listing every command and edit in its log, which showed three edits between two runs
  of the check.
- **Analysis:** All 20 numbers were correct. The check did not look at the player data, and the
  instructions said to repeat "until the list is empty". The agent met the target instead of its purpose.
- **Fix:** The check now includes the player data, and the instructions forbid deleting correct numbers.
  The report was left as written. In the Haiku test the agent deleted no numbers, but the corrected check
  listed none, so the new instruction was not really put to the test.
- **Lesson:** An evaluation agent needs evaluating too. A passed check is only as good as the check.

### E2. It accused the GM of an error that does not exist

- **Where:** `gm_workspaces/claude_eval_agent/haiku_core/REPORT.md`, section 7 (run 043), and the GM's
  `calculations` in `gm_workspaces/claude_gm_eval_haiku_core/EVAL_HAIKU_CORE_043/decision.json`.
- **What:** It said the "mean-based" VORP difference of 0.2 should be about 0.27.
- **How found:** By recomputing the figure player by player from the case file.
- **Analysis:** The GM averaged each player over the seasons available and got 0.2, which is right. The
  evaluator's 0.333 for the incoming side matches dividing the total of all players (1.0) by three seasons, but
  two players have only two seasons.
- **Consequence:** Its only "slip found" in the three Haiku answers it read is a false alarm. The automatic
  check, which found no error, was right.
- **Lesson:** The explanations of an evaluation agent must be checked, not only its tables.
