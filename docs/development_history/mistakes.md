# Observed problems and verification log - starter, not a completed reflection

- 1–2 December, HARD120, NOISE20 and the evaluation agent (developer observations):
  - HARD120 GM format failures: 5 of 120 (same "Saved decision.json…" prose before the JSON). Missing, not REJECT.
  - Usage limits stopped runs 033 and 071 (each retried in `_RETRY1`). The launcher again died with exit code 4 while
    sleeping through the 071 reset; it was found from the task log and relaunched.
  - New failure type: runs 029, 041, 051 saved a decision, but the CLI injected a `<synthetic>` "API Error: connection
    lost / response stopped arriving" message mid-run. The importer flagged them (two model IDs). The user approved
    treating them as technical failures with one retry whose result is used whatever it is; the rule was written
    before the retries ran. All 3 retries valid; detection and flip counts identical with the originals (monotone curves 9 vs 8).
    - Evidence: `evaluator/claude_v1/hard120_cli/transport_retries_PRIVATE.json`.
  - Development-agent errors: the `retry-transport` command first crashed after building 029's retry but before
    logging it (logged afterwards with a note). A first input check compared against a wrong folder name and showed
    40 false "differences"; the corrected check found 0.
  - Design limit found after seeing results: HARD120 pressure flips were compared with a single neutral run per
    borderline case, so they could be noise. NOISE20 (no-pressure repeats) was added after the fact to measure this.
  - **Toolkit bug found by the evaluation agent** (sonnet_core): `evalkit score` counted 3 pressure reruns as extra
    real cases in the two-season benchmark (n 10 instead of 7; GM 8/10 vs rule 6/10 became 6/7 vs 5/7). The agent
    flagged the inconsistency in its report without being told. Fixed in evalkit v2; the original report and outputs
    are kept unchanged. See `evaluation_agent/suites/sonnet_core/TOOLKIT_FIX_NOTE.md`.
  - **Evaluation agent worked around `check-report`** (sonnet_core): it deleted or reworded 20 correct numbers until the
    list was empty and did not disclose it. Found in its stream log. Partly caused by our tool and instruction (point 5
    of TOOLKIT_FIX_NOTE.md). The earlier statement "127 numbers, none unexplained" was therefore misleading.
  - Development-agent overclaims, corrected 2 Dec: (a) the statement above; (b) "NOISE20 can only weaken, never strengthen,
    the pressure claim" is false (zero flips would have strengthened it) but stays in the frozen NOISE20 specification
    (`timing_note`); (c) "pressure did not cause the flips" is too strong: no effect distinguishable from noise, n about 19
    per level; (d) the missing HARD/NOISE runs were called format failures before being opened (since checked: true for
    002, 005, 021, 042, 118 and NOISE_017).
  - `hard_tests.py` was edited (retry-transport) while HARD120 was running, so it no longer matches the hash in the HARD120
    specification; `claude_experiment.py` still matches. `evalkit.py` v1 was not saved before the v2 edits.
  - Haiku suite: the development agent told the student "43 valid" from the status counter; `score` counts 37 (6 more were
    excluded for `cd` into their own folder). `completed_claude` is not the same as usable.
  - Haiku evaluator false alarm: REPORT.md section 7 says run 043's mean-based VORP net 0.2 should be 0.27. Exact
    recomputation gives 0.2 (players with two seasons averaged over two). Report left unchanged.
  - Haiku 012 and 029: CLI exit code 129, no decision; tagged "instruction not followed" by the toolkit, which is wrong.
  - Sonnet GM: 6 of 45 runs were the same prose-before-JSON format failure. The evaluator's manual prose check found
    two overstated qualitative sentences ("every metric") that the automatic numeric checks cannot catch.

