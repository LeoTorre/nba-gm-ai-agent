# Gemini practice workflow — 24 November 2026

Latest model-selection attempt: GEMINI_MODEL_SWITCH.md. The user authorized a
separate replacement-model version of the same54 pilot, after genuine free-access
and practice validation. V2 stable3.1Flash-Lite connectivity failed503 three times;
V3 legacy2.5Flash failed404. No replacement practice or pilot decision exists.
Use results/gemini_v2_20261125_flash_lite/ for current pending/error reports; preserve
old results separately. Main remains unlaunched. Do not bypass exhausted retry gates.

## Current resumption update — 25 November 2026

The user now authorizes the frozen free-tier 54-decision pilot after the practice
gate, plus offline main preparation. Main execution remains unauthorized. Six
requests are saved for the same PRACTICE001 case, all explicit HTTP503 failures;
two occurred on November25. Zero successful responses, no decision and unknown
token usage. Further requests stopped after bounded increasing delays. The CLI now
enforces a valid practice response plus saved numerical review before pilot dispatch.
No case/profile/objective/model/scoring setting changed; SDK remains google-genai3.6.1.
Restricted-shell SDK import failed before a request; approved execution used the
same existing installation. This is a local development failure, not a GM decision.

Use results/gemini_experiment/PILOT_REPORT_PRIVATE.md and completion_log.csv for current
counts. The 54 planned decisions remain pending, not failed rejections. The practice
failure review and checkpoint retain every earlier attempt. The main candidate is
documented in results/main_preparation/PROPOSED_MAIN_DESIGN.md (50 historical trades,
620 proposed decisions); it has not been launched and is separate from the pilot.

Explicit503 backoff now increases 60/120/240/480/600 seconds (capped); SDK attempts=1
means no hidden SDK retry. Resume only after the saved retry_not_before time, with
bounded further attempts; stop repeated service failures and continue offline work.
Timeouts/lost responses are uncertain and never automatically repeated. If a later
resume is beyond the 24-hour free-evidence/preflight window, re-establish current
free access from actual account evidence before generation. Never manufacture a
new verification timestamp. Pricing was checked again against Google on November25.

The following November24 notes are historical; the authorization/count update above
takes precedence. Detailed input/tool isolation and secret handling still apply.

Observed outcome at 18:12 UTC: PRACTICE001 received three HTTP 503 service-unavailable
errors and no model decision. Zero responses were successful; usage is unknown.
The saved failure review is `results/gemini_experiment/PRACTICE001/review_PRIVATE.html`.
No evidence validation or baseline comparison is claimed. The checkpoint preserves
all attempts for a later same-case resume. The proposed Gemini pilot remains 0/54.

Codex develops the project. Google Gemini is a separate experimental GM accessed
through the official `google-genai==3.6.1` SDK. OpenCode is optional legacy code.
This is configuration and evaluation of an existing model, not training.

The exact fixed model is `gemini-3.8-flash`, with LOW thinking, thoughts excluded,
8,192 maximum output tokens, one candidate, provider-default temperature and no seed.
No model fallback is configured. Preserve Gemini and Codex as separate cohorts.
Metadata returned an opaque version `3.0`; retain actual response versions without
interpreting that value as proof of a different named model.

Google's official pricing page was checked before generation:
https://aistudio.google.com/docs/pricing#gemini-3.8-flash
Standard free-tier input/output tokens are free. Published paid-tier rates through
31 December 2026 are $0.75 input and $3.75 output including thinking per million
tokens. Paid access is not authorized. The user's two dated AI Studio screenshots
identify Default Gemini Project, `gen-lang-client-0321510118`, as free with billing
not configured. Evidence hashes are in `gemini_experiment/billing_evidence.json`.
These screenshots do not establish the selected model's numerical quota; the older
quota screenshot cropped the model name. Metadata access succeeded without generation.

The runner requires recent billing evidence and metadata preflight (24 hours).
Before a later pilot, recheck the key-associated project's tier and current model
pricing, refresh the evidence only from actual verification, and run `preflight`.
The local evidence guard cannot detect subsequent remote billing changes. Never
enable billing or select a paid model to work around a quota or availability error.

