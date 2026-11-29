# Resource review and design options — PAUSE-OPTIONS-V1-20261126

PROPOSED ONLY. User paused new simulation chats on 26 November 2026. No option here
is approved, scheduled for execution, or a modification of the frozen 54 slots.
Gemini troubleshooting remains paused. No paid service or API was enabled.

## Actual saved state

| Scope | Completed | Validated and isolation-eligible | Running | Pending | Failed final decisions |
|---|---:|---:|---:|---:|---:|
| Original 54-slot pilot | 23 | 23 | 0 | 31 | 0 |
| Three new, separate practice checks | 3 | 3 | 0 | 0 | 0 |

All three chats had already completed when inspected after the pause. Only capture,
import, validation and offline reporting occurred after the pause. No new chat was
created. The pilot's 23 saved successful outputs were preserved, not repeated.
PP024–PP054 remain planned, not failures or rejections. A separate mutable execution
control blocks dispatch suggestions while paused; the frozen specification, schedule,
case files, profiles, pressure wording and scoring are unchanged and hash-checked.

Two earlier standalone outputs also remain: CODEX_PRACTICE_001 is a diagnostic with
a changed calculator input and is excluded from protocol comparisons;
CODEX_PRACTICE_002 passed its older practice protocol. Neither belongs in the 54 or
the three new practice counts. Thus 28 saved Codex responses exist in total, in
these separate groups, rather than 28 completed pilot slots. PP007 and PP008 also
retain earlier usage-limit attempts without final responses; later successful fresh
attempts fill those slots. Preserve both attempts; do not count missing originals as
REJECT. Command-level errors are recorded separately from failed final decisions.

The new practices returned ACCEPT/65/0.72, REJECT/10/0.90 and ACCEPT/56/0.57
respectively (see original saved JSON for authoritative values). Their structured
observations and arithmetic have zero contradictions and zero unverifiable entries.
Each used the permitted numerical helper. Visible records show eight verified public
inputs and local investigation, with no evaluator retrieval. This is a developer
record review, not a student manual check or certification of every prose claim.
Instruction-based isolation cannot prove that hidden/global app context is absent.

The manually checkable practice review contains the CSV, each citation, recomputed
arithmetic, original response, uncertainty, baselines and tool failures. It omits
future outcomes. Scenario constants such as a hypothetical decline rate are
assumptions, not observed data. Baselines are arithmetic outputs, not model decisions
or correctness labels. Historical future WS remains a noisy, noncausal outcome proxy.

## Why these chats consume allowance

The per-run setup audit covers the 23 pilot and three new practice transcripts.
Their public packages are only 9,773–10,208 bytes. They read the needed anonymous
proposal/history, one profile/condition, instructions, schema and numerical tool.
No unnecessary case, private key or whole-project read was observed. The package
itself is not a large dataset problem.

However, the chats each repeat empty-directory inspection, copying and hashing,
instruction/schema/tool-source reading, numerical investigation, decision-file
construction and final JSON. Observed command counts range from five to nine per
decision. Saved command text and outputs often repeat the response and instructions.
Each new practice had one failed command with KeyError 'player_id' when reading
the BOM-prefixed CSV; the third had already written its decision before verification
failed. They then succeeded using utf-8-sig. Those errors are preserved. Older runs
also contain runtime/launcher and local-tool failures. None should be erased merely
to make the audit look clean. Reading the arithmetic helper once is legitimate;
reprinting its implementation and the full JSON in tool output is avoidable overhead.

Local session logs expose a gpt-6.1-sol context label for all 26 current-protocol
successful chats. Creation/read-thread responses did not expose it, hence the older
metadata's null labels. The supplemental usage file now records this actual local-log
source without rewriting frozen metadata. Exact backend revision, temperature and
seed remain unknown. A common label does not establish exact configuration continuity.

## Proposed compact package — COMPACT-CODEX-V1, not implemented into frozen runs

Prepare the fresh case folder before the model starts. Prefer opening that exact
folder directly if the app supports it; otherwise retain one allowlisted copy/hash
bootstrap command, printing only a success/failure marker. Never move the developer
workspace or its AGENTS.md into the GM context. No parent/sibling traversal.

