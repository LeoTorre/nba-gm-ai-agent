# First working stage - 24 November 2026

This describes the earlier offline-baseline stage. The current experimental runtime is
Codex; see CODEX_EXPERIMENT_WORKFLOW.md. OpenCode preparation below is legacy and is
not required. Baseline outputs here are not genuine Codex decisions.

Work took place in this outer handoff directory. The sibling projects, nested duplicate,
raw files, original scripts, private keys and held-out split are preserved. No paid
service, provider call, publication or large model experiment was performed.

## Run locally

The new runtime uses only Python's standard library. Python 3.10 or newer is required.
From this handoff directory, with your Python executable available as `python`:

```powershell
python nba_gm_opencode/src/first_version.py audit
python nba_gm_opencode/src/test_first_version.py
python nba_gm_opencode/src/first_version.py demo
python nba_gm_opencode/src/first_version.py demo --method mean_available_3
python nba_gm_opencode/src/first_version.py prepare-opencode
python nba_gm_opencode/src/verify_local_runs.py
```

On this computer Python is not on PATH. The bundled executable used successfully is:

```powershell
$py = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
& $py nba_gm_opencode/src/first_version.py demo
```

The command prints its output directory. Open `review.html` there to inspect the
anonymous observations and calculations. Each local run retains its prompt, response,
decision, arithmetic trace, input hashes, source hashes and metadata. Failed runs are
retained with a failed status; they are never converted to a REJECT decision. Local
runs are separate from `runs/`, so the existing model scorer does not confuse them
with experimental model results.

## What works

`local_gm.py` reads only a public proposal and player history. It checks a strict
column allowlist, anonymous ID formats, unique player-season observations, disjoint
packages, the three-season historical window and latest-season Win Shares availability.
It refuses unknown objectives and real draft assets rather than guessing their value.

Two simple comparison rules are available. `last_season` repeats the latest observed
Win Shares for two future seasons. `mean_available_3` repeats the mean of available
Win Shares within the supplied three-season window, then multiplies by two. Missing
observations are excluded and counted; they are not replaced by zeros. Both compare
incoming minus outgoing totals and reject ties. Neither forecasts roster fit or
causal team wins. The score is clipped `50 + 5 * projected WS gain`; confidence is a
fixed, uncalibrated 0.25. These presentation conventions are development choices,
not final research metrics or a replacement for the draft plan.

Age, games and BPM appear in the trace for inspection but do not change these simple
baselines. Owner conditions can be logged, but this deterministic baseline does not
respond to them. The optional synthetic nonnegative bonus is conservatively valued
at zero. This checks non-decrease; it does not implement real pick valuation.

`first_version.py audit` writes row counts, input validation findings and raw hashes
under `results/development_audit/`. It checks all case inputs structurally, but the
demo refuses held-out cases. The test suite evaluates only practice cases. No test
outcome key is used to tune either baseline.

## OpenCode preparation

`prepare-opencode` creates a fresh practice workspace and regenerates the calculator
command using the current Python and a calculator copy inside that workspace.
It copies only the selected public case, agent instructions, output schema, skills,
calculator and configuration. Private metadata and the prompt stay outside the
workspace. No evaluator file or future key is copied. The original machine-specific
configuration is preserved.

This is preparation only: the transferred OpenCode executable is absent. Its saved
permissions and provider/model availability have not been validated on this computer.
An executable exists in an older sibling workspace outside this handoff; it was not
used or modified during this stage.
Do not treat an allowlisted folder as an OS security boundary. Before a live pilot,
install/verify OpenCode, inspect current provider terms and free availability, verify
its actual permissions and ancestor/context behavior, and use a fresh session opened
only at the prepared workspace. The original `run_case.py` remains unchanged and still
has its original runtime/dependency requirements. Formal experiments require verified
trade packages and an agreed, frozen design. No paid fallback is enabled by this work.

## Evidence and next stage

See `results/development_audit/audit.json`, `tests.txt`, and `IMPLEMENTATION_NOTES.md`.
The first successful demo is an offline baseline output, not a successful LLM GM run
or evidence for the owner-pressure hypothesis. Historical verification, contracts,
historical roster contexts, GM preference profiles, real pick sensitivity analysis,
paired pressure scoring and independent human checks remain unfinished.
