# NBA GM - Codex development handoff

25 November current entry points: PROJECT_STATUS.md, results/gemini_experiment/
PILOT_REPORT_PRIVATE.md, results/main_preparation/PROPOSED_MAIN_DESIGN.md and
BRIEF_DELIVERABLE_CHECKLIST.md. Main inputs are proposed-only; never open this
development root as an experimental GM. Gemini pilot remains blocked at practice
after six saved HTTP503 failures. The user has authorized that frozen pilot, not main.

Latest provider extension: GEMINI_WORKFLOW.md documents the separate Gemini SDK
practice harness and proposed pilot. Historical zero-output statements below describe
the original transfer only; consult saved run metadata for actual current results.

**Current entry point:** read CODEX_EXPERIMENT_WORKFLOW.md. The student has explicitly
selected Codex as both developer and experimental harness, in separate fresh chats.
OpenCode setup and historical transfer notes below are archival, not requirements.
The existing directory names are preserved for compatibility. FIRST_VERSION.md describes
numerical baselines; genuine Codex outputs are imported separately into runs/codex_*.

Prepared 24 November 2026. This is an unfinished research project, not a completed submission.

1. Extract the ZIP into one folder and open that folder in Codex.
2. Paste the contents of CODEX_PROMPT.md into the new chat.
3. Ask Codex to read AGENTS.md, plan.md, PROJECT_STATUS.md and REQUIREMENTS_CHECKLIST.md first.

Keep nba_gm_lab and nba_gm_opencode beside each other: the existing preparation code relies on this relationship. The newest agent implementation is nba_gm_opencode. Older lab guides describe an earlier design; the root plan and status explain the current direction.

The brief's logical layout is documented in data/README.md. Existing canonical raw data, scripts and outputs retain their original subfolders to preserve relative paths. Do not assume this is already a single flattened my-analysis project.

The developer can inspect evaluator answer keys. The experimental GM must see only one isolated anonymous case, never the evaluator folder or future outcomes. Do not open the GM at this handoff root during an experiment.

Portable runtimes, dependency caches, login profiles, credentials, redundant ZIPs and full provider event logs are excluded. Reinstall the runtime if needed. Run configure_agent.py with the target machine's Python before using OpenCode: the saved configuration contains machine-specific paths. Do not execute old config unchanged on another computer.

No valid GM decision has been obtained yet. The free-provider smoke test hit a usage limit. No paid fallback was enabled. Historical candidate trades still need independent review.

Development update: FIRST_VERSION.md explains the working offline numerical baseline,
audit/tests, practice review page and prepared-only OpenCode workflow. This is separate
from experimental model results; no valid LLM GM decision has been obtained yet.

PACKAGE_MANIFEST.json records the included files and their SHA-256 hashes. PACKAGE_VERIFICATION.json records archive checks. Empty result tables are not successful experimental results.
