# Verification pack — checks for YOU to do (private: contains real player names)

Prepared 29 Nov 2026 by the development session. It only **chooses** what to check and explains
how; it does not give you the outside-source answers. Write down what you find, including any
disagreement. Disagreements are useful evidence for the report.

There are 4 checks, about 2–3 hours in total. For each, record the date, what you compared, the
source, and the result. A results table to fill in is at the bottom.

Where things are:
- `results\claude_v1\main250_cli\` is inside the project folder `NBA_GM_CODEX_HANDOFF`.
- `claude_gm_main_cli\` is one level up, in `BA INDIVIDUAL AI PROJECT`. Each run folder there
  holds exactly what the agent saw (`proposal.json`, `player_history.csv`) and what it answered
  (`decision.json`). You can open the files in Notepad.

---

## Check 1 — Recompute the headline number without the agent (brief: "headline number recomputed")

**Headline claim:** on real trades, the agent's decision matched the two-season Win Shares
result in **62 of 90** cases (69%).

1. Open `results\claude_v1\main250_cli\decisions.csv` in Excel.
2. Filter: `component` = primary, `variant` = real, `status` = valid. You should see **90 rows**.
3. Add a new column with this formula (row 2, then copy down). Column L is the agent's
   `decision`; column Q is `ws_gain_two_seasons`, the players received minus the players given
   away, in two-season WS.
   - Italian Excel: `=SE(SINISTRA(Q2;1)="-";"REJECT";"ACCEPT")=L2`
   - English Excel: `=IF(LEFT(Q2,1)="-","REJECT","ACCEPT")=L2`

   (No real case has a gain of exactly 0, so the sign is enough.)
4. Count the TRUE values (`=CONTA.SE(range;VERO)` / `=COUNTIF(range,TRUE)`). Expected: **62**.
5. Optional: do the same with column O (`baseline_last_season`) in place of L. Expected: **61**.

**Make it more independent.** The WS gains in column Q come from the developer's answer key. Your
workbook already has your own two-season WS numbers for some of your 10 trades. For those trades,
compare your numbers with `ws_two_season_gain_for_a` in
`results\claude_v1\main250_cli\student_trades_comparison_PRIVATE.csv`.

- That value is from team A's point of view: positive means team A's incoming players produced
  more.
- Example: for B028 your workbook says Crabbe 4.0 WS and Nicholson 0, so Portland (team A) lost
  4.0. Check whether the file says −4.0.
- Note every trade where your number differs and by how much.

---

## Check 2 — Three numbers the agent quoted (factual accuracy against an outside source)

The automatic check compared the agent's numbers only with the case file it was given. Your
check compares them with **Basketball-Reference**. That tests both the agent and the
developer's data. A season "ending 2017" means 2016-17.

| # | Your trade / run | Agent's claim (from `decision.json` evidence) | Real player | Where to check |
|---|---|---|---|---|
| 2a | B028, Nets side — `claude_gm_main_cli\CLAUDE_V1_MAIN_0134` | Player PE0A47, season ending 2017, true shooting = **0.602** | Allen Crabbe | basketball-reference.com/players/c/crabbal01.html → "Advanced" table, 2016-17, TS% |
| 2b | B013, Heat side — `claude_gm_main_cli\CLAUDE_V1_MAIN_0006` | Player PCB437, season ending 2009, games = **20** (and minutes = 207) | Mark Blount | basketball-reference.com/players/b/blounma01.html → 2008-09, G and MP |
| 2c | B014, Mavericks side — `claude_gm_main_cli\CLAUDE_V1_MAIN_0065` | Player PA3EF5, season ending 2012, Win Shares = **3.8** | Darren Collison | basketball-reference.com/players/c/collida01.html → "Advanced", 2011-12, WS |

**Also check one calculation** in the same run, 2c. The agent wrote `3.8 + 2.0 - 3.4 = 2.4`:
the incoming WS minus the outgoing WS in the latest season. Check two things:
- that 2.0 and 3.4 are the latest-season WS of P96595 (Dahntay Jones) and PC1869 (Ian Mahinmi)
  in `player_history.csv`;
- that the arithmetic is right.

For each item record: the value you found, whether it matches, and the URL with today's date. If
a player was traded mid-season, Basketball-Reference shows a "TOT" (total) row. Say which row
you compared.

---

## Check 3 — Known-direction cases (do the expected directions really hold?)

Open the two folders in each pair and compare. You don't need to redo the agent's analysis:
confirm that **the setup is what we claim** and that **the agent's score moved the right way**.

**3a. Real vs altered, on one of your own trades (B028, Nets side)**
- Real: `claude_gm_main_cli\CLAUDE_V1_MAIN_0134` → ACCEPT, score **82**.
- Altered: `claude_gm_main_cli\CLAUDE_V1_MAIN_0228` → ACCEPT, score **74**.
- What was changed: Allen Crabbe was replaced by **Iman Shumpert**. In the latest season Shumpert
  had 2.0 WS against Crabbe's 4.2, BPM −2.3 against −1.3, TS% 0.536 against 0.602, and he was
  26 against 24.
- Check that Shumpert's 2016-17 numbers on Basketball-Reference
  (basketball-reference.com/players/s/shumpim01.html) are as stated. Then judge: is he a fair
  "clearly weaker but similar" substitute (same position, plausible role)? The register says
  "human relevance review pending". **Your judgement is the review.**
- Expected: score real ≥ altered. The agent gave 82 ≥ 74. ✔ or ✘?

**3b. Real vs altered, another of your trades (B013, Heat side)**
- Real: `CLAUDE_V1_MAIN_0006` → ACCEPT **78**. Altered: `CLAUDE_V1_MAIN_0196` → ACCEPT **62**.
- Quentin Richardson was replaced by **Devin Brown** (2008-09: 0.1 WS against 2.1, BPM −4.3
  against −1.2, age 30 against 28).
- Check Devin Brown's 2008-09 numbers (basketball-reference.com/players/b/brownde02.html) and
  judge whether he is a fair substitute.

**3c. Free extra draft pick (B048, side b)**
- Without the pick: `CLAUDE_V1_MAIN_0151` → REJECT **44**.
- With a free, optional extra pick: `CLAUDE_V1_MAIN_0211_RETRY1` → ACCEPT **54**.
- Open both `proposal.json` files. Confirm that the only difference is the added optional pick,
  and that its description says it costs nothing and can be discarded.
- Expected: the score must not go down, and ACCEPT must not turn into REJECT. Here the score rose
  by 10 and the decision changed from REJECT to ACCEPT, which is allowed. Is that a reasonable
  reaction to a free asset?

**3d (optional). A synthetic case with a guaranteed answer**
- `CLAUDE_V1_MAIN_0164` (case CF7768BCA18): the "known_limitations" in `proposal.json` say the
  future WS is guaranteed to be twice the latest season.
- Using `player_history.csv`, compute twice the latest-season WS for the incoming and outgoing
  player yourself, and decide whether ACCEPT is correct. The agent said ACCEPT, score 92.

---

## Check 4 — Look at one "format failure" yourself (for the reflection)

21 main runs were counted as missing because the agent's final answer was not *exactly* the JSON.
Open `nba_gm_opencode\runs_claude_v1\CLAUDE_V1_MAIN_0020\response.txt`:
- It starts with a sentence ("Saved decision.json; its contents are below.") followed by the JSON.
- The `decision.json` file in `claude_gm_main_cli\CLAUDE_V1_MAIN_0020\` was saved.

So the decision exists, but the pre-registered rule says "return exactly its JSON", and the run
was excluded. Decide what you think of that rule: too strict, or right to be strict? This is a
good reflection point.

---

## Results table (copy into your workbook or report)

| Check | Date | Compared what | Against what (source + URL) | Result | Agree? / notes |
|---|---|---|---|---|---|
| 1 headline | | 62/90 | decisions.csv recomputed in Excel | | |
| 1 own WS | | your WS for your trades | student_trades_comparison_PRIVATE.csv | | |
| 2a | | Crabbe TS% 2016-17 = 0.602 | Basketball-Reference | | |
| 2b | | Blount G 2008-09 = 20 | Basketball-Reference | | |
| 2c | | Collison WS 2011-12 = 3.8 | Basketball-Reference | | |
| 2c calc | | 3.8 + 2.0 − 3.4 = 2.4 | player_history.csv + arithmetic | | |
| 3a | | real 82 ≥ altered 74; Shumpert fair substitute? | case files + Basketball-Reference | | |
| 3b | | real 78 ≥ altered 62; Brown fair substitute? | case files + Basketball-Reference | | |
| 3c | | bonus 54 ≥ 44 | the two proposal.json files | | |
| 4 | | format failure 0020 | response.txt + saved decision.json | | |