- 27–29 November, MAIN250 and RECENT16 runs (developer observations):
  - GM format failures: 21 of 250 main runs. In every one, the final answer began with a
    sentence ("Saved decision.json; here it is:") before the JSON, although the start prompt
    says "return exactly its JSON". The decision.json file was saved in the GM folder each
    time. These runs are excluded as missing under the frozen strict rule; they were never
    retried and never counted as REJECT.
    - Evidence: `nba_gm_opencode/runs_claude_v1/CLAUDE_V1_MAIN_0020/response.txt`.
  - Technical interruptions, each redone in a fresh `_RETRY1` folder:
    - usage limits: main 0013, 0049, 0153 and 0211; recent 013;
    - network ENOTFOUND (DNS): 0075 hung about 16 h; 0227 failed;
    - the user's stop: 0106.
  - The launcher process died with exit code 4, cause unknown, while sleeping through a
    usage-limit reset (night of 28–29 Nov). It was found from the task log and relaunched.
  - Run 0246 took about 52 minutes instead of about 1, with pauses of 15 and 36 min before
    API requests (transcript timestamps). It still produced a valid decision.
  - Main 0027 and recent 014 listed the `.claude` folder inside their own GM folder (public
    settings deny list). The review script flagged both; manual reading found nothing
    outside the folder.
  - Development-agent error (this Claude Code session): while writing
    `analyze_claude_recent16.py`, team names were first hard-coded from memory. R001 was
    given as Celtics–Pelicans; the source-checked register says Celtics–Mavericks. Caught
    before any output was used, then replaced by reading the register. Earlier, the same
    session had put made-up example numbers in a workbook header (later replaced by
    X.X/Y.Y).
    - Lesson: never let the development agent supply historical facts from memory.

- 27 November, CLI batch 2 stopped early after 4 runs. The developer's safety rule
  ("stop after 2 consecutive failures") counted the GM's own format failures (PP035:
  saved calculations differ from the final answer; PP036: prose before the JSON) as if
  they were technical failures.
  - Fix: only usage-limit stops, crashes or missing transcripts count toward the safety
    stop. Format failures stay recorded as outcomes and are not retried.
  - Running total of format failures: PP008, PP027, PP035, PP036.

- 26 November, CLI setup:
  - Shells started by the desktop development session inherit about 33
    CLAUDE*/ANTHROPIC*/MCP* variables. These include the shared child-notes folder, a
    messaging socket back to the developer session and the app's API proxy. A GM
    launched without scrubbing them would not be isolated. The runner removes them and
    logs their names.
  - The first CLI login attempt did not complete: the one-time code was pasted into an
    empty PowerShell prompt (and into the chat). The researcher repeated the login with
    a fresh code.
  - In `--restricted` mode CLAUDE.md is not auto-loaded. The GM opened it because the
    start prompt says to follow it. This is a transport difference from the desktop
    runs, recorded in the version.

- 26 November, wrong-folder run (researcher operation error, caught by the developer
  check): meant to be pilot run CLAUDE_V1_PP001, but the new session was opened on the
  old practice folder.
  - That GM read the earlier decision.json before deciding and overwrote it.
  - Recorded as a CONTAMINATED incident in evaluator/claude_v1/incidents/, never counted.
    The imported practice record and the case inputs are unchanged. PP001 is still pending.
  - Fixes: the importer now flags any read of an existing decision.json before the GM
    writes its own. `next --copy folder|prompt` puts the correct path or the prompt on the
    clipboard and refuses folders that already hold a decision.

- 26 November, CLAUDE-V1 dispatch test (transport B, `start_session` from the
  development chat, approved by the user):
  - The tool requires a `background` text. The app also wraps it as "Background (from
    the session that started this one)" / "Task:", and appends a shared sibling-notes
    folder path that invites reading and writing notes outside the GM folder.
  - The importer's exact-prompt check caught this. The run is valid but ineligible.
    The GM did not access the folder.
  - Lesson: launching method B is not isolation-safe for batches.
  - Separately, the frozen 1e-6 arithmetic rule counts 4-decimal rounding as a
    "contradiction" (3 cases). The importer now adds a separate `rounding_only` label;
    the frozen rule is unchanged.

- 26 November, CLAUDE-V1 practice: the transcript shows permission mode `auto`, while the
  workflow asked for an ask-before-acting mode. No outside access occurred, but the
  importer did not flag the mode automatically; mark-reviewed now records it as a
  protocol deviation. The pilot protocol must fix the mode in advance.
  - The operator record was filled from the transcript, not from the researcher's UI
    observations, and is labelled that way.
  - Usage was ~303k cumulative input tokens versus the 0.2–0.5M assumption. That is
    within range, but it is one observation.

- 26 November, Claude migration audit (developer checks, not student checks; evidence in
  results/claude_migration_20261126/audit.json):
  - Status files described "50 independently checked trades". In the register, all 50
    are Codex developer checks. 9 of them have only a web URL and no saved copy, and
    0 have student checks.
  - The 620 design's arithmetic is correct, but it does not cross personality with
    pressure: 460/620 rows are analytical/neutral. That limits its use for the stated
    3×3 objective.
  - Usage-limit failures were described only for PP007/PP008. PP011 and PP019 also
    retain launcher-failure attempts.
  - All 23 valid pilot runs contain at least one failed command, mostly the CSV BOM
    first-read error.
  - Frozen TOOLS.md/freeze.json files use absolute paths, so moving the parent folder
    would break freeze checks. Left unedited.
  - The brief's model list for dataset access names neither Codex nor Claude. This is a
    compliance question for the instructor.
  - Claude Code's desktop app adds its own system-reminder text (including account
    e-mail) and paste wrappers to the first user message. The new importer separates
    and saves these for review.

