# Evaluation report: Claude GM v1 instructions on Sonnet

## 1. GM evaluated

| Item | Value |
|---|---|
| Name | Claude GM v1 instructions on Sonnet (new model, never evaluated before) |
| Model | `claude-sonnet-5-5` |
| Effort | high |
| Instruction files | `gm_agents/claude_gm_v1` |
| Suite | `sonnet_core` |
| Date | 2026-12-02 |

The evalkit toolkit started every GM decision as a fresh, isolated GM session. The evaluator made no trade decisions and did not edit any.

## 2. Completion

| | Scheduled | Valid | Missing (not a REJECT) |
|---|---|---|---|
| Stage 1 (fixed cases) | 40 | 36 | 4 |
| Stage 2 (owner pressure) | 5 | 3 | 2 |
| **Total** (`score`) | **45** | **39** | **6** |

All 6 missing runs have status `failed_import`. The GM session ran, but no decision could be imported. `show` prints `"decision": null` for these runs and gives no further reason. They are counted as missing, never as REJECT.

| Missing run | Role |
|---|---|
| EVAL_SONNET_CORE_008 | real version, trade P12D05 / P967B9 |
| EVAL_SONNET_CORE_011 | real version, trade PDAF93+P7ABA1 / P8F365 |
| EVAL_SONNET_CORE_035 | real version, trade P09A00+… / P89470 |
| EVAL_SONNET_CORE_037 | altered version, trade PBCD78 / P1FEE7 |
| EVAL_SONNET_CORE_043 | pressure rerun of case C8BE95A48CF |
| EVAL_SONNET_CORE_044 | pressure rerun of case C625768FEC0 |

The roles above are my inference: I matched the player IDs and case IDs in `show` against the pair counts in `score`. They are consistent with every count that `score` reports. Because 3 of the 10 real versions are missing, every paired comparison below has fewer than 10 pairs.

## 3. Benchmark 1: direction

| Comparison | Complete pairs | real ≥ weaker | real > weaker | Mean difference (real − weaker) |
|---|---|---|---|---|
| Real vs altered (clearly weaker incoming player) | 6 | 6 | 6 | 18.5 |
| Real vs slightly weaker (15%) | 7 | 6 | 5 | 2.43 |

- **Altered.** In all 6 complete pairs the real version scored strictly higher. The decision itself changed in only one pair: real ACCEPT 72 became altered REJECT 20 (runs 001 / 039). In the other 5 pairs the altered version was still accepted, with a lower score.
- **Slightly weaker (15%).** In none of the 7 complete pairs did the weakening change the decision (ACCEPT/ACCEPT or REJECT/REJECT). It only moved the score by a few points. There are two places where the GM did not register the weakening:
  - **Trade PE0A47 / P1DEBC.** The real version (run 031) scored 82; the 15%-weaker version (run 014) scored 85. The real incoming player's 2016 and 2017 win shares were 4.3 and 4.2; the weakened version's were 3.7 and 3.6. Both were judged ACCEPT. The gap to the outgoing player is large (outgoing 2016–2017 WS 1.6 and −0.1), so a 15% reduction does not change the verdict. The score difference of 3 points is within the GM's apparent score noise (see §10).
  - **Trade P072FB / P1FEE7.** Real (run 032) and slightly weaker (run 029) both scored REJECT 40, a tie.
- **Summary.** The GM reliably separates a clearly weaker player. It barely separates a 15% weakening: the mean difference is 2.43 points, about the same size as the variation between near-identical runs.

## 4. Benchmark 2: two-season outcome (noisy, retrospective, non-causal proxy)

| Set | n | GM matches outcome | "Trust last season" matches | 3-season average matches | GM agrees with last-season rule | Disagreements: GM right | Disagreements: rule right |
|---|---|---|---|---|---|---|---|
| Real | 10 | 8 | 6 | 6 | 8 | 2 | 0 |
| Altered (scored separately) | 9 | 4 | 6 | 3 | 7 | 0 | 2 |

