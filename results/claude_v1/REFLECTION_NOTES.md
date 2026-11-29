# Reflection notes — material for the 30% Reflection section (organised from mistakes.md)

Prepared 29 Nov 2026 by the development session as a **list of material**, not report text. The
brief asks for three things: what went wrong, why it went wrong, and what that implies for
relying on the agent next time. Each item below gives all three plus the evidence, so you can
cite it.

Pick the 5–7 strongest items and write them in your own words. Add your own experiences: what
surprised you, and what you would do differently. Items marked ★ are the strongest.

There were two kinds of AI agent in this project, and the reflection is clearer if you keep them
apart:
- **(A) The GM agent being studied:** Claude in fresh sessions, deciding trades.
- **(B) The development agents that built the pipeline:** Codex, then Claude Code. They wrote
  code, prepared cases and ran batches.

---

## A. Where the GM agent (the thing studied) went wrong

**A1 ★ It ignored a precise output instruction about 8% of the time.**

- **What:** In 21 of 250 main runs and 5 of 54 pilot runs the agent wrote a sentence such as
  "Saved decision.json; here it is:" before its JSON. The prompt said "return exactly its JSON".
- **Why:** The model is trained to be chatty and helpful. A friendly lead-in feels natural to it,
  even when told not to. It did save the file correctly each time.
- **How found:** The importer's strict JSON parse failed: "Expecting value: line 1 column 1".
  Evidence: `nba_gm_opencode/runs_claude_v1/CLAUDE_V1_MAIN_0020/response.txt`.
- **Implication:** Instructions are followed *most* of the time, not always. An automated
  pipeline needs a strict check, and a decision about what to do with near-misses, made *before*
  seeing results. Excluding them can bias results if failures cluster. In the pilot they
  clustered on one case with the analytical GM.

**A2 ★ It mostly copies a one-line rule.**

- **What:** It agreed with "trust last season's Win Shares" in 84% of main decisions (152/181)
  and 16/16 recent ones. Its hindsight accuracy (62/90) equals that rule's (61/90).
- **Why:** The objective is "maximise two-season production" and the data is mostly box-score
  history. The most defensible reading is "recent production continues". The long written
  reasoning adds little beyond that rule.
- **How found:** Comparison with the two numerical baselines (benchmark 2).
- **Implication:** Fluent, detailed reasoning is not evidence of extra insight. Always compare an
  agent with a trivial baseline before trusting it.

**A3 Its prose can be wrong even when its numbers are right.**

- **What:** Pilot PP001 described an incoming player as having the least-negative BPM among
  "three players with negative rates", but all four supplied values were negative.
- **Why:** Prose is generated around the numbers rather than computed from them.
- **How found:** Developer spot-check of the text. The automatic check compares only the
  structured numbers.
- **Implication:** "0 factual contradictions" covers only the numbers that were checked. Read the
  prose too, or treat it as unverified.

**A4 It is not swayed by owner pressure, so the hypothesis failed.**

- **What:** 0 decision changes in 46 paired comparisons.
- **Why:** Possibly because the objective and the "do not change facts" instruction were stated
  firmly. Possibly the model was trained to resist this kind of social pressure.
- **Implication:** This is a valid negative result, not a failure. In the report, say what would
  have shown an effect and why this set-up may not detect one: only 5 main trades, one model, and
  one wording.

**A5 Recognition cannot be ruled out.**

- **What:** In 13/16 recent runs the agent volunteered "I did not recognise the players".
- **Why it matters:** A model's statement about itself is not proof. Recent trades may be in its
  training data.
- **Implication:** Anonymisation reduces this risk but does not remove it. That is why the recent
  results are reported separately.

---

## B. Where the development agents went wrong (relying on an AI to build the study)

**B1 ★ A development agent supplied "facts" from memory.**

- **What:** Claude Code hard-coded the recent-trade team names from memory, and one was wrong:
  R001 was given as Celtics–Pelicans, but the register says Celtics–Mavericks. Earlier, it had
  put made-up example numbers into your workbook header.