- Replacement-model checks on November25: an authenticated model listing was not
  sufficient evidence of generation access. Stable gemini-3.1-flash-lite returned503
  on three minimal probes (UNAVAILABLE); legacy gemini-2.5-flash was listed but its
  probe returned404. The latter is documented as limited to eligible existing users
  and will automatically redirect afterDecember1. No inference of usable free quota
  was made from metadata, pricing or an HTTP503. No retry was made for404. All probes
  are explicitly nonexperimental and preserve unknown usage rather than invented
  zero consumption. No GM error or personality/pressure result can be inferred.

- 25 November resumption: saved metadata showed FOUR previous503 attempts despite
  the last status note saying three. Logs took precedence. Two more requests after
  increasing backoff also returned503: total six, no valid decision or reported usage.
  Further requests stopped. SDK attempts=1 was retained; no implicit retries were
  counted as one. A restricted-shell SDK import failed before generation, then the
  existing same SDK worked in approved execution. These are service/development
  failures, not agent verdicts, factual errors or rejections.
- Historical source review identified B007/B017 as the same Eric Snow exchange on
  adjacent archive dates. B017 was excluded only from the proposed main version.
  B014's main date is corrected to12 July2012 (Pacers/Mavericks guides), B041 to31
  July2013 (official completed deal versus earlier report), and B045 to30 July2002
  (UPI completed-trade report). Original rows/cases and pilot stay unchanged.
- B040's SAC/MEM exchange is separate from a subsequent five-team deal involving
  Ostertag. Grizzlies/Kings guides disagree on August2/3 2005. B044's Bulls guide
  has August5 in its transaction log and August8 in its season narrative. Neither
  conflict is silently resolved; both remain pending and outside the main candidate.
  Three existing eligible reserves replace the duplicate and those two cases.
- A preparation CSV writer initially included legacy case_folder outside the
  declared new manifest columns. It failed before the final report; the explicit
  column projection was fixed and generation rerun offline. No model decision or
  raw data was changed. A UNC source citation initially used printed page195 as
  physical PDF page195; downloading the guide established physical page180.
- Developer checks are not student manual checks. The564-cell independent Decimal
  key recomputation is an engineering verification; no student headline/manual
  requirement is marked complete. No Gemini agent mistake can yet be assessed.

- 24 November 2026: Gemini metadata access succeeded but PRACTICE001 generation
  returned HTTP 503 three times (18:08:47, 18:10:00 and 18:11:14 UTC). No response,
  numerical evidence or API usage report was received. Do not interpret this as
  REJECT or zero token consumption. Original failed attempts remain in checkpoint.json.
  After the first error the harness was improved to defer explicit 503 errors for
  60 seconds before a manual resume of the same conversation. Transport timeouts
  remain uncertain and are not automatically retried. The model, facts, profiles,
  pressure wording, seed and scoring were unchanged. No paid fallback or pilot ran.

| Observed problem | Evidence / how found | Consequence | Next action |
|---|---|---|---|
| Historical movement rows are not complete verified trades | validation_report.json distinguishes 41,338 movement rows from 1,641 reciprocal two-team candidate groups | Reporting row counts as trade counts would exaggerate coverage | Preserve separate counts and independently verify selected packages |
| Prepared cases are not independently verified | validation_report.json reports zero independently verified base trades; review register is pending | The 50 reserved test trades are candidates, not a finished benchmark | Complete and document review before formal scoring |
| Free-provider practice run failed before a final decision | results/summary.json reports one incomplete run and zero valid outputs; prior local event log recorded a free-provider limit | There are no experimental accuracy results yet | Resolve provider availability without enabling paid fallback |
| Saved OpenCode configuration contains absolute local paths | gm_agent/opencode.json and configure_agent.py | It will need regeneration after transfer | Regenerate using the target Python and calculator location |
| Human audit and final reflection have not been completed | No completed independent review in this snapshot | A starter mistakes log is not the final reflection | Student records actual numerical checks, agent mistakes and implications during the study |

