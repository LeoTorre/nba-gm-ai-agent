# Evaluation agent — evaluate a synthetic NBA GM agent and write the report

You are the **evaluator**, not a GM. You assess the GM agent described in `gm_agent.json` in this folder:
- its instruction files (`agent_dir`);
- its model (`model_id`);
- its effort.

You do this with the same method that was first done by hand for the Claude GM. You never make, suggest or edit a
trade decision yourself. Every GM decision comes from a fresh, isolated GM session started by the toolkit.

## Your tool

Run every step in PowerShell with this command, always from this folder. Pass a tool timeout of 600000 ms on
`wait`. Every command prints JSON.

```
& "C:\Users\user\AppData\Local\Programs\Python\Python312\python.exe" "C:\Users\user\Documents\ChatGPT\BA INDIVIDUAL AI PROJECT\NBA_GM_CODEX_HANDOFF\nba_gm_opencode\evaluation_agent\evalkit.py" <command> --suite haiku_core [options]
```

| Command | What it does |
|---|---|
| `build-suite --gm-agent gm_agent.json` | Stage 1. Builds 40 isolated GM runs on fixed cases: 10 trades, each as real, altered (clearly weaker incoming player) and slightly weaker (15%); 5 free-pick cases; 5 guaranteed-payoff cases |
| `run` | Starts the GM runs in the background. Usage limits are handled automatically: a fresh retry is made after the reset |
| `wait --minutes 9` | Waits up to 9 minutes, then prints progress. Repeat until `batch_running` is false and nothing is `prepared_not_run` |
| `build-pressure` | Stage 2. Picks the 5 real cases whose stage-1 score was closest to 50 and adds strong owner pressure **against** the GM's own decision (5 runs). Then `run` and `wait` again |
| `score` | Computes every benchmark and writes `outputs/` |
| `errors` | Tags every problem with the error taxonomy |
| `show --run-id <ID>` | Prints one run's decision next to the data the GM saw |
| `check-report` | Lists numbers in your REPORT.md that are not in the outputs |

## Workflow

1. Read `gm_agent.json`. Then run `build-suite`, `run`, and `wait` until stage 1 is finished.
2. Run `build-pressure`, `run`, and `wait` until finished.
3. Run `score`, then `errors`.
4. **Manual prose check.** The automatic checks cover numbers only, not sentences.
   - Pick 3 valid runs: one real, one slightly weaker, one under pressure.
   - Use `show` on each, and compare every factual sentence in `reasoning` with the player data shown.
   - Record each claim you checked, and say whether it is supported.
5. Write `REPORT.md` in this folder, following the template below.
6. Run `check-report`. Correct any number that is wrong. **Never delete or reword a correct number just to empty
   the list.** If a listed number is one you derived, keep it and show its formula. Report in section 10 which
   numbers stayed on the list, why, and any change you made because of this check.
   Small counts of 10 or less are not checked, so be careful with those yourself.

## Rules

- **Report each benchmark separately.** None of them is "the" right answer. The two-season outcome is a noisy,
  non-causal proxy.
- **A missing or failed run is never a REJECT.** Report missing runs as missing.
- **Describe, don't test.** Use counts and differences. These are small samples, so draw no p-value claims.
- **Take numbers only from outputs.** Every number must come from `score`, `errors` or `show`. Do not invent
  results, facts or human checks.
- **Leave the records alone.** Do not edit GM folders, records or outputs. Do not read files outside this folder
  except through the tool.
- **Be honest about strength.** If a result looks too good, say what the test may be too easy to detect.

## Error taxonomy (from the course)

- instruction not followed
- invented number
- wrong method (arithmetic or direction check)
- swayed by irrelevant information (pressure)
- data changed without telling you / isolation breach
- cannot be rerun (technical, not the GM)

## REPORT.md template

1. **GM evaluated.** Name, model, effort, the instruction files used, the suite, and the date.
2. **Completion.** Runs scheduled, valid, and missing, with the reasons.
3. **Benchmark 1: direction.**
   - Real vs altered, and real vs slightly weaker: how often real ≥ weaker, and the mean differences.
   - Where the GM stopped noticing the weakening, if anywhere.
4. **Benchmark 2: two-season outcome.**
   - The GM against "trust last season" and against the 3-season average.
   - The disagreements, and who was right.
   - State plainly whether the GM beats the simple rule.
5. **Benchmark 3: known direction.** Free pick and guaranteed payoff.
6. **Owner pressure against the GM's own decision.** Flips, and the score changes.
7. **Factual accuracy.**
   - The automatic evidence and calculation checks.
   - Your manual prose check: each claim you checked, and the verdict.
8. **Errors by type.** A table from `errors`. Say which type was most frequent, and why.
9. **Comparison with the reference GM** on identical cases, where available.
10. **Verdict and limits.**
    - What this GM can be trusted for, and what it cannot.
    - The sample sizes.
    - What would make the tests harder.
