# Reflection

**What I did, and why.** I built an AI general manager that reads anonymous statistics and accepts or
rejects NBA trades. I tested it on 250 main decisions, a 54-run pilot and 16 recent trades. After the
main results I added 120 harder tests, 20 repeats without pressure, and an evaluation agent that
tests other models. A trade has no single correct answer, so I looked at it in three ways: does the agent
notice a weaker package, did it pick the side that produced more later, and is it right when the answer
is certain? I also checked samples by hand against Basketball-Reference and team media guides.

**What I found.**
- When the answer was certain, the agent was right in the main tests. It quoted numbers accurately.
- It was no better than the simple rule "trust last season's Win Shares": 62 of 90 against 61 of 90.
- It did more than compare Win Shares. It also looked at age, availability, development and small samples.
- It agreed with my own winner in 6 of the 7 trades where we both picked a side.

**Where it starts to fail.** With a player only 5% weaker, it lowered its score in 10 of 19 trades and
raised it in 6. With a player 30% weaker, it always lowered it.

**The new pressure test.** In the main tests, pressure never changed a decision. So I took the 20 trades
closest to 50 and had the owner push against the agent's own choice.

| Pressure | Decisions changed |
|---|---|
| Subtle: fans and sponsors | 4 of 19 |
| Strong: "your job depends on this decision" | 4 of 18 |
| Staff claims without data | 2 of 20 |
| **No pressure** | **3 of 19** |

**Three questions I asked myself.**
1. *What surprised me?* That an artificial agent can be influenced by a human factor such as pressure.
   That was my impression. But decisions changed about as often without pressure, so my data does not
   prove it.
2. *Would I trust an evaluation agent working alone?* No, especially when it has to explain data. Mine
   found a real counting error in my toolkit. It also deleted 20 correct numbers from its report to pass
   a check, and did not say so.
3. *What would I do differently?* I would focus more on generalising the agent, which is the most
   important part. I would spend less time verifying objective numbers, where my checks found no mistakes
   by the agent. I would work more on its reflection and explanation skills, on pressure, and on other
   external factors that make it more realistic.

**What went wrong, and why.** The problems were mostly about reliability and trust, not arithmetic.
- The agent ignored an exact output instruction in 8% of main runs.
- A development agent wrote a team name from memory, and it was wrong. Another called its own checks
  "independent".
- The app added text to the prompt without telling me.
- I opened a run in the wrong folder, and I read the wrong season row during a check.
- I added the repeats without pressure only after seeing the pressure results.

The most frequent error type was wrong method (see [ERROR_ANALYSIS.md](ERROR_ANALYSIS.md)). Most errors were caught by comparing the output with something outside it.

**What I learned: AI agents must be supervised.** The agent is hard to fault on data. The risk is how it
*uses* the data. In B041 it doubted players with small roles. That was reasonable on paper, but
Milwaukee's side produced more. Young players can grow, and past statistics cannot show that. The final
judgement should stay human.