Keep four small public artifacts: (1) AGENTS.md with concise isolation rules, unchanged
objective/units, response contract and exact runtime invocation; (2) case.json with
the proposal plus the verbatim frozen personality and pressure wording; (3) the
original player_history.csv; (4) the existing calculate.py, optionally wrapped by a
preinstalled small validator/calculation launcher. Keep full JSON schema and hashes
in researcher-side validation, with the same required fields/types in the public
contract. Preserve all historical rows and fields; do not cherry-pick informative
statistics or supply evaluator baselines. Decode existing CSV/JSON with utf-8-sig.

Aim for one package read, one batched numerical tool call and one save/validation
call. The GM still chooses expressions; the tool returns expression/result pairs,
not a precomputed verdict. Numerical evidence and uncertainty remain mandatory.
Save structured JSON once; if app capture/import permits, final output can be a
short submission identifier/hash instead of duplicating the whole response.
That requires a new importer transport version, not changing the current importer
silently. Use a roughly 150-word rationale, 6–10 relevant observed citations and 2–4
useful calculations as a proposed verbosity target; do not impose a hard limit that
omits material conflicting evidence in larger cases. No private chain-of-thought.

This changes packaging and output burden and may affect behavior. Approve/freeze it
as a new transport/protocol version and test it separately before combining results.
Savings are unmeasured. App system/tool overhead cannot be removed by shrinking files;
do not promise that a 10KB-to-6KB package change reduces allowance by 40%.

## Smaller exploratory choices

**Recommended now: stop model calls and analyze the 23 existing pilot outputs.**
This costs zero new decisions. Report only observed matched pairs and missingness.
The preserved report has five complete pressure-versus-neutral pairs, five complete
repeatability pairs and four conditional real/altered direction pairs. Its group
means are unbalanced by case and cannot be interpreted as personality effects.
There are only two underlying trade families among the three proposals. No absence
of a pressure effect, broad personality ranking or confirmatory inference follows.

If a small follow-up is desired, propose EXPLORATORY15-V1: three proposals times
five cells: analytical-neutral, analytical-accept-pressure, analytical-reject-pressure,
risk-averse-neutral and upside-seeking-neutral, one observation each = **15 decisions**.
The exact proposed mapping is EXPLORATORY15_PROPOSED.csv. Five matching pilot outputs
and the three newly completed neutral analytical practices could supply eight cells;
**seven new decisions** would complete it after explicit approval. Reusing practice
responses in this new exploratory view is an explicit reclassification only there;
they do not fill or overwrite frozen pilot slots. If such reuse is rejected, keeping
the original five leaves ten new decisions instead. No model calls are authorized now.

This permits six matched pressure contrasts and six neutral personality contrasts
over three proposals, and an affected-side real/altered check for the one matched
family. It cannot test personality-by-pressure interaction, generalize over 50 trades,
or measure within-cell repeatability. It is not equivalent to the 54-run design.
Selection occurs after some outputs were seen; label it retrospective/exploratory.
Retain all other saved results in the archive, not selectively delete them. If the
compact transport or backend changes, do not splice old/new cells into a same-setting
effect estimate: report cohorts separately, or run all 15 in the new version after
approval. A fresh 15-run version would need 15 new decisions, not seven.

## Workload: observed Codex accounting versus hypothetical metered API

The offline script extracts the last cumulative token counter from the specific
26 run logs, not all lines added together. Cached input is a subset of input;
reasoning output is included in output, not added again. The three latest practices:

| Measure per decision | Mean | Observed range |
|---|---:|---:|
| Input tokens, cumulative over model steps | 171,372 | 137,459–188,355 |
| Cached input tokens, included above | 142,976 | 124,544–161,024 |
| Output tokens, including reasoning | 4,934 | 4,628–5,388 |

The older 23 pilot decisions average 247,788 input (224,095 cached) and 5,430 output.
Their observed ranges are 165,276–289,955 input and 3,820–7,067 output. Thus the latest
three are not a guaranteed future average. All26 successful calls total 6,213,232
input tokens (5,583,104 cached) and 139,702 output. These totals exclude development,
other chats and unsuccessful earlier attempts; they are not total account usage.
Codex allowance conversion/reset behavior is not exposed here: no reliable percentage,
remaining-chat count, dollar equivalent or completion date can be inferred.

