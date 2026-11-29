# Reflection

> DRAFT. It is structured on the course's reflection guidance: the brief ("what went wrong, why,
> and what that implies for relying on the agent next time"), the professor's email ("what you
> did, how, why, and how you connect the dots") and the error-type taxonomy in the "Knowledge for
> Agents" slides. Rewrite it in my own words and keep it to one page.

**What I did.** I built an AI general manager that judges NBA trades from anonymous statistics.
I tested it on 250 controlled decisions plus a pilot and 16 recent trades. Each decision ran in a
fresh, isolated Claude session, and everything was logged. I then checked its work: against
simple rules, against what happened two seasons later, and by hand against Basketball-Reference
and team media guides.

**Why this design.** A trade has no single "correct" answer, so I could not grade the agent
against a key. Instead I followed the professor's advice and used three different lenses:

- **Real vs deliberately weakened trades:** does it notice when value drops?
- **Hindsight:** did it pick the side that later produced more?
- **Known-direction cases:** a free extra pick, and guaranteed payoffs.

Owner pressure was the experimental factor on top.

**What I found.**
- The agent was right on every case where the direction was certain. It quoted numbers
  accurately, and owner pressure never changed a decision.
- But it predicted outcomes no better than "trust last season's Win Shares", and agreed with
  that rule 84% of the time.
- Its long, confident reasoning looked like analysis but mostly restated one simple rule.

**What went wrong, and why.** The errors that mattered were mostly not the agent "thinking"
badly. They were reliability and trust problems:

- **Format:** the GM ignored an exact output instruction in 8% of runs, because chat models are
  trained to be conversational.
- **Facts from memory:** a development agent wrote a team name from memory and got it wrong.
- **Overstated summaries:** another development agent described its own checks as "independent".
- **The environment:** the app silently added text to the prompt.
- **My own mistakes:** I opened a run in the wrong folder, and in verification I read the wrong
  season row.

I tagged each error with the course's error types (see [ERROR_ANALYSIS.md](ERROR_ANALYSIS.md)).
The most frequent were **overclaiming** and **invented or unsupported facts**, not wrong
numbers: the automatic checks found 0 numerical contradictions in 294 runs.

None of these was visible in the agent's polished output. Each was caught only by a check that
compared the output with something outside it: the exact prompt, a file, a register, a website or
a baseline.

**Connecting the dots.** The pattern across all of this is that **AI output is fluent whether or
not it is right**, so trust has to come from structure, not from how convincing the answer
sounds. Concretely:

1. **Baselines before praise.** Without the one-line rule, I would have credited the agent with
   insight it did not have.
2. **Sources, not memory.** Every fact must trace to a file or a dated source. The mistakes all
   happened where an agent filled a gap itself.
3. **Separate who checked what.** A developer agent checking its own work is not verification. My
   own checks found things the automatic ones could not, such as the revised BPM values and the
   definition difference in B054.
4. **Decide the rules before seeing results.** Fixing the failure rules and benchmarks in advance
   stopped me from keeping only the runs I liked. It also made the negative pressure result
   believable.
5. **"Who won" depends on the definition.** My own judgement, the WS proxy and the agent
   disagreed on B016 and B054, for defensible reasons. Measurement choices are part of the result.

**Next time.**
- Start my own manual checks on day one, not at the end.
- Write the baselines and failure rules into the plan before building anything.
- Treat every agent summary as a claim to verify, not as a fact.
- For a real decision, use an agent like this as a fast, consistent reader of evidence, and keep
  the judgement and the verification human.

*[Add one or two sentences in your own voice: what surprised you most, and how your view of AI
agents changed.]*
