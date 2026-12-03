# AI General Manager for NBA trades — Individual AI Project (20595 Business Analytics)

An AI agent plays an NBA general manager. It reads one anonymous trade proposal and decides ACCEPT
or REJECT for its team, with a 0–100 attractiveness score and the numerical evidence it used. I
test whether it reacts to evidence in the right direction, whether it picks the side that actually
benefited, and whether an owner's pressure changes its decisions.

**Main finding in one line:**
- It reacts correctly when the direction is clear, but not reliably when a player is only 5% weaker.
- It quotes numbers accurately. No effect of owner pressure could be told apart from run-to-run noise.
- It predicts outcomes no better than "trust last season's Win Shares".
- Its main failure is output format: 8% of runs.
- An evaluation agent built from this workflow tested two other models (Sonnet and Haiku) on its own, but
  its reports still need a human check.

## The four required parts

| Required | File |
|---|---|
| 1. Code of the agents | [`agent/`](agent/): the GM agent itself. [`nba_gm_opencode/evaluation_agent/`](nba_gm_opencode/evaluation_agent/): the evaluation agent, which tests any GM agent in this format. [`nba_gm_opencode/src/`](nba_gm_opencode/src/): the code that builds cases, runs the agent, checks and scores it |
| 2. README | this file |
| 3. Error analysis | [`ERROR_ANALYSIS.md`](ERROR_ANALYSIS.md) |
| 4. Reflection (one page) | [`REFLECTION.md`](REFLECTION.md) |
| Analysis and results | [`RESULTS.md`](RESULTS.md) |

## How the repository is structured

```
agent/                      THE GM AGENT (what each fresh Claude session was given)
  CLAUDE.md                   standing instructions for the GM (its system-prompt part)
  profiles/                   the 3 personalities: analytical, risk_averse, upside_seeking
  owner_messages.json         the 3 owner conditions: neutral, pressure to accept, pressure to reject
  TOOLS.md, calculate.py      the only tool it may use: a small arithmetic helper
  output_schema.json          the JSON it must return
  START_PROMPT.txt            the exact user prompt of every run
  .claude/settings.json       tool permissions: no web, no sub-agents
  example_run_folder_MAIN_0001/  one complete run folder: inputs and the agent's decision.json
  legacy_opencode_version/    the first OpenCode version of the agent (before the move to Codex/Claude)

nba_gm_opencode/            CODE AND EXPERIMENT RECORDS (folder name kept from the first version)
  src/                        all Python code (see "Key scripts" below)
  main_experiment_PROPOSED/cases/   230 anonymous case folders used in the main experiment
  cases/, cases_recent_extras/      pilot/practice cases and the 16 recent-trade cases
  cases_hard_tests/           cases for the harder tests (5%, 15%, 30% weaker player; borderline trades)
  evaluation_agent/           THE EVALUATION AGENT: instructions, toolkit, GM definitions, Sonnet and Haiku test suites
  evaluator/                  answer keys, schedules, trade registers, per-run logs (see note below)
  runs_claude_v1/             every Claude run: decision.json, run_metadata.json, response.txt
  runs/, gemini_*/, local_runs/     earlier versions: Codex pilot runs, failed Gemini attempts, offline tests

gm_workspaces/              the exact folder each Claude run worked in (inputs + saved decision)
nba_gm_lab/datasets/        DATA: raw/ = dataset exactly as downloaded (never edited); prepared/ = derived
results/                    every table and summary, each made by one script
  claude_v1/main250_cli/      main experiment (250 runs)
  claude_v1/recent16_cli/     recent-trade supplement (16 runs)
  claude_v1/pilot54_cli/      pilot (54 runs)
  claude_v1/hard120_cli/      harder tests (120 runs) and no-pressure repeats (20 runs)
  claude_v1/VERIFICATION_CHECKS_PRIVATE.xlsx   my own verification checks
  manual_checks/STUDENT_TRADE_REVIEW_10_TRADES.xlsx  my manual review of 10 trades
docs/development_history/   plan, full dated mistakes log, status notes, instructions given to the development agents
```

**Where the brief's layout is.** The brief's folder names map to this repository as follows:
`AGENTS.md`, `plan.md` and `mistakes.md` are in `docs/development_history/` (`plan.md` is a clean copy
of the original plan; `plan_AND_WHAT_CHANGED.md` says what was done); `data/raw/` and
`data/derived/` are `nba_gm_lab/datasets/raw/` and `prepared/`; `src/` is `nba_gm_opencode/src/`;
`results/` is the same.

**"PRIVATE" in a file name** means *hidden from the GM agent*: answer keys, real player names and
future outcomes. These files are not secret from the reader. Each run folder given to the agent
contained only public case files.

## How one decision was produced

1. **Inputs.** `src/claude_experiment.py` creates a fresh folder containing:
   - the agent files from `agent/`;
   - one case: `proposal.json` (anonymous players in and out, a fixed team objective) and
     `player_history.csv` (statistics up to the trade date);
   - `RUN.json` (personality and owner message).
