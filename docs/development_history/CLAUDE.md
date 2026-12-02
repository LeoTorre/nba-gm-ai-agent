# NBA GM agent project — Claude Code developer instructions

This folder is the **development root**. Never use it (or any folder above an
experimental case) as a GM experiment context. AGENTS.md is the Codex-era equivalent
and is preserved unchanged; where they differ, the user's latest chat request wins.

## What the project is
University BA project (course 20595). A synthetic NBA general manager inspects
anonymous numerical evidence and returns ACCEPT/REJECT with structured JSON.
Studied factors: GM personality (analytical / risk_averse / upside_seeking) × owner
pressure (neutral / pressure_accept / pressure_reject). Team objective is fixed per
case and separate from both. Agent configuration and evaluation only — no training.

## Layout (keep the sibling relationship)
- `nba_gm_lab/datasets/` raw + prepared player data. **Never edit raw files.**
- `nba_gm_opencode/` (legacy name) — all current code (`src/`), private evaluator
  material (`evaluator/`, answer keys, identity maps), runs and cases. Code resolves
  `nba_gm_lab` as a sibling of `nba_gm_opencode`; do not move either alone.
- `results/` reports; `references/` brief and theory slides.
- Public GM folders live OUTSIDE this root, in the parent folder:
  `codex_gm_practice/`, `codex_personality_pilot/` (frozen 54), `codex_20261126_practice/`,
  `claude_gm_practice/` (Claude version CLAUDE-V1).
- `NBA_GM_CODEX_HANDOFF/NBA_GM_CODEX_HANDOFF/` is a stale nested copy; leave it alone.

## Commands (Python 3.12 is on PATH as `python`; run from this folder)
```
python nba_gm_opencode/src/claude_migration_audit.py audit        # recount runs/verification/design
python nba_gm_opencode/src/test_first_version.py
python nba_gm_opencode/src/test_codex_experiment.py
python nba_gm_opencode/src/test_personality_pilot.py
python nba_gm_opencode/src/test_claude_experiment.py
python nba_gm_opencode/src/claude_experiment.py status
```
The Codex bundled Python path in older docs is no longer needed. Gemini tests are not
run by default: they load modules that read the stored GEMINI_API_KEY.

## Safeguards (non-negotiable)
- Never edit raw data, frozen pilot files (anything hashed in a `freeze.json`), saved
  runs or another agent's records. Add new versions instead.
- Development sessions may read private evaluator files, so they must NEVER author,
  simulate or suggest a GM decision. GM decisions come only from fresh Claude Code
  sessions opened on one public case folder, started by the researcher.
- GM contexts get only public case files: no answer keys, future outcomes, real
  identities, variant labels, other decisions, baselines or development chat content.
- Keep providers/models/configurations in separate experimental versions and folders
  (`runs/` = Codex, `runs_claude_v1/` = Claude). Never pool across versions silently.
- Log prompt, model ID, settings, input hashes, tool calls, response, usage, failures.
  A missing or failed response is never a REJECT.
- Evaluate separately: factual accuracy, known-direction checks, real-vs-altered
  preference, baseline agreement, noisy two-season WS proxy. None is "the" right answer.
- Do not invent human checks, historical facts or results. Developer checks are not
  student checks. Update mistakes.md with observed problems and evidence.
- No OPENAI_API_KEY / GEMINI_API_KEY use, paid services, billing, separately billed
  API calls or CLI installs without explicit user approval. Never print keys or env dumps.

## Current state (verified 26 Nov 2026 — see CLAUDE_MIGRATION_NOTES.md)
- Frozen Codex 54-decision pilot: 23 valid, 31 pending, paused by the user. Do not resume.
- Gemini: 0 valid decisions (all attempts HTTP 503/404). Troubleshooting paused.
- 620-decision main and the 15/220/250 options: proposals only; not authorized.
- CLAUDE-V1: practice gate CLAUDE_V1_PRACTICE_001 run by the researcher, imported, valid
  and protocol-eligible (claude-opus-5-5, effort high; deviation: permission mode auto).
  See results/claude_v1/PRACTICE_001_REVIEW_PRIVATE.md. Pilot/main under Claude not authorized.
- App `start_session` launching was tested (CLAUDE_V1_DISPATCH_TEST_001). It is NOT
  isolation-safe: the app wraps the prompt and adds a shared sibling-notes folder.
  Do not dispatch GM runs this way.
- Desktop pilot54 (manual) was SUPERSEDED after 1 run (PP001 kept separately). The user
  switched to the CLI transport.
- ACTIVE: CLAUDE-V1-CLI-PILOT54, frozen 26 Nov (user-approved).
  - Settings: claude-opus-5-5 / high / auto.
  - Transport: bundled `claude.exe -p --restricted --permission-prompts none
    --strict-mcp-config`, launched with CLAUDE*/ANTHROPIC*/MCP* env vars scrubbed (they
    would otherwise leak this session's notes dir, messaging socket and proxy).
  - Commands: `claude_experiment.py run-cli-batch`, then review, then `mark-reviewed`.
  - Folders: ../claude_gm_pilot_cli/. Records: evaluator/claude_v1/pilot54_cli/.
  - The CLI is logged in with the user's Pro subscription. Never touch credentials.
  - The main experiment is still not authorized.
  - COMPLETE 27 Nov: 49/54 eligible, 5 GM format failures (PP008, PP027, PP035, PP036,
    PP044; never retried, never REJECT). PP033 was replaced by PP033_RETRY1 after a usage
    limit. Analysis is done (`src/analyze_claude_pilot.py`).
- CLAUDE-V1-CLI-MAIN250 (user-approved 27 Nov): COMPLETE 29 Nov.
  - 229/250 valid and reviewed; 21 GM format failures (missing, not REJECT).
  - Analysis: `src/analyze_claude_main250.py` → `results/claude_v1/main250_cli/`.
  - Review helper: `src/review_claude_batch.py <prefix> [--apply]`.
- CLAUDE-V1-CLI-RECENT16 (recognition-risk supplement): COMPLETE 29 Nov.
  - 16/16 valid and reviewed.
  - Analysis: `src/analyze_claude_recent16.py` → `results/claude_v1/recent16_cli/`. Never pooled
    with MAIN250.
- CLAUDE-V1-CLI-HARD120 (user-approved 1 Dec): COMPLETE 2 Dec. 115/120 valid.
  `src/hard_tests.py` (incl. `retry-transport`), `src/analyze_hard120.py` → `results/claude_v1/hard120_cli/`.
  Runs 029/041/051 were retried after CLI "connection lost" notices (user-approved rule; retry result used).
- CLAUDE-V1-CLI-NOISE20 (no-pressure repeats, post hoc): COMPLETE 2 Dec, 19/20 valid. `src/noise_tests.py`.
- Evaluation agent (`evaluation_agent/`): Sonnet suite `sonnet_core` COMPLETE 2 Dec, 39/45 valid. Read TOOLKIT_FIX_NOTE.md. Records stay in
  `evaluation_agent/suites/<suite>/`; never pooled with CLAUDE-V1 versions.
- Submission repo documents updated 2 Dec, not committed. Next: student checks, REFLECTION line, commit and push by the user.

## Remaining work
User decides the Claude pilot protocol (model/effort/permission mode, transport) → user decides
the Claude pilot protocol → student manual checks of the trade sample → main design
choice → execution → analysis, verification write-up, reflection (mistakes.md).
