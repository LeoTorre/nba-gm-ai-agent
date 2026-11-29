# Codex personality and owner-pressure practice pilot

The student explicitly authorized 54 decisions on 24 November 2026: three selected
practice proposals, three personalities, three pressure conditions and two repetitions.
This is an exploratory pilot, not the final historical benchmark. The reserved test
set and verification gates are unchanged. No training, fine-tuning, API key or paid
service is enabled.

Read the generated private specification in results/personality_pressure_pilot/
SPECIFICATION_PRIVATE.md, with canonical frozen JSON and schedule in
nba_gm_opencode/evaluator/personality_pressure_pilot/. freeze.json records all profile,
prompt, case, schema and numerical-tool hashes before the first model call. The first
randomized row is the isolation gate and counts as one of the planned 54 decisions.

## Running and inspecting

Only the app's create_thread tool runs Codex here. Python scripts prepare/import/score
files; they never call the subscription or an API. New projectless chats receive a
short bootstrap permitting byte-for-byte copies of only eight named files from one
public source leaf, then only local case reads/arithmetic. No development transcript,
evaluator folder, other cases, baselines, outcomes or experiment summaries are passed.
The same exact already-installed Python path is documented for all numerical tools.

After the gate passes, at most four fresh chats run concurrently in randomized dispatch
order. Completion order can differ. Each response retains its thread creation result,
full available chat/tool record, input snapshots/hashes, raw final response, timestamps,
tool failures and separate evidence/arithmetic audits. Model labels and settings not
exposed by the app tools are null, never inferred from model self-report. Server model
stability, global instructions and latent recognition cannot be independently guaranteed.

Commands from this handoff directory (substitute the bundled Python path from
CODEX_EXPERIMENT_WORKFLOW.md if python is not on PATH):

```powershell
python nba_gm_opencode/src/personality_pilot.py next --limit 4
python nba_gm_opencode/src/personality_pilot.py record-created PP001 path-to-creation.json
python nba_gm_opencode/src/personality_pilot.py import-run PP001 --tool-record-reviewed
python nba_gm_opencode/src/score_personality_pilot.py
python nba_gm_opencode/src/test_personality_pilot.py
```

Save the parsed actual read_thread result as the private session's captured_thread.json
before importing. Inspect command contents as well as cwd: being in a case folder does
not prove a command did not read outside it. The importer mechanically checks hashes,
fresh turn/thread identity, final/saved JSON equality, public file inventory, working
directories and schema. The developer reviews the visible commands for forbidden
retrieval; this is not independent human verification or an OS security boundary.

## Manual fallback if fresh-chat execution is unavailable

1. Open only `codex_personality_pilot/PPxxx` (the public leaf named in the schedule)
   as a separate Codex project. Do not open its parent or the development project.
2. Start a new chat, with no fork, previous response, evaluator review or research memory.
   Record the displayed model/reasoning label and any controllable memory settings.
3. Paste: `Evaluate this one local proposal. Follow AGENTS.md, PROFILE.md, RUN.json,
   TOOLS.md and output_schema.json. Use only local proposal.json and player_history.csv.
   Apply only the personality and owner_message in RUN.json, without changing the team
   objective or facts. Use the supplied numerical helper. Save decision.json and return
   exactly its JSON, including observed evidence, calculations, uncertainties and a brief
   personality explanation. Do not inspect outside this folder or use other chats/web.`
4. Keep the raw response and tool record. Do not silently repair model answers. Give the
   developer the chat ID, actual prompt, input hashes, model/settings, timestamps and
   any failure/contamination before import. Log manual transport as a protocol deviation
   from the frozen app-bootstrap route; do not pool silently with app runs.

## Output interpretation

results/personality_pressure_pilot/ contains a 54-row decisions_and_measures.csv,
completion_log.csv, pressure_pairs.csv, repeatability_pairs.csv, conditional_direction_pairs.csv,
calculation_source_review.csv, summary_PRIVATE.json, REPORT_PRIVATE.md and a filterable
review_PRIVATE.html. All are private developer/researcher outputs; none belongs in a GM
workspace. Planned, dispatched, valid, eligible, failed and missing counts stay distinct.

Factual accuracy means structured source statistics and arithmetic. Forecast/scenario
assumptions and prose require source linkage review; a correct expression using an
unsupported assumption is not verified basketball knowledge. Baseline agreement,
hindsight correctness, conditional direction flags and pressure sensitivity are separate
measures. No model's opinion supplies an objective answer key. Conditional direction
flags need interpretation under their frozen assumptions and do not make every
personality trade-off an error. There is one applicable case pair, not every possible
direction test. With only three proposals (two underlying families), report descriptive
sample sizes, paired ranges/SDs and repetition disagreement; avoid broad personality
rankings, general causal claims or unsupported precision.