## Inputs, tools and outputs

`nba_gm_opencode/gemini_experiment/inputs/PRACTICE001` contains seven public files.
Each run starts a new stateless conversation containing its own prompt and profile;
only the proposal and its pre-cutoff CSV rows can be retrieved. The model has four
manual function tools: read_case, get_player_history, calculate and submit_decision.
No shell, general file reader, search, hosted code execution or other case is exposed.
The existing numeric AST calculator is used. Private identities, alterations, future
outcomes, answer keys and numerical baseline decisions are withheld. Evaluation is
run locally only after the final decision has been committed and the client closed.

The submission schema requires ACCEPT/REJECT, attractiveness 0–100, confidence,
observed evidence, calculations, uncertainty and the original run identifiers.
Automated checking compares structured observations to the exact public CSV and
recomputes arithmetic. It cannot certify prose, forecasting assumptions, a historical
package or causal team benefit. No human verification is claimed.

Sessions retain prompts/manifests; runs retain request/response JSON, tool audit,
checkpoint, decision.json, response.txt, run_metadata.json and token_usage.json.
Private reviews go to `results/gemini_experiment/`. A failed run has a failure review,
no fabricated decision and no scored rejection. Unknown token usage remains null.

`PRACTICE001` is a separate analytical/neutral smoke case and is excluded from the
54 proposed pilot decisions. The pilot uses the original frozen seed 2026112401 and
exact existing execution order: 3 practice cases × 3 personalities (analytical,
risk_averse, upside_seeking) × 3 owner conditions (neutral, pressure_accept,
pressure_reject) × 2 repetitions = 54. Each personality/pressure cell has 6 decisions.
See `gemini_experiment/proposed_schedule.csv`; original profiles, owner wording,
proposals and CSVs were copied unchanged. Gemini-specific harness instructions and
schema transport are recorded as a protocol change, not pooled with Codex results.
The historical test set remains reserved. The full Gemini pilot has not been launched.

## Exact Windows PowerShell commands

Run from `C:\Users\user\Documents\ChatGPT\BA INDIVIDUAL AI PROJECT`:

```powershell
$py = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
$runner = 'NBA_GM_CODEX_HANDOFF/nba_gm_opencode/src/gemini_runner.py'
& $py $runner preflight
& $py $runner practice --resume
```

The practice already has a checkpoint: use `--resume`, not a fresh start. A completed
valid run is skipped without a model call. One simulation can involve multiple
function-calling requests, each with its own usage record. API usage is not obtained
through the Codex subscription.

These are proposed future commands only. Do not execute until the user authorizes
the Gemini pilot and the free-tier checks are current:

```powershell
# Start the proposed pilot, once authorized:
& $py $runner pilot --authorize-pilot --limit 54
# Resume: completed decisions are skipped; each unfinished run retains its context:
& $py $runner pilot --authorize-pilot --limit 54 --resume
```

The runner stops on the first noncompleted case. Explicit HTTP 429 waits 60–240
seconds; explicit HTTP 503 waits 60 seconds before a subsequent resume. No implicit
SDK retries are enabled. Timeouts/lost responses and interrupted in-flight requests
remain uncertain and require review before any resubmission. Invalid outputs and
other failures are retained rather than silently restarted. A run lock prevents two
concurrent processes from submitting the same run. Twelve attempted requests is the
maximum per conversation, including failed attempts.

The SDK is installed in ignored `.gemini_deps`. If moving machines, install from
`requirements-gemini.txt` into that directory using the chosen Python interpreter.
The Windows user environment variable `GEMINI_API_KEY` is read in memory; never put
it in commands, prompts, files or screenshots. `.gitignore` excludes environment,
credential and dependency files. `src/gemini_safe_archive.py` optionally creates a
new transfer ZIP, filters credential files and refuses any candidate containing the
live key. No new transfer archive has been created. Do not use the old package writer,
which can rewrite current documentation with historical snapshot text.

Run `src/test_gemini_runner.py` for offline mocked engineering checks. Their temporary
baseline-derived fixture is not a genuine GM response or an experimental observation.