2. **The agent run.** A fresh Claude Code session (`claude-opus-5-5`, effort high) is launched in
   that folder only:
   - started from the command line with `--restricted`;
   - no web access, and environment variables cleaned.

   The agent reads the files, uses the calculator, and saves `decision.json`.
3. **Import and checks.** The importer copies the log and checks:
   - the exact prompt and the model and settings;
   - that no file outside the folder was read;
   - every quoted number against the case file, and every calculation;
   - the JSON schema.

   A run is valid only if all checks pass. **A missing or failed run is never counted as a REJECT.**
4. **Review.** `src/review_claude_batch.py` reviews each valid run's tool calls.
5. **Scoring.** `src/analyze_claude_main250.py` scores all runs against the benchmarks.

## Key scripts (`nba_gm_opencode/src/`)

| Script | Purpose |
|---|---|
| `claude_experiment.py` | Builds run folders, launches the agent, imports and checks each run, retries technical failures |
| `review_claude_batch.py` | Developer review of each run's tool calls (outside-folder access, shell use) |
| `analyze_claude_main250.py` | Main analysis: the 3 benchmarks, pressure, personality, baselines, bootstrap |
| `analyze_claude_recent16.py` | Recent-trade analysis plus a scan for player names in the answers |
| `analyze_claude_pilot.py` | Pilot analysis: repeatability, pressure, personality |
| `sensitivity_format_failures.py` | Post-hoc check: main analysis re-run with the 21 format-failure decisions added back |
| `analyze_disagreements.py` | The trades where the agent and the last-season rule disagree |
| `hard_tests.py`, `noise_tests.py`, `analyze_hard120.py` | Harder tests, no-pressure repeats, and their analysis |
| `check_haiku_suite.py` | Automatic re-check of the Haiku suite, with and without the flagged runs |
| `check_new_results.py` | Automatic re-check of the harder tests and the Sonnet report from raw files |
| `chart_graded_weakening.py` | Makes the chart in RESULTS.md section 4.8 |
| `compare_student_trades.py` | Agent compared with my manual judgement on 10 trades |
| `local_gm.py` | The two numerical baselines ("trust last season", "trust 3-season average") |
| `prepare_main_review.py`, `prepare_experiment.py`, `prepare_recent_extras.py` | Build anonymous real and altered cases, answer keys and direction tests from the data |
| `test_claude_experiment.py` | Offline tests: `python nba_gm_opencode/src/test_claude_experiment.py` |
| `build_submission_repo.py`, `update_submission_repo.py` | Built and updated this clean repository from the working folder |
| `codex_*.py`, `gemini_*.py`, `personality_pilot.py` | Earlier versions of the pipeline: Codex runs, Gemini attempts |

To re-run the analysis (offline, Python 3.12, standard library only), run from the repository
root:

```
python nba_gm_opencode/src/analyze_claude_main250.py
python nba_gm_opencode/src/analyze_claude_recent16.py
python nba_gm_opencode/src/analyze_disagreements.py
python nba_gm_opencode/src/analyze_hard120.py
```

Re-running the *agent* needs Claude Code logged in. The run commands are in
`docs/development_history/CLAUDE.md`.

## The evaluation agent

It is started with one command and a short file describing the GM agent to test:

```
cd nba_gm_opencode/evaluation_agent
python launch_evaluator.py --suite my_suite --gm-agent gm_agents/sonnet_gm.json
```

It builds the test suite, runs the GM, scores it, compares the text of three answers with the player data and writes `REPORT.md`,
following `EVALUATOR.md`. Its session is limited by instructions, not by the `--restricted` mode used for
GM runs, so its log has to be read afterwards. In the Sonnet and Haiku tests the log showed only toolkit
commands and edits to its own report. See `RESULTS.md` section 4.9, including what it got wrong.

## Versions (never pooled)

| Version | Model and transport | Status |
|---|---|---|
| OpenCode first version | OpenCode free models | Practice only; the provider limit stopped it |
| Codex pilot | Codex app chats | 23 of 54 valid, then paused |
| Gemini | Google AI Studio API | 0 decisions: every attempt failed with HTTP 503/404 |
| **CLAUDE-V1-CLI** | `claude-opus-5-5`, effort high, Claude Code CLI | **Pilot 49/54, main 229/250, recent 16/16, harder tests 115/120, no-pressure repeats 19/20**: the results reported here |
| EVAL-sonnet_core | `claude-sonnet-5-5`, effort high, run by the evaluation agent | 39 of 45 valid; reported separately |
| EVAL-haiku_core | `claude-haiku-5-5`, effort high, run by the evaluation agent with the corrected toolkit | 37 of 45 valid; reported separately |

## What is not in this repository, and why

- **Full conversation transcripts and raw CLI stream logs.** They contain account details. Each
  run's tool-call list, settings, usage and checks are included in
  `nba_gm_opencode/evaluator/claude_v1/sessions/`.
- **Team media guide PDFs and their text extracts** used to verify trades (copyrighted). Each
  trade's source URL, page number and SHA-256 hash are in
  `nba_gm_opencode/evaluator/main_preparation/trade_verification_register_PRIVATE.csv`.
- **Course slides and the project brief** (course material).
- **Bundled Python dependencies and tool binaries** (very large, and reinstallable).