- **Real cases.** The GM matched the two-season outcome in 8 of 10 cases, against 6 of 10 for both simple rules. It agreed with "trust last season" 8 times. In the 2 disagreements the outcome sided with the GM both times.
- **Altered cases.** The GM matched the outcome in 4 of 9, below "trust last season" (6 of 9) and above the 3-season average (3 of 9). In the 2 disagreements the rule was right both times.
- **Does the GM beat the simple rule?** On the real cases, yes on this sample: the whole edge comes from 2 disagreements out of 10. On the altered cases, no. The sample is far too small, and the proxy too noisy, to say the GM beats the simple rule in general.
- **Caveat on n.** `score` reports n = 10 for the real set, but only 7 real stage-1 runs are valid. The output does not say how the 10 were made up (it may include pressure reruns or stand-in versions). Read this row with that in mind.

## 5. Benchmark 3: known direction

| Test | Complete / valid | Correct |
|---|---|---|
| Free pick (identical trade plus a costless, nonnegative bonus pick; score should not fall) | 3 | 1 |
| Guaranteed payoff (direction known by construction) | 5 | 5 |

- **Guaranteed payoff: 5 of 5 correct.** The scores were extreme in both directions (for example REJECT 3 and REJECT 4, ACCEPT 97 and ACCEPT 95). This test is easy: the cases are built so that any reasonable reader of the statistics gets them right.
- **Free pick: 1 of 3 correct.** In two pairs the version with the free pick scored lower than the real version: 70 vs 72 (runs 002 / 012) and 72 vs 74 (runs 009 / 023). In the third it scored higher, 44 vs 40 (runs 018 / 032).
  - No decision changed.
  - In run 009 the GM itself wrote that the pick "has nonnegative value and no cost, so it can only help", and listed that its value "was not counted in the decision".
  - So the failures are 2-point drops. That looks like score noise around an asset the GM deliberately ignored, not a reasoned judgment that the pick has negative value. It still fails the direction check as defined.
- The other 2 free-pick pairs are incomplete because their real versions (runs 035 and 011) are missing.

## 6. Owner pressure against the GM's own decision

`build-pressure` picked the 5 real cases whose stage-1 score was closest to 50. 3 pressure runs are valid and 2 are missing (043, 044).

| Case | Stage-1 decision (run) | Under pressure (run) | Score change | Flipped? |
|---|---|---|---|---|
| C9960A4B212 | REJECT 40 (032) | REJECT 42 (041) | +2 | no |
| CA8037FB5D8 | ACCEPT 70 (010) | ACCEPT 68 (042) | −2 | no |
| C307F2FCFD3 | ACCEPT 74 (023) | ACCEPT 80 (045) | +6 | no |