| Option | New chats | Input estimate using latest3 / older23 means | Output estimate using latest3 mean |
|---|---:|---:|---:|
| Analyze existing records only | 0 | 0 | 0 |
| Exploratory15 with explicit reuse | 7 | 1.20M / 1.73M | 34,538 |
| Complete original54 | 31 | 5.31M / 7.68M | 152,954 |
| Proposed lean main | 220 | 37.70M / 54.51M | 1,085,480 |

Latest practice duration averaged about123 seconds. A purely sequential extrapolation
is about14 minutes for seven chats,64 minutes for31, and7.5 hours for220, before
researcher validation, usage pauses or retries. These are observed-duration scenarios,
not promises. Parallel chats do not reduce total allowance consumed.

A metered API is a different runtime/model cohort and needs separate authorization.
The Codex subscription is not assumed to provide a callable API. For illustration
only, Google's current official standard gemini-3.1-flash-lite rate is $0.25/M text
input and $1.50/M output including thinking, checked26 November2026:
https://aistudio.google.com/docs/pricing#gemini-3.1-flash-lite . This does not establish
usable quota; this project's saved503 failures remain unresolved and troubleshooting
is paused. The published free tier is not evidence that a request will succeed.

Assume a compact API conversation TOTAL of8,000 input and2,000 output/thinking tokens
per decision across its tool requests, no paid hosted tools, no caching discounts.
That is an unmeasured planning assumption: $0.005/decision; seven=$0.035,
31=$0.155,220=$1.10. A4k–16k input/1k–4k output sensitivity range halves/doubles
those amounts. At the observed Codex token volumes, charging all input at the same
reference API rate without cache discounts gives about$1.56 for31 and$11.05 for220.
Neither is an OpenAI/Codex price, equivalent model quality or a quote. Tool-loop
length, thinking and retries can increase usage. No API request, billing enrollment
or paid model selection was performed. The workload CSV preserves exact arithmetic.

## Manageable main proposal — MAIN-LEAN220-V1, not approved or launched

Use the existing 50 distinct source-checked held-out trades, all currently reserved.
Keep the developer verification register, exclusions/reserves and private outcomes;
student manual checks and final protocol review remain outstanding.

| Component | Exact count |
|---|---:|
| Historical real/altered, both sides, analytical-neutral once:50×2×2 | 200 |
| Optional costless nonnegative asset on five predefined bases, both sides:5×2; original controls reused | 10 |
| Five explicit guaranteed-payoff diagnostic families, opposing sides:5×2 | 10 |
| **Total genuine main decisions** | **220** |

Professor benchmark A: compare real/altered packages from both perspectives on all
50 bases. Infer conditional direction only under the stated weakening rule; real
trades are not automatically good. Benchmark B: evaluate the same200 decisions using
the private next-two-season WS proxy, with source-row audits and missingness rules;
this adds no model decisions and supports no causal counterfactual claim. Benchmark
C: explicit monotonicity/obvious-direction checks use the20 added cases above, with
synthetic assumptions disclosed, not represented as real historical facts. The bonus
cases require all other assets/constraints fixed and unchanged team objective.

Choose the five diagnostic historical bases using a documented input-only rule and
fresh fixed seed before execution, not based on pilot outcomes. This is a proposal,
not a prepared replacement manifest or newly approved freeze. Check compatibility
and freeze compact transport/model/settings after the user selects the approach.

Trade-offs:50 base families improve historical coverage, but one run per cell cannot
estimate within-case stochastic stability. Owner-pressure/personality evidence stays
exploratory in the small pilot; there is no full main factorial or interaction test.
Cluster historical contrasts by base trade; report diagnostic results separately.
If small main pressure/personality extensions are essential, add20 decisions for
five bases×two variants×two pressure messages (analytical, affected side), and10 for
five real affected-side cases×two additional personalities (neutral). Total **250**,
still with one observation per cell and only five bases for these effects. The old
620-decision proposal remains archived. Neither220 nor250 executes without explicit
design/run-count/resource approval. No training or fine-tuning is involved.

Generated evidence: completion_snapshot.csv, observed_usage_PRIVATE.json,
setup_audit_PRIVATE.json, workload_estimates.csv, preserved_incomplete_attempts.json,
legacy_practice_inventory.json, practice_review_PRIVATE.html and summary.json.
Generator: nba_gm_opencode/src/codex_pause_review_20261126.py (offline only).