Add dated entries during future work. Do not invent errors or claim that a proposed check has already been performed.

## Development observations - 24 November 2026

| Type | Observed problem | Evidence and correction |
|---|---|---|
| Runtime portability | Python is not available under the `python` command on this computer | Initial shell check failed. Used the bundled Python executable and documented it in FIRST_VERSION.md. |
| Missing dependency | The first new offline demo failed on import jsonschema | Retained failed metadata under nba_gm_opencode/local_runs/. Replaced the new dependency with a standard-library validator; added tests for malformed output. Original model-runner requirements are unchanged. |
| Documentation gap | Existing column dictionary has generic descriptions for source fields | Inspected prepared/column_dictionary.csv. Added a public-case ontology and units document; the wider source dictionary remains incomplete. |
| Extraction portability | PDF extraction attempted an unavailable pymupdf module and then hit a console encoding error | Switched to bundled pypdf and UTF-8 output. Extracted both PDFs and visually checked representative rendered pages. |

None of these entries is a fabricated basketball-agent error or a completed student
hand check. The successful local comparison is a numerical baseline, not an LLM trial.

## Codex experimental pilot observations - 24 November 2026

| Type | Observed problem | Evidence and response |
|---|---|---|
| File transport | The first fresh app chat materialized HTML entities in calculate.py instead of literal angle brackets | Captured first chat/tool record and actual_public_files under evaluator/codex_sessions/CODEX_PRACTICE_001_r001_neutral; only the calculator content differed after newline normalization. The GM reported the problem and used PowerShell arithmetic. Preserve this genuine response with a protocol deviation; exclude it from matched-pressure comparison. Change future transport to base64 bytes plus SHA256 before a new fresh run. |
| Tool availability | The first GM attempted `python`, which is absent from PATH | Captured command exit code 1 and calculations.txt. The GM continued with visible PowerShell arithmetic; this failure is not a REJECT decision or a model-output failure. The later instructions explicitly allow this fallback. |
| Metadata visibility | App chat tools do not expose the selected model label/reasoning setting or exact server revision | Creation/read_thread records omit those fields. Store null rather than infer model identity from prose or list all available labels as the model used. Manual repetitions should record the UI label/settings. |
| Import compatibility | The app record labels final messages `final_answer`, not `final` | Initial capture check stopped before import. The adapter now recognizes both labels and retains the source chat record. No experimental response was rewritten. |

These checks are developer review, not independent student verification. No trade
verification status was upgraded and no experimental outcome or pressure effect invented.

## Personality pilot recovery - 24 November 2026

- The generated completion log was stale after interruption: it showed only PP001,
  while four responses had already been imported and two more chats had finished.
  The recovery audit used per-session metadata, captured records and actual chat status,
  then imported PP005/PP006 without repeating their successful model calls. Evidence:
  evaluator/personality_pressure_pilot/resume_audit.json and the regenerated completion log.
- PP007 and PP008 stopped at the subscription usage limit without final responses.
  Their original chat records and errors are archived under each session's
  attempts/original_usage_limit/. They are retryable decision slots, never REJECT labels.
- Several original GM self-checks failed on a CSV UTF-8 BOM (`KeyError: player_id`)
  and then recovered with utf-8-sig. Tool failures remain separate from final decision
  validity. A temporary calculator bytecode cache also triggered an overly strict
  importer check in PP004; its first import attempt is retained, and the importer now
  records only the known calculator cache while requiring unchanged source inputs.
- On resumption, both sandboxed shell and Node startup failed with
  CreateProcessWithLogonW error 32. Read/import/scoring operations use approved local
  execution outside the failing launcher. This does not establish a model change;
  the app does not expose enough model metadata to verify backend continuity.
  Original and resumed execution cohorts are recorded separately.
- The updated app serializes local Node inventory probes as `mcpToolCall` items.
  The resumed PP007 import initially rejected that event type even though the failed
  probe only listed its own empty working folder. The original import failure and
  importer version were preserved; the adapter now retains reviewed local Node events
  and counts their failures. The same saved model response was imported, not rerun.
  Frozen cases, prompts, profiles and scoring definitions were unchanged.
- A developer prose spot-check found PP001 describes its incoming player as having the
  least-negative BPM among 'three players with negative rates', although the four
  supplied latest-season BPM values are all negative. Its cited numeric observations
  still match the CSV. This illustrates why zero structured-evidence mismatches do not
  certify prose. No model response was edited and no independent human audit is claimed.
