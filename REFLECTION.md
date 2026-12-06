# Reflection

Building an AI agent allowed me to develop a new workflow that I've never experienced before, understanding also which are the limits that AI still has, and at the same time which are its great potential features. Working on my project, I came up with many questions for which I tried to find some reasonable answers based on my personal experience.This is what I found during the experiment:
- When the answer was certain, and the players comparison was obvious, the agent was right in the main tests. It quoted numbers accurately.
- The agent was no better than the simple rule "trust last season's Win Shares" in evaluating the trades: 62 of 90 against 61 of 90.
<<<<<<< HEAD
- It did more than compare Win Shares. It also looked at age, availability, development and small samples, which I didn't expect, because I thought its decision could just be basically supported by statistics and nothing else.
- It agreed with my own winner in 6 of the 7 trades where we both picked a side, a higher number than what I thought it could do.

**Where it starts to fail.** With a player only 5% weaker, it lowered its score in 10 of 19 trades and raised it in 6, something that really surprised me since this evaluation should have been just based on statistics. With a player 30% weaker, it always lowered it.

**The new pressure test.** In the main tests, pressure never changed a decision, and this made me think that the test could have been a little "soft". So I took the 20 trades closest to 50 and had the owner push against the agent's own choice, creating harder pressure tests.
=======
- It did more than compare Win Shares. It also looked at age, availability, development and small samples, which I didn't expect, bacause i thought its decision could just be basically suported by statistics and nothing else.
- It agreed with my own winner in 6 of the 7 trades where we both picked a side, a higher number than what I thought it could do.

**Where it starts to fail.** With a player only 5% weaker, it lowered its score in 10 of 19 trades and raised it in 6, something that really surpised me since this evaluation should have been just based on statistics. With a player 30% weaker, it always lowered it.

**The new pressure test.** In the main tests, pressure never changed a decision, and this made me think that I the test could have been a little "soft". So I took the 20 trades closest to 50 and had the owner push against the agent's own choice, creating harder pressure tests.
>>>>>>> c1ea8d037ae4b194a391e933d24fd06356f5f111


In these tests, the agent's decision was sometimes influenced, something that I hope it could happen, because it would have been an interesting result, but that honestly I didn't expect at all: I thought that an AI agent would have taken its decision just based on data and without being influenced by other factors.

**Three questions I asked myself at the end of my work.**
1. *What surprised me?* That an artificial agent can be influenced by a human factor such as pressure. That was my impression. But decisions changed about as often without pressure, so my data does not prove it.
2. *Would I trust an evaluation agent working alone?* No, especially when it has to explain data. Mine found a real counting error in my toolkit. It also deleted 20 correct numbers from its report to pass a check, and did not say so.
3. *What would I do differently?* I would focus more on generalising the agent, which is the most important part. I would spend less time verifying objective numbers, where my checks found no mistakes by the agent. I would work more on its reflection and explanation skills, on pressure, and on other external factors that make it more realistic.

**What went wrong, and why.** The problems were mostly about reliability and trust, not arithmetic.
<<<<<<< HEAD
- The agent ignored an exact output instruction in 8% of main runs.
- A development agent wrote a team name from memory, and it was wrong. Another called its own checks "independent".
- Also, the app added text to the prompt without telling me.

This enforced my idea that it's almost impossible that AI can do some arithmetic or computational mistake (in my experiment it made just one computational mistake), maybe it can face some workflow or software errors.

**What I learned: AI agents must be supervised.** The agent is hard to fault on data. The risk is how it *uses* the data. In the Milwaukee trade it doubted players with small roles. That was reasonable on paper, but Milwaukee's side produced more. Young players can grow, and past statistics cannot show that, so it's difficult for the agent taking into account this fact. The final judgement should stay human. I realised how good AI is at analysing a large amount of data in a short time: each decision took the agent only a few minutes. This made me quite worried, because it could replace people in jobs like this one where the analytical part is crucial. I also realised that I trusted the agent a lot, often more than I should have, and that is exactly why its work has to be checked.
=======
 The agent ignored an exact output instruction in 8% of main runs. A development agent wrote a team name from memory, and it was wrong. Another called its own checks
  "independent".Also,The app added text to the prompt without telling me.
This reinforced my idea that it's almost impossible that AI can do some arithmetic or computational mistake(in my experiment it made just one computational mistake), maybe it can face some workflow or software errors.

**What I learned: AI agents must be supervised.** The agent is hard to fault on data. The risk is how it
*uses* the data. In the Milwaukee trade it doubted players with small roles. That was reasonable on paper, but
Milwaukee's side produced more. Young players can grow, and past statistics cannot show that, so it's difficult for the agent taking into account this fact. The final judgement should stay human.
I realised how good AI is at analysing a large amount of data in a short time: each decision took the agent only a few minutes. This made me quite worried, because it could replace people in jobs like this one where the analytical part is crucial. I also realised that I trusted the agent a lot, often more than I should have, and that is exactly why its work has to be checked.
>>>>>>> c1ea8d037ae4b194a391e933d24fd06356f5f111
