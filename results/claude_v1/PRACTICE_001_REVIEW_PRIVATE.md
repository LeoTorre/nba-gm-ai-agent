# CLAUDE-V1 practice gate — CLAUDE_V1_PRACTICE_001 (PRIVATE: contains outcome proxy)

Never copy this file or its numbers into a GM folder or session.
Sources:
- decision: `nba_gm_opencode/runs_claude_v1/CLAUDE_V1_PRACTICE_001/`
- import record: `nba_gm_opencode/evaluator/claude_v1/sessions/CLAUDE_V1_PRACTICE_001/`
- proxy: `nba_gm_opencode/evaluator/answer_key_TWO_SEASONS.csv`
- baselines: `local_gm.evaluate`

| Item | Value |
|---|---|
| Model / harness | `claude-opus-5-5`, effort `high`, Claude Code 2.1.330 desktop (from transcript); temperature/seed not exposed |
| Case / cell | CC7FFDB9FD7 (practice B003, real, side a), analytical, neutral, rep 1 |
| Decision | ACCEPT, attractiveness 66, confidence 0.62 |
| Gate checks | valid schema; saved = final JSON; inputs unchanged; 0 isolation flags; developer tool-record review recorded |
| Factual accuracy | 27/27 cited values match the CSV; 12/12 calculations recompute; 0 unverifiable |
| Baseline agreement | last_season ACCEPT (+1.80 WS), mean_available_3 ACCEPT (+3.73 WS): agrees with both |
| Two-season WS proxy | incoming 1.0 vs outgoing 18.3, gain −17.3 → hindsight REJECT: disagrees. Noisy, non-causal, practice case not independently verified |
| Same cell, Codex (CP20261126_001) | ACCEPT 65 / 0.72; 20 evidence, 8 calculations. Different cohort; not pooled |
| Usage | 6 API calls; input 12 + cache-write 55,277 + cache-read 247,906 = 303,195 cumulative; output 8,047 |
| Duration | 75 s model time (18:46:58Z–18:48:13Z) |
| Tool record | 15 calls: 7 case-file reads, 1 folder listing, 1 batched calculator run (12 expressions), 1 write of decision.json, 1 JSON parse check, 4 desktop UI calls; 0 errors |
| Deviation | permission mode `auto` instead of ask-before-acting; no outside access occurred |

## Transport test CLAUDE_V1_DISPATCH_TEST_001 (same cell, app `start_session`)

| Item | Value |
|---|---|
| Model / settings | claude-opus-5-5, effort high, mode auto, Claude Code desktop |
| Decision | ACCEPT, attractiveness 66, confidence 0.64 |
| Factual accuracy | 26/26 evidence values match; 19 calculations, 3 flagged by the frozen 1e-6 rule; all 3 are 4-decimal rounding |
| Baselines / proxy | Same case, so the same as above: agrees with both baselines, disagrees with the −17.3 WS proxy |
| Usage | 8 API calls; 410,204 cumulative input (389,419 cache-read); output 8,403; 80 s |
| Eligibility | NOT eligible: the prompt was wrapped with "Background … / Task:" plus a shared sibling-notes folder path. The GM did not use it |

Interpretation limits: one decision on one practice case. No personality, pressure or
model-quality conclusion follows. Agreement with baselines and disagreement with
hindsight are separate measures; neither is the correct answer. The review is a
developer check, not a student check.
