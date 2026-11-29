# CLAUDE-V1 practice case — how to run and import one genuine Claude GM decision

Status: **prepared, not run.** One practice decision only. This is not a pilot slot
and does not fill, replace or join the frozen Codex 54-decision pilot.

| Item | Value |
|---|---|
| Run ID | `CLAUDE_V1_PRACTICE_001` |
| GM folder (open exactly this) | `C:\Users\user\Documents\ChatGPT\BA INDIVIDUAL AI PROJECT\claude_gm_practice\CLAUDE_V1_PRACTICE_001` |
| Case / cell | `CC7FFDB9FD7`, analytical, neutral, repetition 1 (same public bytes as frozen pilot slot PP033, also used by Codex practice CP20261126_001) |
| Start prompt | `nba_gm_opencode/evaluator/claude_v1/sessions/CLAUDE_V1_PRACTICE_001/START_PROMPT.txt` |
| Operator record (you fill it) | `nba_gm_opencode/evaluator/claude_v1/sessions/CLAUDE_V1_PRACTICE_001/operator_record.json` |
| Imported output | `nba_gm_opencode/runs_claude_v1/CLAUDE_V1_PRACTICE_001/` (kept apart from the Codex `runs/`) |

The GM folder contains only: `CLAUDE.md` (byte-identical to the frozen pilot AGENTS.md),
`PROFILE.md`, `RUN.json`, `TOOLS.md` (only the Python path changed),
`calculate.py`, `output_schema.json`, `proposal.json`, `player_history.csv`, and
`.claude/settings.json`, which denies web, subagents, skills, browser, computer-use and connector tools.
It contains no answer key, outcome, real identity, variant label, baseline or other decision.

## Before you start (decide once, then keep it fixed)
1. Choose the **model** and **effort level** you would also use for any later Claude pilot.
   Write both into `operator_record.json` exactly as the app shows them.
2. Do **not** run this inside the development session (this chat or any chat that has
   opened the project). The decision must come from a brand-new session.

## Run (Claude desktop app → Code tab)
1. Start a **new session** and choose the folder above as its project folder. Choose
   exactly the `CLAUDE_V1_PRACTICE_001` leaf, not its parent, the project folder or "No folder".
2. Select the model and effort chosen above. Use the permission mode that **asks before
   actions**. Do not use auto or bypass modes.
3. Open `START_PROMPT.txt`, copy its full text, paste it as the only message and send it.
   Do not add words, attach files, @-mention anything or type follow-ups.
4. Approve only these permission requests:
   - reading files **inside the GM folder**;
   - running `C:\Users\user\AppData\Local\Programs\Python\Python312\python.exe calculate.py "<expression>"`
     (or simple case-local arithmetic) in that folder;
   - writing `decision.json` in that folder.
   Deny everything else: other folders, web, installs, new scripts, subagents.
   Note every denial in the operator record. A denied or failed tool call is part of the
   record, not a REJECT.
5. When it returns the final JSON, stop. Do not comment, ask questions or continue the
   session. If it fails (usage limit, error, no JSON), do not retry in the same session
   (see "If it fails").
6. Fill `operator_record.json`: model/effort labels shown, permission mode, start and end
   times, the permission prompts you saw and your answers, and whether you typed anything
   else. Do not copy the decision into it.

## Import (in a development session, or a PowerShell window in the project folder)
Import soon after the run: Claude Code deletes old local transcripts after a retention period.
```powershell
python nba_gm_opencode/src/claude_experiment.py find-transcript CLAUDE_V1_PRACTICE_001
```
```powershell
python nba_gm_opencode/src/claude_experiment.py import CLAUDE_V1_PRACTICE_001
```
The importer copies the transcript into the private session folder. From the transcript
it reads the model ID, Claude Code version, effort, permission mode, token usage, every
tool call and every tool error. It also saves the app's injected `<system-reminder>`
text for review. It then checks:
- the prompt was exactly START_PROMPT;
- there were no extra user messages and no subagent activity;
- every tool call stayed inside the folder;
- the input files are unchanged and no extra files were written;
- the decision matches `output_schema.json`, and the saved `decision.json` equals the final message;
- each evidence value matches the CSV and each calculation recomputes.

Read `.../import_*/tool_calls.json` and `harness_injected_reminders.json`, then record your review:
```powershell
python nba_gm_opencode/src/claude_experiment.py mark-reviewed CLAUDE_V1_PRACTICE_001 --reviewer "your name" --note "what you checked"
```
`protocol_eligible` becomes true only for a valid decision with zero isolation flags and
a recorded review. Flagged runs are kept, never deleted or recoded.

## If it fails
```powershell
python nba_gm_opencode/src/claude_experiment.py record-failure CLAUDE_V1_PRACTICE_001 --reason "what actually happened"
```
A retry needs a fresh folder and session:
`python nba_gm_opencode/src/claude_experiment.py prepare-practice --run-id CLAUDE_V1_PRACTICE_001_RETRY1`.
Failed attempts stay on record and never count as REJECT.

## Practice gate (before any Claude pilot is even proposed for approval)
To pass, the run needs: a valid decision, protocol eligibility, a recorded model ID and
usage, and a reviewed tool record. Report the measured tokens and wall-clock time; they
replace the current guesses in CLAUDE_MIGRATION_NOTES.md. Passing the gate authorizes
nothing further.

## What the development session must not do
It must not run this session, write or suggest a decision, show the GM any review, or
paste outcome information anywhere a GM can see it. Retrospective scoring of this
practice decision comes only after import, using evaluator material that never enters a GM folder.