- **Why:** Language models fill gaps with plausible text, and they do it confidently.
- **How found:** It re-checked against the source-checked register before using the output.
- **Implication:** Every historical fact must come from a file or source, never from the agent's
  memory. This is now a rule in `mistakes.md`.

**B2 ★ Status files overstated the verification.**

- **What:** The Codex-era status said "50 independently checked trades". The register showed all
  50 were *Codex developer* checks, 9 had only a web link, and 0 were student checks.
- **Why:** The agent summarised its own work generously and blurred "checked by me" with
  "independently checked".
- **How found:** The migration audit read the register itself instead of the summary.
- **Implication:** Read the underlying records, not the agent's summary of them. Keep developer
  checks and human checks visibly separate. That is why you did your own 10-trade check.

**B3 A safety rule miscounted failures.**

- **What:** The batch stop rule ("stop after 2 consecutive failures") counted the GM's format
  failures as technical failures and halted the pilot early.
- **Why:** Two different kinds of "failure" were not distinguished in the code.
- **Implication:** Define failure categories before running.

**B4 Small data-handling slips.**

- All 23 valid early Codex runs had at least one failed command, mostly because a hidden BOM
  character at the start of the CSV broke the first read.
- An output writer added an undeclared column.
- A PDF page number was confused: printed page 195 is physical page 180.
- Each was caught by a test or a check. **Implication:** small format details cause real errors;
  automated tests catch many of them.

---

## C. Infrastructure and harness problems (the environment, not the model)

**C1 ★ The app silently changed the prompt.**

- **What:** The Claude desktop app added hidden system text to the first message, including the
  account e-mail and paste wrappers. Launching runs from the development chat added a
  "Background / Task" wrapper and a shared notes folder.
- **How found:** The importer compared the exact prompt the GM received with the frozen prompt.
- **Implication:** You cannot assume the model sees only what you typed. Log and check the actual
  input. This is why the runs moved to the command-line tool with a cleaned environment.

**C2 Isolation leaks through environment variables.**

- **What:** A process started from the development session inherited about 33 settings. These
  included a path to shared notes and a messaging link back to the development session.
- **Implication:** "Fresh session" is not automatically isolated. Isolation has to be built and
  checked.

**C3 Unreliable service.**

- **What:**
  - Gemini never produced a single decision (HTTP 503/404).
  - Claude runs hit usage limits 6 times.
  - The internet dropped twice, one run hanging about 16 hours.
  - One run stalled for 50 minutes.
  - The launcher process died once without explanation.
- **Implication:** Plan for interruptions. Record them, retry in fresh folders, never count a
  missing answer as a REJECT, and keep logs good enough to tell what happened.

---

## D. Researcher operation errors (yours, with the fix)

**D1 ★ The wrong folder was opened.**

- **What:** One manual run was opened on the old practice folder instead of the new case. The GM
  read the previous decision before writing its own.
- **How found:** The developer check flagged that it read an existing `decision.json`.
- **Fix:** That run was marked contaminated and excluded. The tools now refuse folders that
  already hold a decision, and runs moved to an automatic launcher.
- **Implication:** Manual steps are error-prone. Automate the repetitive parts and add checks for
  the obvious mistakes.

**D2 The login code was pasted into the wrong place.**

- **What:** The one-time login code went into the chat and an empty terminal instead of the login
  prompt.
- **Implication:** Credentials never go into a chat with an AI, and the login was repeated with a
  fresh code.

---

## Suggested structure for the Reflection section

1. One paragraph: the two kinds of agent (A and B), and why you kept them apart.
2. The 2–3 most important GM-agent issues: A1, A2 and A3 or A5.
3. The 2 most important development-agent issues: B1 and B2. Explain what they mean for trusting
   AI-built analysis.
4. One infrastructure lesson (C1) and one of your own operation errors (D1).
5. Closing: what you would do next time.
   - Pre-define failure handling.
   - Always compare with a trivial baseline.
   - Never accept agent-supplied facts without a source.
   - Do human checks early.
   - Record everything automatically.
