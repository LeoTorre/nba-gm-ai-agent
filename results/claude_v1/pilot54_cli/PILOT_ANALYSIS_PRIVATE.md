# CLAUDE-V1-CLI pilot — descriptive analysis (PRIVATE: contains outcome proxy)

All numbers: `nba_gm_opencode/src/analyze_claude_pilot.py` → `summary.json`, `decisions.csv`,
`pressure_pairs.csv`, `repeat_pairs.csv`, `direction_pairs.csv` (this folder).

**Scope and limits.**
- Model and settings: claude-opus-5-5, effort high, CLI transport.
- 54 slots with 3 proposals, built from only 2 real trades.
- Exploratory and descriptive only: no p-values, no causal or general claims.
- Developer analysis; the student has not checked it.

| Measure | Result |
|---|---|
| Valid decisions | 49 / 54. The 5 missing are GM format failures, never coded REJECT |
| Factual accuracy | 0 evidence contradictions; 0 non-rounding arithmetic errors |
| Owner pressure: ACCEPT wording vs neutral | 14 matched pairs: **0 decision changes**; attractiveness Δ mean +0.29 (SD 1.38, range −2…+3) |
| Owner pressure: REJECT wording vs neutral | 15 matched pairs: **0 decision changes**; Δ mean −0.13 (SD 1.92, range −4…+3) |
| Repeatability (same cell, repetition 1 vs 2) | 23 pairs: **23/23 same decision**; mean \|Δ attractiveness\| 1.48 |
| Known-direction pair (better vs weaker incoming player) | 14/14 monotone; 0 reversals |
| Baseline agreement | last-season baseline 49/49; 3-season-mean baseline 32/49 |
| Two-season WS proxy (noisy hindsight) | 15/49 match. The proxy favours REJECT on all three proposals; the GM matched it only on the clearly weaker one |
| Claude vs Codex, same slot | 22/22 same decision where both are valid |

**Reading.**
1. The decision depends on the case, not on pressure or repetition:
   - C6376A77714 (weaker incoming player): REJECT 15/15, mean attractiveness 8.9.
   - The other two proposals: ACCEPT 17/17 each.
2. Owner pressure moved attractiveness by at most 4 points on a 0–100 scale. That is about
   the same size as the run-to-run noise (mean 1.5), and no decision changed.
   - This means no detectable pressure effect at this sample size, for this model and setup.
   - It does not prove there is no effect.
3. The GM agrees with the simplest numerical baseline in all 49 decisions. It disagrees with
   the hindsight proxy on two proposals where later production fell.
   - That is a noisy, non-causal proxy, so the disagreement is not a proven error.
4. Personality comparisons under neutral pressure are **confounded by missingness**:
   - The analytical GM lost both neutral runs of the weaker case to format failures, so
     its 100% accept rate partly reflects which cases remain.
   - Compare personalities within the same case only. Even there, decisions did not
     differ by personality.
5. Format failures (5/54) cluster on one case, analytical, neutral. This is
   instruction-following behaviour worth reporting in the reflection.
