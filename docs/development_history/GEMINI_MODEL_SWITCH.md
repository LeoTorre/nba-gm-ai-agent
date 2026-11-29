# Free-tier replacement checks — 25 November 2026

The user authorized choosing a suitable free-tier Gemini replacement and completing
the existing54-decision pilot after connectivity and genuine-practice validation.
No main experiment, paid fallback, billing change, training or fine-tuning is authorized.

## Actual result

The authenticated Google SDK model list succeeded. Both replacement candidates were
listed with generateContent and countTokens, 1,048,576 input and65,536 output limits.
This did NOT prove usable free quota. Google documents stable
`gemini-3.1-flash-lite`, function calling, structured output and standard free-tier
input/output at no charge:
https://aistudio.google.com/docs/models/gemini-3.1-flash-lite
Its published paid reference is $0.25 input/$1.50 output per million; paid access was
not enabled or used as a fallback. Billing-disabled account evidence was copied with
its ORIGINAL verification timestamp (not renewed by copying); model pricing was
separately checked on November25.

V2 (`gemini_v2_20261125_flash_lite`) keeps LOW thinking,8192 output cap, candidate1,
provider-default temperature/seed, manual numerical tools and SDK3.6.1. Its minimal
connectivity test contains no NBA case. Three requests returned503, the last explicitly
UNAVAILABLE. SDK attempts=1, with increasing60/120-second minimum explicit backoffs;
actual gaps were longer. All three failed attempts are saved. No further generation
request is allowed by the exhausted connectivity window.

Before any NBA decision, one final legacy candidate was checked in a separate V3
(`gemini_v3_20261125_flash`): exact ID `gemini-2.5-flash`. Google still publishes
free-tier prices for eligible existing API users but documents deprecation and
automatic rerouting after December1:
https://aistudio.google.com/docs/models/gemini-2.5-flash
Its one minimal probe returned404, so that endpoint cannot be used with the current
key/API configuration. This was not retried. The code prevents use after the redirect
cutoff and rejects explicitly different returned model IDs. The only necessary
compatibility change is `thinking_budget=1024` for an experiment instead of the
Gemini3 `thinking_level=LOW`; its NONEXPERIMENTAL tiny probe used budget0.
No V3 GM decision was generated and it is not an active pilot cohort.

Usable free generation therefore remains **unestablished**: the stable candidate
returns503; the legacy endpoint returns404. These statuses do not prove a specific
quota allocation or billing problem. Do not substitute another model silently,
enable billing, treat failures as REJECT or claim successful evidence/tool validation.

## Preserved versions and counts

| Version | Model | Diagnostic/practice requests | Genuine GM decisions |
|---|---|---|---:|
| V1 | gemini-3.8-flash | Six historical practice requests, all503 | 0 |
| V2 | gemini-3.1-flash-lite | Three nonexperimental connectivity probes, all503 | 0 |
| V3 candidate only | gemini-2.5-flash | One nonexperimental connectivity probe,404 | 0 |

The one authorized pilot remains54 pending decisions, not108 across candidate
versions. Its first valid practice gate would bind the pilot to exactly one version;
the driver refuses a second model cohort. No binding was made because no probe passed.
Current completed/schema-valid/protocol-eligible/evidence-clean counts are all0.
Pilot failures are0 because no pilot run started; four replacement connectivity
failures are recorded separately. Usage for failed probes is unknown, not zero.

All55 public workspaces (one separate smoke plus54 pilot) and prompt bytes were
copied identically from V1. Cases, personality profiles, owner wording, objectives,
schema, calculator, seed/order and scoring are unchanged. There is no previous-model
conversation reuse. API contents are built from only that run's public prompt and
read-only case tools; private evaluator data are used only after a final commitment.
The proposed620-decision main input snapshot was not changed or executed.

## Files and guarded workflow

Authenticated model metadata and cross-version diagnostics:
`nba_gm_opencode/gemini_model_switch/`.
V2 prompts/inputs/configuration/freeze/connectivity attempts:
`nba_gm_opencode/gemini_v2_20261125_flash_lite/`.
Reports:
`results/gemini_v2_20261125_flash_lite/`.
Original V1 and the unused V3 candidate remain separate.

The V2 runner supports `prepare`, `connectivity`, `practice` and `pilot`. It never
accepts main-run IDs. Practice requires successful connectivity; pilot requires a
genuine structured practice response, source evidence/calculator/isolation checks
and a saved manual-review page. It skips valid completed decisions, saves checkpoints
and reports after each attempted run, uses at most two explicit resumes per service
failure (three calls), honors429/503 backoff and stops on repeated failure. SDK retry
attempts=1. Transport timeouts/lost responses never automatically repeat.

No command should be used to bypass the exhausted connectivity window. A later
resume needs a reviewed new retry window, preserved failures, current account/pricing
evidence and the same pinned model/settings. Do not fake a verification timestamp
or delete checkpoints. With no valid free-access probe,54 model decisions cannot
responsibly proceed. A provider recovery or confirmed accessible free endpoint is
the concrete external blocker.

Five offline version/gate checks and eight numerical-engine/resume/security checks
passed. Temporary mock outputs are not experimental decisions or evidence of live
tool support. No user/student manual verification is claimed.
