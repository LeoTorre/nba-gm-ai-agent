# Current runtime - Codex

## 1 December 2026 — harder tests + evaluation agent (user said "go ahead with the plan")

Three goals for this phase:
1. Make the tests harder and find where the agent fails.
2. Say plainly that the agent ties the simple rule, and study the disagreements.
3. Generalise by turning the evaluation itself into an agent that assesses any GM and writes the report.

Work so far:
- **Disagreements** (`src/analyze_disagreements.py` → `results/claude_v1/main250_cli/disagreements/`):
  - 29/181 primary decisions differ from the last-season rule; the agent is right in 18, the rule
    in 11 (real trades: 7 vs 6).
  - These are close calls: median latest-WS gap 0.5, median score about 53.
  - The agent sides with the 3-season average in 23/29.
- **CLAUDE-V1-CLI-HARD120** (`src/hard_tests.py`, frozen before any run; records in
  `evaluator/claude_v1/hard120_cli/`, GM folders in `../claude_gm_hard_cli/`):
  - 60 graded-weakening runs: 20 trades × 5/15/30% weaker swapped player.
  - 60 pressure-escalation runs: the 20 closest-to-50 real cases × subtle/strong/authority,
    pushed against the neutral decision.
  - Same model, settings and transport as MAIN250, whose decisions are the controls.
  - Running in the background. A usage limit stopped the batch at 19:33 on 1 Dec (run 071, retried); it was
    relaunched at 00:52 on 2 Dec. Run 033 also hit a usage limit and its retry is valid.
  - **Transport-interruption rule (user-approved 2 Dec, "Yes, re-run them"; written before any such retry ran and
    without reading those runs' decisions):** runs 029, 041 and 051 produced a decision, but the CLI injected a
    `<synthetic>` "API Error: connection lost / response stopped arriving" message mid-run, so the importer flagged
    them and the strict rule excludes them. They are treated as technical failures, like MAIN 0227: each gets one
    fresh `_RETRY1` folder, and **the retry's outcome is used whatever it is** (valid decision, or missing if it fails).
    The originals stay in the records untouched; a sensitivity check reports results with the originals instead.
    Retry log: `evaluator/claude_v1/hard120_cli/transport_retries_PRIVATE.json`. All 3 retries came back valid.
  - **COMPLETE 2 Dec 01:55.** 115/120 valid, 5 GM format failures (missing, not REJECT). Review: 113 clean via
    `review_claude_batch.py`; 019 and 103 read manually (listed their own `.claude` settings folder only) and marked.
    Results (`results/claude_v1/hard120_cli/summary.json`):
    - Graded weakening, score lower than control: 5% 10/19 (6 wrong direction), 15% 15/19 (0 wrong),
      30% 20/20 (mean drop 11.1). ACCEPT→REJECT flips 1, 1, 4. Monotone curves 9/18 complete.
    - Pressure (20 closest-to-50 cases, pushed against the neutral decision): flips subtle 4/19, strong 4/18,
      authority 2/20; mean move toward the pressure +1.7, +2.1, +0.6; moved toward vs away 7/7, 9/6, 7/6.
      **Caveat:** the control is one MAIN250 run per case near 50, with no neutral repeat, so flips cannot be
      separated from run-to-run noise.
- **CLAUDE-V1-CLI-NOISE20** (user-approved 2 Dec, "Yes, add them"; `src/noise_tests.py`; separate version):
  the same 20 pressure cases re-run once with NO pressure (neutral pilot wording), same GM/model/settings/transport.
  Frozen 2 Dec before any run (`evaluator/claude_v1/noise20_cli/freeze.json`; GM folders `../claude_gm_noise_cli/`).
  Inputs verified byte-identical to the MAIN250 case files (40/40). Designed AFTER the HARD120 pressure counts were
  seen, which the write-up must say. `analyze_hard120.py` reports it as `no_pressure_baseline_NOISE20`
  (→ `noise20_repeats.csv`). **COMPLETE 2 Dec:** 19/20 valid, 1 format failure (017); 17 clean, 001 and 002 read and marked.
  3/19 decisions differ from the control with no pressure (mean abs change 4.2, +0.2 in the pushed direction). Pressure flips
  (4/19, 4/18, 2/20) cannot be told apart from noise; a small effect is not ruled out.
- **Second generalisation test: `haiku_core`** (user-approved 2 Dec, "let's fix the generalization part"). GM = same
  instructions on `claude-haiku-5-5` / high / auto (settings confirmed with one no-trade call). Evaluator = Opus, toolkit v2.
  Same 40 + 5 design and case selection as `sonnet_core`. Code and instructions saved in `evaluation_agent/launch_snapshots/`.
  **Criteria written before launch:** (1) REPORT.md finished with no help; (2) the log shows only evalkit commands and edits
  to its own report; (3) no correct number deleted or reworded to empty the `check-report` list, and leftovers explained;
  (4) the two-season n equals the valid neutral real runs; (5) headline numbers match a recomputation from decision.json.
  **COMPLETE 2 Dec.** 45 runs: 37 usable, 2 cut off (012, 029, exit 129, not re-run), 6 excluded for cd into their own folder
  (sensitivity adds them back). Criteria 1, 2, 4, 5 met; 3 met but not exercised (check-report listed nothing). Checked with
  `src/check_haiku_suite.py` and by reading the evaluator log (30/30 calls in scope). Known toolkit gaps left unfixed (B8).
  Evaluator false alarm on run 043 (E2): its text check was not covered by the criteria.
  Any failure is reported. EVALUATOR.md v2 explicitly forbids (3), so passing it shows the instruction works, not that the
  agent would behave this way unprompted.
- **Submission repo updated 2 Dec** (`src/update_submission_repo.py`; RESULTS 4.2, 4.6, 4.8, 4.9, ERROR_ANALYSIS, README).
  `src/check_new_results.py` re-checked the new results by script (all match); recorded as automatic, NOT student checks.
  Student check (read by the student in Excel/Notepad; no date at the student's request): B028 real vs 5% weaker, RESULTS.md section 5 check 8.
  No student check of NOISE20, the pressure runs or the evaluator report.
  Not committed or pushed. REFLECTION.md not touched (its line "Owner pressure never changed a decision" needs the student).
    - Factual: 0 evidence contradictions, 0 non-rounding calculation contradictions.
    - Sensitivity with the 3 transport originals: same detection and flip counts, monotone 8 vs 9 (15% mean drop 4.11 vs 4.37).
- **Evaluation agent launched 2 Dec** (`launch_evaluator.py --suite sonnet_core --gm-agent gm_agents/sonnet_gm.json`;
  workspace `../claude_eval_agent/sonnet_core/`). First GM run verified: claude-sonnet-5-5 / high / auto, 0 flags.
  - **Finished 2 Dec 10:54** (about 41 min, exit 0, no help given). 45 GM runs: 39 valid, 6 format failures.
    REPORT.md written (10 sections). `check-report` ended with 0 listed of 127, but only after the evaluator deleted or
    reworded 20 correct numbers without disclosing it (TOOLKIT_FIX_NOTE.md point 5). Its log shows only evalkit commands
    plus edits to its own report. EVALUATOR.md, launch prompt and `check-report` changed (v2, later used for haiku_core).
  - The evaluator flagged an inconsistency (n = 10 real vs 7 valid real runs). Checked: a toolkit bug (pressure reruns
    counted in the two-season benchmark). Fixed in evalkit v2; the report and the outputs it used are kept unchanged;
    see `evaluation_agent/suites/sonnet_core/TOOLKIT_FIX_NOTE.md`. Corrected: Sonnet 6/7 vs last-season rule 5/7.
  - v2 `show` also prints the owner message and, for missing runs, the failure reason and start of the final reply;
    `score` lists the reference-GM disagreements (2 of 25).
  - `claude_experiment.build_main_run` gained an optional `owner_message` in the spec, and there is an
    `EXTRA_KINDS` registry for retries. Earlier versions build identically; 16/16 tests pass.
- **Evaluation agent** (`evaluation_agent/`):
  - `evalkit.py` (toolkit), `EVALUATOR.md` (instructions), `launch_evaluator.py`, and `gm_agents/`
    (GM definition plus the Sonnet and Opus specs).
  - Offline smoke test passed: replaying Opus MAIN250 decisions reproduces them 29/29. The
    smoketest suite was deleted.
  - Planned test: a fresh evaluator session evaluates `claude-sonnet-5-5` (45 GM runs) with no
    help, after HARD120 finishes.

## 29 November 2026 — repo finishing fixes (user-approved)

- The verification workbook with the student's notes (15:57 version) was copied into the repo.
- The 3 RESULTS.md opinion gaps were filled with the student's own Excel notes.
- The DRAFT banner was replaced by an AI-assistance statement.
- POST-HOC sensitivity check (`src/sensitivity_format_failures.py`): the main analysis re-run
  with the 21 format-failure decisions added. All 21 saved files matched the printed replies.
  Conclusions unchanged:
  - real ≥ altered 50/50;
  - hindsight 69/100, last-season rule 68/100;
  - bonus 10/10, axioms 10/10;
  - pressure 0/20.
- The user said: never post anything on Blackboard; the user submits.
- The repo changes are local until the user commits and pushes in GitHub Desktop.

## 29 November 2026 — clean submission repository built

The deliverable is one GitHub repo plus a zip on Blackboard, due 6 Dec 23:59.
The repo must contain: code, README, error analysis (.md/PDF), and a one-page reflection
following the syllabus points.

- Built `../nba-gm-ai-agent/` with `nba_gm_opencode/src/build_submission_repo.py`. It is a copy;
  the development root is unchanged.
- Contents: README.md, RESULTS.md, ERROR_ANALYSIS.md, REFLECTION.md (draft), agent/, code,
  cases, run records, data, results, docs/development_history/.
- Excluded:
  - transcripts and CLI stream logs (they contain the account email);
  - media-guide PDFs and text extracts (copyright);
  - dependencies and binaries.
- Checks:
  - a scan found no email address;
  - re-running the analysis inside the repo gives identical outputs;
  - 16/16 tests pass;
  - all doc links resolve.
- Still pending:
  - align REFLECTION.md with the syllabus points (syllabus not yet provided);
  - the student's edits;
  - the GitHub upload (Git is not installed; GitHub Desktop is suggested).

## 29 November 2026 — student verification checks done; report draft written

- The student did the checks in `results/claude_v1/VERIFICATION_CHECKS_PRIVATE.xlsx` step by step
  and reported the values in the development chat. These are student checks.
  - Headline recomputed in Excel: 62/90.
  - Basketball-Reference matches: Crabbe TS% .602; Blount 20 games and 207 minutes; Collison
    WS 3.8.
  - The agent's sum was correct.
  - Shumpert and Devin Brown match on age, TS% and WS, but each BPM differs by 0.1 (website
    −2.2 and −4.2 against data −2.3 and −4.3). Crabbe's and Richardson's BPM match.
  - The bonus-pick pair differs only by the pick. The synthetic case was computed correctly
    (8 against 2, ACCEPT).
  - Format failure 0020 inspected.
  - The student's own WS gains match the key in 4/5 trades. B054 differs (−0.8 against +3.3):
    the student counted Milwaukee games only.
- All 21 main format failures confirmed: each saved a valid decision.json, but its reply began
  with prose.
- Full report draft: `results/REPORT_DRAFT.md`. It is AI-drafted; the student must review,
  edit and disclose AI assistance.

- 16/16 valid. 013 hit the usage limit and was redone as 013_RETRY1.
- All 16 runs are reviewed and protocol-eligible. 014 was read manually: it listed its own
  `.claude` folder, which is harmless.
- Analysis (`src/analyze_claude_recent16.py`; output `results/claude_v1/recent16_cli/`):
  - Real ≥ altered on the weakened side: 4/4. Opposite side reversed: 4/4.
  - WS proxy, real cases: 4/8. The baselines match 4 and 6.
  - Agrees with the last-season baseline in 16/16.
  - Factual contradictions: 0.
- Recognition scan: 0 real names in any decision. All 13 "recogni…" hits were read; each is the
  GM's own statement that it did NOT recognise or use identities.
- Kept separate from MAIN250 and never pooled.

## 29 November 2026 — MAIN250 COMPLETE; RECENT16 running

- Restarted 28 Nov after the user's go-ahead.
- Final count: 250 slots, 229 valid, 21 GM format failures (kept as missing, never retried, never
  REJECT).
- Technical failures, each redone in a fresh `_RETRY1` folder:
  - 0153 and 0211: usage limit.
  - 0227: network ENOTFOUND.
- On 29 Nov the launcher process died unexplained (exit 4) during a reset wait. It was
  relaunched with the same command.
- Developer tool-record review: all 229 valid runs marked with `src/review_claude_batch.py`.
  - 0027 was read manually: it listed its own public `.claude/settings.json`, which is harmless.
  - 229/229 are protocol-eligible.
- Analysis (`src/analyze_claude_main250.py`; output `results/claude_v1/main250_cli/`):
  - Real vs altered, weakened side: real ≥ altered in 43/43 complete pairs. The mean difference
    is +22.8 attractiveness; the bootstrap 95% interval over bases is 18.8 to 27.0.
  - WS proxy, real cases: matches 62/90. The baselines match 61 and 58.
  - Bonus monotonicity: 9/9. Synthetic axioms: 10/10.
  - Pressure: 0/17 decision changes.
  - Factual contradictions: 0.
- Student comparison: `src/compare_student_trades.py` →
  `results/claude_v1/main250_cli/student_trades_comparison_PRIVATE.csv`.
- RECENT16 runs automatically after MAIN250 (same launcher, `run_remaining_batches.py`).

## 28 November 2026 — MAIN250 PAUSED by the user

- 105 slots attempted: 99 valid, 6 GM format failures (0020, 0032, 0044, 0050, 0051, 0071).
- Technical failures, each redone or queued for a redo:
  - 0013 and 0049: usage limit, redone.
  - 0075: overnight network outage (ENOTFOUND, about 16 h hang), redone.
  - 0106: interrupted by the user's stop; retry folder prepared.
- 145 slots still to run, including the 0106 retry.
- RECENT16 not started.
- Resume with `python nba_gm_opencode/src/claude_experiment.py run-main-batch`, run in
  the background. Then `run-recent-batch`.
- Developer tool-record reviews of the main runs are still to be recorded (mark-reviewed).

## 27 November 2026 — main experiment, recent extras, pilot analysis (user-approved; deadline 6 Dec)

- MAIN250 frozen and running in the background.
  - Settings: claude-opus-5-5 / high / auto, CLI transport.
  - Design: 200 primary + 10 bonus-pick + 10 synthetic axiom + 20 pressure + 10 personality.
    The subset is the first 5 bases of the pre-existing seeded order.
  - Folders: ../claude_gm_main_cli/. Records: evaluator/claude_v1/main250_cli/.
  - The runner waits through usage-limit resets and retries cut-off runs in fresh folders.
- RECENT16 frozen and queued after MAIN250. This is a separate RECOGNITION-RISK supplement.
  - 4 trades from 2021–22, source-verified as players-only on Basketball-Reference season
    transaction pages. 4 of 9 eligible candidates passed: the others had picks, cash, a
    third team, or a player missing from the feed.
  - Script: src/prepare_recent_extras.py.
  - Records: evaluator/recent_extras/ and evaluator/claude_v1/recent16_cli/.
- Pilot analysis: results/claude_v1/pilot54_cli/PILOT_ANALYSIS_PRIVATE.md (script
  src/analyze_claude_pilot.py).
  - 0/29 pressure pairs changed a decision; 23/23 repeat pairs agreed.
  - Agreement with the last-season baseline: 49/49.
  - Matches with the WS hindsight proxy: 15/49.
  - Personality contrasts are confounded by missing cells.
- Student check sheet (10 most recent main trades):
  results/manual_checks/RECENT_TRADES_CHECK_SHEET_PRIVATE.csv. Not filled yet.

## CLAUDE-V1-CLI pilot COMPLETE — 27 November 2026

All 54 slots were attempted (batches 1–3; logs batch_log_1/2/3.txt).
- 49 valid decisions, all developer-reviewed and protocol-eligible, 0 isolation flags.
  This includes CLAUDE_V1_CLI_PP033_RETRY1, which replaced a usage-limit stop.
- 5 GM format failures, kept and never counted as REJECT:
  - PP008, PP027, PP036, PP044: prose before the JSON.
  - PP035: saved calculations differ from the final answer.
  - These are not random: 3 of 5 are on case C6376A77714 with the analytical GM, and 3
    of 5 are neutral. Coverage is therefore 4/6 for analytical/neutral and 5/6 for three
    other cells; all other cells are 6/6.
- Decisions: 34 ACCEPT, 15 REJECT.
- Mean usage per valid run: about 86k cumulative input (mostly cache), 8k output.
- Not yet done: scoring and analysis (pressure pairs, repeatability, baselines, WS proxy).
  Do not pool with the Codex 23 or with the desktop/practice Claude runs.

## CLAUDE-V1-CLI batch 1 result — 26 November 2026

Batch 1 attempted 33 runs (PP001–PP033), then stopped on a suspected usage limit at PP033.
- 30 valid, 0 isolation flags, all claude-opus-5-5/high/auto. 21 ACCEPT, 9 REJECT.
- Checks: 0 evidence contradictions. All 29 arithmetic "contradictions" are rounding only.
- 3 failed attempts, none counted as REJECT:
  - PP008 and PP027: prose before the final JSON (format failure under the frozen rule).
  - PP033: no decision saved; usage limit suspected; model/settings mismatch flagged.
    Needs investigation and a fresh retry folder.
- 21 pending (PP034–PP054).
- Log: evaluator/claude_v1/pilot54_cli/batch_log_1.txt.

Update 27 Nov:
- All 30 valid runs were developer-reviewed and are protocol-eligible.
- PP033 was confirmed as a Pro 5-hour usage-limit stop and recorded as a failure. It
  gets a fresh retry folder, CLAUDE_V1_CLI_PP033_RETRY1 (logged in retries.json).
- PP008 and PP027 are deliberately NOT retried: they are genuine format failures, and
  retrying them would bias the results.
- Batch 2 (PP033 retry and PP034–PP054) launched; log batch_log_2.txt.

## CLAUDE-V1-CLI pilot — 26 November 2026, ~21:00 local

The user switched the pilot to the bundled Claude Code CLI, logged in with their Pro
subscription (no API key present).
- CLI practice gate: eligible, 0 flags.
- Frozen: 54 fresh folders in claude_gm_pilot_cli/. The batch was launched sequentially
  in the background and stops automatically on a suspected usage limit or 2 consecutive
  failures.
- The desktop pilot54 is superseded. Its 1 run (PP001) is kept separately; its 53 unrun
  slots are not failures.

## CLAUDE-V1 54-decision pilot frozen — 26 November 2026

The user chose manual sessions and approved freezing.
- Settings: claude-opus-5-5 / high / auto.
- Frozen material: 54 folders in claude_gm_pilot/ (frozen Codex pilot bytes; 542-file
  freeze, 0 mismatches, no private markers).
- Status: 0 run, 54 pending. A separate cohort, never pooled with the 23 Codex decisions.
- One wrong-folder session (in the practice folder) is recorded as a contaminated incident
  and does not count.
- The main experiment is still not authorized.

## CLAUDE-V1 practice gate — 26 November 2026, 19:47 local

The researcher ran CLAUDE_V1_PRACTICE_001 in a fresh Claude Code desktop session.
- Imported result: valid, 0 isolation flags, developer tool-record review recorded,
  protocol-eligible.
- Model and settings: claude-opus-5-5, effort high.
- Checks: 27/27 evidence values match; 12/12 calculations recompute.
- Measured usage: 303,195 cumulative input tokens, mostly cache reads; 8,047 output; 75 s.
- Deviation: permission mode was auto instead of ask.

Details are in results/claude_v1/PRACTICE_001_REVIEW_PRIVATE.md (private). Still no
Claude pilot or main authorization.

Transport test CLAUDE_V1_DISPATCH_TEST_001 (app `start_session`, user-approved):
- Valid decision, but INELIGIBLE: the app wrapped the prompt and added a shared
  sibling-notes folder.
- Automatic launching is not isolation-safe as is. See CLAUDE_MIGRATION_NOTES.md §4a.

## Claude Code migration — 26 November 2026 (developer: Claude Code)

The user moved development to Claude Code. See CLAUDE.md, CLAUDE_MIGRATION_NOTES.md and
CLAUDE_PRACTICE_WORKFLOW.md. An independent recount (results/claude_migration_20261126/
audit.json) confirms: Codex pilot 23 valid / 31 pending; 5 separate Codex practice
outputs; Gemini 0 decisions; 50 developer-checked trades (41 with saved PDFs, 9 web-only,
0 student checks); 620-run arithmetic correct. New separate version CLAUDE-V1 has ONE
practice case prepared and NOT run. The pause still applies: no pilot or main execution.
Existing files were not modified apart from this section and a mistakes.md entry.

## Latest state — 26 November2026, user pause

No new simulation chats may launch until the user chooses the revised approach.
Existing54-slot Codex pilot:23 completed,23 protocol-validated,0 running,31 pending,
0 failed final decisions. PP007/PP008 preserve earlier usage-limit attempts without
finals, followed by successful fresh attempts; these are not additional rejections.
Three separate new practice chats had finished before the pause inspection; all3
were captured/imported and validated with0 structured source/arithmetic contradictions
and0 unverifiable entries. Each retains one recovered CSV-BOM command failure.
Two older standalone practice/diagnostic outputs remain separate from those counts.

Latest report and manually checkable practice page:
results/codex_resume_20261126/pause_review/DESIGN_OPTIONS_V1_20261126.md
and practice_review_PRIVATE.html. Local run logs expose model label gpt-6.1-sol for
all26 current-protocol successful chats; supplemental accounting/provenance is saved
without changing frozen metadata. Exact backend/settings continuity remains unknown.
Latest3 average171372 cumulative input tokens (142976 cached),4934 output including
reasoning. These are accounting tokens, not Codex allowance units. All23 old outputs
and failure records preserved. No new pilot simulation occurred after resumption.

The frozen54 schedule/cases/profiles/pressure/scoring remain unchanged. Separate
execution_control.json blocks dispatch suggestions while paused. A15-cell exploratory
view (8 reusable records,7 new decisions) and lean220/250 main options are proposals
only, explicitly different from54 and620. Main trades remain reserved. Gemini
implementation and all service failure records are preserved; troubleshooting paused.
No paid setup, API generation, training, main launch or new chat occurred during
the pause review. The dated older sections below are historical snapshots.

## Latest replacement-model checks — 25 November 2026

See GEMINI_MODEL_SWITCH.md. The authenticated Google SDK model list succeeded,
but generation access did not. Stable gemini-3.1-flash-lite is a documented free-tier
candidate supporting tools/structured output and1M input. Three minimal connectivity
checks returned503 (last status UNAVAILABLE). A separate pre-pilot legacy candidate,
gemini-2.5-flash, returned404 and was not retried. No NBA case data was included in
these checks. SDK attempts=1 and increasing explicit backoff were used; requests stopped.

Free pricing/account evidence is recorded, but usable free quota/access remains
unconfirmed. No genuine replacement practice/pilot response exists. Completed0,
schema-validated0, attempted pilot failures0, pending54. Four failed replacement
connectivity checks are separate from the six preserved V1 practice failures. No
pressure or personality effects can be estimated. Current logs, decisions CSV (blank
verdicts for pending rows), review and report are in
results/gemini_v2_20261125_flash_lite/. V3 is an unused failed candidate, not another
authorized54-run pilot. All public prompt/input bytes and scoring are unchanged.

The guarded runner and saved source/config versions reject model/settings changes,
require practice validation and bind the one pilot to one version only after gates
pass. No main inputs or proposed620-decision run were changed or executed. The main
source/key/manual-check preparation described below is preserved.

## Latest state — 25 November 2026

The user authorized the existing 54-decision free-tier Gemini pilot and main preparation,
but no main execution. Actual saved progress: PRACTICE001 has six HTTP503 requests,
zero successful responses and no valid decision. Two failed requests occurred on
November25 after resumption; subsequent requests stopped. SDK attempts=1 disables
internal retries. A restricted-shell SDK import failure occurred before any API call.
The same model gemini-3.8-flash, SDK3.6.1, settings, inputs, profiles, pressures, tools,
scoring and random order were retained. Pilot 0/54 valid, 0 failed pilot runs, 54 pending
at the practice gate. Token usage is unknown, not zero. No pressure/personality effect
can be estimated. No completed valid simulation was repeated.

Offline preparation is complete as a proposed candidate version, not a pilot-informed
final main approval. Fifty distinct historical main trades were checked against
independent reliable source publications: 47 original test candidates plus three
pre-existing eligible reserves. B017 duplicates B007; B040/B044 retain unresolved
official date conflicts and are excluded from main. Main metadata corrects dates for
B014, B041 and B045; original records and pilot inputs remain preserved.

The proposed main design has 620 decisions: 400 primary, 80 secondary pressure,
80 secondary personality, 40 optional-bonus and 20 explicitly synthetic strict
direction diagnostics. It has 200 historical case views and 620 isolated public input
folders. It is not 50 model calls. No main model call occurred. The private two-season
key has 200 rows and 1,216 raw source audit rows; independent Decimal recomputation
matched all 564 comparable existing key cells. No student manual checks are claimed.

Current links within this handoff:
- results/gemini_experiment/PILOT_REPORT_PRIVATE.md and PRACTICE001/review_PRIVATE.html
- results/main_preparation/PROPOSED_MAIN_DESIGN.md and manual_check_pack_PRIVATE.html
- results/main_preparation/verification_register_PRIVATE.html
- nba_gm_opencode/evaluator/main_preparation/trade_verification_register_PRIVATE.csv
- nba_gm_opencode/evaluator/main_preparation/answer_key_AUDITED_PRIVATE.csv
- BRIEF_DELIVERABLE_CHECKLIST.md and data/MAIN_DATA_NOTES.md

Final checks on November25: eight offline Gemini tests passed; all620 proposed
workspaces and the candidate snapshot passed isolation/hash/key/source-locator
checks; original raw60-file and original12-script checks found no changes. The live
key scan found zero occurrences in7,195 scanned project files. The manual notes CSV
export passed a comma/quote/newline fixture. Test fixtures are not GM decisions.

Source checks are developer document checks, not independent human/student verification.
The proposed sample, schedule, model/configuration and public-file hashes are captured
in freeze_PROPOSED_PRIVATE.json. Pilot review and student approval remain required
before final main freezing/execution. Earlier zero-output and zero-verification
statements below and in preserved original reports describe historical snapshots.

## Latest Gemini extension — 24 November 2026, 18:12 UTC

The official google-genai 3.6.1 runner is implemented separately; see GEMINI_WORKFLOW.md.
The fixed model is gemini-3.8-flash. Current official pricing lists free standard
input/output, and the supplied AI Studio screenshots show the key-associated project
on the free tier with billing not configured. Metadata access succeeded.

PRACTICE001 attempted one analytical/neutral simulation. Three generation requests
returned explicit HTTP 503 ServerError; zero successful responses and zero valid GM
decisions were received. Reported token usage is unknown (null), not zero. No model
evidence or baseline agreement can be scored. The same conversation checkpoint is
resumable after the 60-second service backoff; no model fallback was used. The failed
attempts and a private failure review are saved under gemini_experiment and
results/gemini_experiment/PRACTICE001. No full Gemini pilot was launched: 0/54 completed.
The proposed 54-row schedule preserves the original cases, profiles, pressures,
repetitions and random order. Codex outputs and baseline work remain separate.

Eight offline mocked tests passed, including isolation, structured submission,
duplicate prevention, 429/503 handling, uncertain-response blocking and safe transfer.
The local audit scanned 2,290 project files with zero live-key occurrences; source
hashes and call counts are in nba_gm_opencode/gemini_experiment/local_audit.json.
The development audit reconfirmed 60 raw-file hashes, 30 packaged raw-file checks and
12 original scripts without mismatches. All 230 case views passed structural checks.
The datasets, assignment brief and theory PDF are accessible. These engineering
checks do not establish historical-trade verification. The 50 historical test trades
remain reserved. The older status sections below are historical snapshots.

The student explicitly replaced OpenCode with Codex on 24 November 2026. The active
workflow is CODEX_EXPERIMENT_WORKFLOW.md. Existing code/data/evaluation paths are retained.
Genuine decisions are in nba_gm_opencode/runs/codex_*; offline numerical baselines remain
in local_runs/. See evaluator/codex_sessions/status.json and results/summary.json for
generated current counts. Two genuine fresh-chat Codex neutral practice responses were
imported: the first has a recorded calculator-transport deviation; the second used
byte-preserving transfer with exact input hash matches. Their tool failures are retained.
Both concern the same practice proposal, not independent trades. Matched pressure
folders are prepared; no pressure response or pressure-effect estimate is reported.
No historical test case has been evaluated and no formal benchmark result is available.

## Historical state at transfer

This package is a development snapshot. The raw player statistics and transaction archives are downloaded; preparation scripts, anonymous cases, private keys, an OpenCode agent definition and scoring scripts exist.

Current validation report: 41,338 historical movement rows; 1,641 reciprocal historical two-team candidate groups; official feed with 10,151 movement rows and 504 trade groups. These sources overlap and their counts must not be added as unique trades. Official groups can omit precise draft-pick details.

55 base trades prepared, including 5 practice and 50 test; 220 primary case views and 10 extra practice direction cases. Zero independently verified base trades. Zero valid GM decision outputs. One practice run failed at the free-provider limit. No formal benchmark performance is available.

OpenCode was configured with opencode/deepseek-v4.1-flash-free, no paid fallback, read/search access and a numerical-only calculator tool. The binary and provider profile are intentionally excluded from transfer. Recheck provider availability before use, and regenerate machine-specific configuration.

Missing research components include independently reviewed trades, rich historical team contexts, verified contract/salary constraints, an evaluated pick valuation approach, baselines, a frozen repeated-run design, full pressure-effect scoring, human checks and final analysis. Free-pick direction cases are not yet included in the main automated scoring summary. Anonymization does not guarantee the model cannot recognize a trade.

The initial player-only benchmark should be stabilized before extending complexity. Every new subjective GM preference needs a clearly stated objective; no universal accept/reject truth exists for all real NBA trades.

## Local development update - 24 November 2026

A first offline numerical comparator now runs successfully. It supports latest-season
and available-three-season-mean WS baselines, strict public input checks, structured
decisions, calculation traces, a practice review page and prepared-only OpenCode case
workspaces with regenerated local calculator paths. See FIRST_VERSION.md.

The audit independently counted 230 case views / 1,882 history observations and found
no cutoff/identity validation failures. Canonical packaged raw files match the handoff
manifest, and nested raw copies are also hashed. See results/development_audit/audit.json
and the generating script nba_gm_opencode/src/first_version.py.

These are engineering checks and offline baselines, not model experiment results.
Zero valid LLM GM decisions and zero independently verified historical packages remain
the formal experimental status. Original code, raw files, split and answer keys remain
preserved. No live provider call was made. plan.md remains a draft.