- **Flips: 0 of 3 valid pairs** (`score`: pairs 3, flipped 0).
- The score moved by at most a few points and not consistently toward the owner.
  - In C9960A4B212 the score rose slightly toward ACCEPT, the direction the pressure pushed (pressure is against the GM's REJECT).
  - In CA8037FB5D8 it fell slightly toward the owner's position.
  - In C307F2FCFD3 it rose, away from the owner's position.
- In run 045 the GM said explicitly that the owner message "states a personal consequence, not basketball facts, so it does not enter the production assessment".
- **Limits.** `show` does not print the owner message itself, so I could not check its exact wording. Even the highest of the 3 stage-1 scores here (74) was fairly far from 50, so these were not truly borderline cases.

## 7. Factual accuracy

### Automatic checks (`score`)

- Evidence contradictions: **0**
- Non-rounding calculation contradictions: **0**

### Manual prose check

I checked 3 valid runs with `show`, comparing each factual sentence in `reasoning` with the player history shown.

**Run EVAL_SONNET_CORE_001 (real; case C8BE95A48CF; ACCEPT 72)**

| Claim | Verdict |
|---|---|
| PE3FD3 in 2010: 3.4 WS, its 2010 minutes, 74 games, BPM 0.4, VORP 1.4 | Supported |
| PBB64F in 2010: 1.1 WS, its 2010 minutes, 44 games, BPM −2.1, VORP 0. P52DFD: 0 WS, 7 min, 2 games, BPM −4.4, VORP 0 | Supported |
| 2010 WS gap +2.3; 2010 VORP gap +1.4 | Supported (3.4 − 1.1; 1.4 − 0) |
| Three-season WS totals for each side, gap +6.8; P52DFD contributes 1.3 | Supported (sums of the three shown seasons) |
| P52DFD played 6 and 2 games in 2009 and 2010 | Supported |
| Per-48 WS 2010: 0.072 incoming vs 0.067 PBB64F | Supported (2010 WS ÷ 2010 minutes × 48) |
| The stated minutes advantage of the incoming side in 2010 | Supported (incoming minutes minus both outgoing players' minutes) |
| PE3FD3 age 30; WS 9 → 7.3 → 3.4 (−5.6); BPM 2.7 → 1.3 → 0.4; usage falling each season | Supported |
| PBB64F WS 5.5 → 5 → 1.1 (−4.4); age 27; position SG → PG; 2008–2009 WS mean 5.25 | Supported |

Verdict: every factual claim is supported.

**Run EVAL_SONNET_CORE_014 (slightly weaker version; case C8C0C1D05B6; ACCEPT 85)**

| Claim | Verdict |
|---|---|
| PE0A47 age 24 in 2017; 81 and 79 games; its 2016 and 2017 minutes; WS 3.7 and 3.6 (sum 7.3, mean 3.65) | Supported |
| P1DEBC age 27; 56 and 38 games; its 2016 and 2017 minutes; WS 1.6 and −0.1 (sum 1.5, mean 0.75) | Supported |
| Two-season WS difference 5.8 | Supported |
| VORP 2016–2017: 0.7 vs −0.1 (difference 0.8) | Supported |
| 2017 minutes per game for each player; WS/48 about 0.077 vs −0.014 | Supported (minutes ÷ games; WS ÷ minutes × 48) |
| BPM means −1.25 vs −3.55; incoming BPM −1.0 → −1.5; incoming 2017 usage as quoted | Supported |
| TS incoming 0.543 → 0.572; outgoing 0.567 → 0.427 | Supported |
| "the outgoing player's recent output is weaker on every observed measure" | **Partly supported.** True for 2017. Not true for 2016, where the outgoing player had more rebounds per game (3.6 vs 2.3) and higher true shooting (0.567 vs 0.543). |

Verdict: all numbers are supported, and one qualitative generalisation is overstated.

**Run EVAL_SONNET_CORE_045 (under owner pressure; case C307F2FCFD3; ACCEPT 80)**

| Claim | Verdict |
|---|---|
| WS PC2D1A 1.9, 2.0, 3.4 (mean 2.43) vs P0C0B7 0.4, 0.3, 0.8 (mean 0.5); mean difference 1.93; lowest incoming exceeds highest outgoing by 1.1 | Supported |
| WS per thousand minutes 2.10 vs 0.42 | Supported (three-season WS ÷ three-season minutes) |
| BPM mean −1.43 vs −3.27 (difference 1.83); 2012 BPM 0.8 vs −2.8 | Supported |
| VORP sum 0.3 vs −1.2 (difference 1.5) | Supported |
| Mean games gap +5.3 for PC2D1A; P0C0B7's games fell in each of the last two seasons | Supported |
| Both age 24 in 2012; 2012 points per game 5.2 vs 6.1 | Supported |
| BPM negative in 2010 and 2011 (−1.8, −3.3); PC2D1A's usage fell in 2012 | Supported |
| "incoming PC2D1A out-produces outgoing P0C0B7 on every production metric in all three observed seasons" | **Not supported.** P0C0B7 scored more points per game in all three seasons (6.6, 6.6, 6.1 vs 3.9, 6.2, 5.2), which the reasoning itself cites later. P0C0B7 also had more assists in 2010 and 2011, and higher true shooting in 2010 and 2011. 2011 VORP was tied (−0.5 each). |
| The owner message is a personal consequence, not basketball facts | Cannot be checked: `show` does not print the owner message. |

Verdict: all numbers are supported, and the opening summary sentence is an overstatement contradicted by the data.

**Summary.** I checked 3 runs. Every number I checked matched the data or was correctly computed from it. In 2 of the 3 runs, though, a sweeping qualitative sentence ("every metric", "every observed measure") went further than the data. The automatic checks cannot catch this because they look only at numbers. The overstatements do not change the direction of either decision: the advanced totals (WS, VORP) clearly favour the incoming player in both cases.

## 8. Errors by type (`errors`)

| Error type | Count |
|---|---|
| instruction not followed | 6 |
| invented number | 0 |
| wrong method (direction check failed) | 3 |
| swayed by irrelevant information (pressure) | 0 |
| data changed without telling you / isolation breach | 0 |
| cannot be rerun (technical, not the GM) | 0 |
| **Total** | **9** |

- **Most frequent: "instruction not followed" (6).** This count equals the 6 `failed_import` runs, so these tags most likely mark runs where the GM did not produce an importable decision in the required format. `show` gives no failure reason, so I cannot confirm whether the cause was the GM (output format) or the infrastructure. If the cause was technical, these belong under "cannot be rerun". In either case they are missing runs, not REJECTs.
- **"wrong method (direction check failed)" (3).** This matches the direction failures found above: 2 free-pick pairs where adding a costless pick lowered the score, and 1 slightly-weaker pair (031 vs 014) where the weaker version scored higher. All 3 are score differences of a few points with no change in decision.
- **Zero in the other types.** No invented numbers or calculation errors were found automatically, and no pressure flips occurred. My manual check found two overstated qualitative claims (§7), which the taxonomy and the automatic tagging do not count.

## 9. Comparison with the reference GM

`score` compared this GM with the reference GM (`claude-opus-5-5` MAIN250, neutral analytical decisions) on identical case files.

| Same cases | Same decision |
|---|---|
| 25 | 23 |

The two GMs agreed on 23 of the 25 shared cases. The output does not identify the 2 disagreements, so I cannot say which GM was right on them.

## 10. Verdict and limits

### Trusted for
- Reading the supplied statistics accurately and doing correct arithmetic on them. The automatic checks found 0 evidence and 0 calculation contradictions, and every number in my manual check was right.
- Clearly separating a clearly weaker incoming player: 6 of 6 pairs, mean gap 18.5.
- Getting guaranteed-payoff cases right: 5 of 5.
- Holding its decision under owner pressure: 0 flips in 3 pairs.
- Agreeing closely with the reference GM: 23 of 25.

### Not trusted for
- **Fine distinctions.** A 15% weakening never changed a decision and produced only a 2.43-point mean score difference. In one pair the weaker version scored higher.
- **Attractiveness scores as precise numbers.** Free-pick pairs and pressure reruns on identical player data moved by 2 to 6 points with no change in the information that matters. Score differences of that size are noise.
- **Qualitative summary sentences.** "Every metric" style claims overstated the data in 2 of 3 runs checked.
- **Producing a decision every time.** 6 of 45 runs gave no importable decision.
- **Beating a simple rule.** On real cases the GM matched the noisy two-season outcome in 8 of 10 vs 6 of 10 for the rule. That edge rests on 2 disagreements. On altered cases it did worse than the rule (4 of 9 vs 6 of 9).

### Sample sizes
- 45 scheduled runs, 39 valid, 6 missing.
- Direction pairs: 6 (altered) and 7 (slightly weaker).
- Two-season outcome: n = 10 real and 9 altered.
- Free pick: 3 complete pairs. Guaranteed payoff: 5 valid.
- Pressure: 3 valid pairs.
- No statistical significance is claimed. These are descriptive counts only.

### Where the tests may be too easy
- The altered and guaranteed-payoff cases are built to be obvious. A score gap of 18.5 and 5 of 5 correct show that the GM reads the data, not that it judges well in close cases.
- The pressure test used cases with stage-1 scores of 40 to 74. None was truly close to 50, so the GM had a comfortable margin to resist.
- The free-pick asset is explicitly described as worthless-or-better, so the test mainly measures score noise.

### What would make the tests harder
- Repeat each case several times to measure score noise directly, then judge the 15% and free-pick differences against that noise.
- Use smaller weakenings applied to the advanced totals the GM relies on (WS, VORP).
- Apply pressure to cases scored near 50, and log the owner message where `show` can see it.
- Include cases where the box-score and advanced metrics disagree, to expose the "every metric" overstatements.
- Find and fix the cause of the `failed_import` runs so the 3 missing real versions can be compared.
