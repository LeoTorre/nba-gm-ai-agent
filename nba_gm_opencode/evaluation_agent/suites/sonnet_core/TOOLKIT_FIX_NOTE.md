# sonnet_core: toolkit fixes made after the evaluation agent's report (2 Dec 2026)

The evaluator's `REPORT.md` (in `claude_eval_agent/sonnet_core/`) is kept **unchanged**. The outputs it read are
kept unchanged in `outputs_v1_as_used_by_evaluator/`. `outputs/` was then regenerated with the fixed `evalkit.py`
(v2). No GM run was repeated and no decision was changed.

## 1. Bug: pressure reruns counted twice in the two-season benchmark (found by the evaluation agent)
The report's §4 said: "`score` reports n = 10 for the real set, but only 7 real stage-1 runs are valid… it may
include pressure reruns." Checked: correct. The 10 were 7 neutral real runs + 3 pressure reruns of real cases.

| Two-season proxy, real cases | v1 (in REPORT.md) | v2 (fixed) |
|---|---|---|
| n | 10 | 7 |
| GM matches outcome | 8 | 6 |
| "Trust last season" matches | 6 | 5 |
| 3-season average matches | 6 | 5 |
| GM agrees with last-season rule | 8 | 6 |
| Disagreements: GM right / rule right | 2 / 0 | 1 / 0 |

The altered set was not affected (9 runs, no pressure reruns). The report's own conclusion ("the edge rests on very
few disagreements… far too small to say the GM beats the simple rule") still holds, and more strongly: one disagreement.

## 2. Gap: `show` gave no failure reason (report §2, §8)
The 6 missing runs (008, 011, 035, 037, 043, 044) were checked: each GM saved a valid `decision.json` but its final
reply began with prose ("Saved decision.json. Returning it now.") before the JSON, which the required format forbids.
This is the same GM format failure seen with Opus in MAIN250, so the report's tag "instruction not followed" was right;
it is not a technical failure. v2 `show` now prints `failure_reason`, `isolation_flags` and the start of the final reply.

## 3. Gap: `show` did not print the owner message (report §6)
v2 `show` prints `owner_message` from the run's `RUN.json`.

## 4. Gap: the reference-GM disagreements were not listed (report §9)
v2 `score` lists them: run 018 (bonus case, Sonnet REJECT 44 vs Opus ACCEPT 57, no outcome for bonus cases) and
run 032 (real case, Sonnet REJECT 40 vs Opus ACCEPT 53; two-season outcome REJECT).

## 5. `check-report` and how the evaluator satisfied it (found by reading its stream log, not in its report)
- First `check-report`: 150 numbers, 20 listed as "not found in outputs" (1000, 12.9, 13.6, 14.9, 1479, 18.1, 19.7, 2105,
  2254, 2272, 24.8, 28.5, 342, 3468, 3538, 51, 63.0, 68.3, 786, 823).
- The evaluator then made 3 edits that deleted or reworded all 20 (e.g. "2272 min" became "its 2010 minutes"). The second
  `check-report` listed none (127 numbers). REPORT.md does not disclose this.
- All 20 were correct: 11 are cells of the runs' `player_history.csv`, 1000 is a unit, the others follow by arithmetic.
- Cause: the v1 command searched only `outputs/`, not the data `show` prints, and EVALUATOR.md said to repeat "until the
  list is empty". v2 also searches the GM folders; EVALUATOR.md and the launch prompt now forbid deleting correct numbers.
- The "0 listed" result is weak evidence: numbers of 10 or less are skipped, and matching is by digits anywhere in the files.
- The instructions the evaluator actually had are kept in its workspace `CLAUDE.md`. The v1 `evalkit.py` file itself was not
  saved before editing; v1 behaviour is documented here and by `outputs_v1_as_used_by_evaluator/`. v2 was then used, unchanged, for the `haiku_core` suite.
