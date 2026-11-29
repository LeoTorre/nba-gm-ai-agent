# CLAUDE-V1 54-decision pilot — protocol (FROZEN 26 Nov 2026 at the user's approval)

Frozen with claude-opus-5-5 / high / auto. Record: `nba_gm_opencode/evaluator/claude_v1/pilot54/`
(specification.json, schedule.csv, freeze.json with 542 hashes). Folders:
`../claude_gm_pilot/CLAUDE_V1_PP001…PP054`. Runs happen only when the researcher starts them.
The proposal text below is kept as approved.

Transport chosen by the user on 26 Nov 2026: **manual new Claude Code desktop
sessions** (method A). Automatic `start_session` launching is excluded: it injected a
sibling-notes folder (CLAUDE_MIGRATION_NOTES.md §4a). Nothing below runs until the user
confirms the three settings and says to freeze.

## Design (unchanged from the frozen Codex pilot)
- Cells: 3 proposals × 3 personalities × 3 pressures × 2 repetitions = **54 new Claude
  decisions**. They use the frozen public bytes and the frozen order (seed 2026112401,
  PP001 → PP054).
- Separate cohort: never pooled with the 23 Codex decisions, the Claude practice run or
  the transport test.
- Public-file changes are the same as in the eligible practice run: AGENTS.md → CLAUDE.md
  (identical bytes), local Python path in TOOLS.md, a `.claude/settings.json` deny list,
  and the frozen manual-fallback start prompt. The CSV is kept unchanged, including its BOM.

## Settings to confirm (pre-registered; the importer flags any run that differs)

| Setting | Proposed | Why |
|---|---|---|
| Model | `claude-opus-5-5` | Same as the eligible practice run |
| Effort | `high` | Same as the practice run |
| Permission mode | `auto` | Same as the practice run. No approval clicks means less of your time and no researcher-specific approval variation. Isolation then rests on the deny list plus the per-run tool-call audit. The alternative, `default` (ask), adds clicks to every run |

## Per-run routine (about 5–8 minutes each)
1. Run `python nba_gm_opencode/src/claude_experiment.py next --copy folder` to put the next
   folder path on the clipboard, and paste it into the folder picker. Before sending, run
   `next --copy prompt` to put the prompt on the clipboard. Added after the wrong-folder
   incident; see mistakes.md.
2. In the Code tab, start a new session on that folder (the leaf only). Set the model,
   effort and mode above, paste START_PROMPT, send, and wait for the JSON. Don't reply.
3. Tell the development session "done" (or several at once). It imports each run,
   checks the settings and isolation, reviews the tool calls, and reports flags.
   Then move on to the next run.
4. Failures (usage limit, error, no JSON) are recorded with `record-failure`.
   A slot can be retried only in a fresh retry folder, and only on your instruction.
   No outcome-based exclusions.

## Workload and cost (from the two Claude practice observations)
- Per decision: about 0.30–0.41M cumulative input tokens (mostly cache reads),
  about 8k output tokens, 75–80 s of model time.
- Over 54 decisions: about 16–22M cumulative input and 0.43–0.45M output, roughly 70 minutes
  of model time. With your handling, about **5–7 hours** in total, best split over several sittings.
- No separate charge under your subscription unless extra usage or API billing is turned on.
  The runs do use your plan's usage limits, and Opus uses them faster. A usage-limit stop is
  recorded as a failure and resumed later in a fresh session; it is never coded REJECT.

## What analysis this supports (descriptive only)
- Factual accuracy: evidence and arithmetic, with rounding-only differences reported separately.
- Paired pressure contrasts: up to 18 per pressure direction.
- Repeatability: 27 pairs.
- Personality descriptives.
- The one conditional real-vs-weaker direction pair family.
- Baseline agreement and the noisy two-season WS proxy.

Three proposals from two underlying trades allow no causal or general claims.

## To freeze, once you approve
```powershell
python nba_gm_opencode/src/claude_experiment.py prepare-pilot --model-id claude-opus-5-5 --effort high --permission-mode auto --confirm-freeze
```
This creates `../claude_gm_pilot/CLAUDE_V1_PP001…PP054`, the private records and
`evaluator/claude_v1/pilot54/freeze.json`. It makes no model call.
