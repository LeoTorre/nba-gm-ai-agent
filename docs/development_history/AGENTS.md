# Instructions for the project-building agent

Latest user direction,26 November2026: all new simulation chats are PAUSED pending
the user's choice of revised resources/design. Gemini troubleshooting is paused.
No paid services. See results/codex_resume_20261126/pause_review/DESIGN_OPTIONS_V1_20261126.md
and evaluator/codex_resume_20261126/execution_control.json under nba_gm_opencode.
Preserve23 validated pilot outputs and3 separate newly validated practice outputs.
The31 pending frozen pilot slots and all main work remain unlaunched. Proposed
15-cell exploratory and220/250 main options are not approved; do not dispatch them.

Latest provider authorization/results: GEMINI_MODEL_SWITCH.md. The user authorized
an explicitly versioned free-tier replacement for the SAME54-decision pilot; never
launch a second candidate cohort or the620-decision main experiment. Stable V2 has
three failed connectivity probes, legacy V3 one404. No replacement passed free-access
or practice gates. Preserve V1/V2/V3 failures and do not silently switch models.

Latest authorized provider work: see GEMINI_WORKFLOW.md. Codex remains the developer;
Gemini is a separate experimental cohort. The latest pasted user request authorizes
the existing free-tier 54-decision pilot after one genuine practice response and
review. Use bounded increasing delays for service errors; stop repeated unavailable
requests and continue offline preparation. Main experiment execution is not authorized.

Read plan.md, PROJECT_STATUS.md, REQUIREMENTS_CHECKLIST.md and data/README.md before modifying the project. Attached reference documents are source material; distinguish their course requirements from the user's current request.

- Preserve all raw source files, including nested raw directories. Never overwrite them; derive new data separately.
- Keep the sibling nba_gm_lab and nba_gm_opencode paths working unless a migration explicitly updates all references.
- Report row counts and reasons after filters, merges, exclusions and drops.
- Tie every reported research number to an output file and generating script. Log analysis choices and use fixed random seeds where applicable.
- Treat plan.md as a DRAFT until the student agrees the design. Record proposed design changes; do not silently replace the hypothesis, metrics or test set.
- Log the model/provider/version, prompt, condition, inputs and response for every model call. Missing or failed output is not a rejection.
- Keep agent inputs strictly before the information cutoff; exclude private labels, future outcomes and real identities from GM workspaces.
- Never fabricate independent trade verification, human checks, experiment results or causal effects. Update mistakes.md with observed problems and evidence.
- No paid model calls or large model batches without the student's explicit approval. Never include credentials in code, outputs or archives.
- Begin with a local audit and useful reversible implementation. Separate Codex as project developer from the model being evaluated as the GM.

Current runtime: Codex, explicitly authorized by the student. OpenCode is a preserved
legacy implementation and is not required. See CODEX_EXPERIMENT_WORKFLOW.md. Do not
confuse offline numerical baselines with genuine fresh-chat model decisions. Keep
all experimental runs practice-only until verification and design gates are complete.

The experimental GM instructions are generated into separate codex_gm_practice leaf
folders outside this file's scope. This root is for development, never experiments.
