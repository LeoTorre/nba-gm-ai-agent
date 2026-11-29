# Reflection

> Structured on the course's reflection guidance: the brief ("what went wrong, why, and what that
> implies for relying on the agent next time"), the professor's email ("what you did, how, why,
> and how you connect the dots") and the error-type taxonomy in the "Knowledge for Agents" slides.

**What I did, and why.** I built an AI general manager that judges NBA trades from anonymous
statistics. I tested it on 250 controlled decisions, a 54-run pilot and 16 recent trades, each in
a fresh, isolated Claude session with everything logged.

A trade has no single "correct" answer, it may depend on many factors so I followed some defined benchmarks and used three
lenses:
- **Real vs weakened trades:** does the agent notice when value of the trade package drops?
- **Hindsight:** did it pick the side that produced more over the next two seasons?
- **Known-direction cases:** a free extra pick, and guaranteed payoffs.

Owner pressure was the experimental factor. I then checked its work against simple rules, against
what happened later, and by hand against Basketball-Reference stats, and team media guides.

**What I found.**
- The agent was right on every case where the direction was certain.
- It quoted numbers accurately.
- Owner pressure never changed a decision.
- It agreed with the simple rule "trust last season's Win Shares" 84% of the time, and on
  hindsight it was about as accurate as that rule.

**What surprised me.**
- **It often matched what really happened.** On about two-thirds of the real trades (62 of 90, 69%),
  its decision agreed with the side that actually produced more over the next two seasons.
- **It also matched my own judgement.** On the 10 trades I reviewed by hand, where it picked a
  side, it agreed with my winner in 6 of 7.
- **It did not look only at Win Shares and advanced statistics.** I expected it to compare those
  numbers mechanically. Instead it weighed factors I did not expect it to consider:
  - **Age and decline:** in B013 it favoured a 28-year-old over a 33-year-old whose output had
    fallen every season.
  - **Availability:** in B013 the older player's games had dropped from 82 to 20 and his minutes
    to 207.
  - **Trend and development:** in B014 it noted a 25-year-old whose minutes and WS had risen each
    year. It built a pessimistic scenario in which the trade would lose.
  - **Small samples and role size:** in B041 it doubted that players with few minutes could keep
    their per-minute output in bigger roles.

**What went wrong, and why.** The errors that mattered were mostly reliability and trust problems,
not bad arithmetic:
- **Format:** the GM ignored an exact output instruction in 8% of runs.
- **Facts from memory:** a development agent wrote a team name from memory and got it wrong.
- **Overstated summaries:** another development agent described its own checks as "independent".
- **The environment:** the app silently added text to the prompt.
- **My own mistakes:** I opened a run in the wrong folder, and I read the wrong season row during
  verification.

Tagged with the course's error types (see [ERROR_ANALYSIS.md](ERROR_ANALYSIS.md)), the most
frequent were **overclaiming** and **invented or unsupported facts**. Each was caught only by
comparing the output with something outside it: the exact prompt, a file, a website or a baseline.

**What I learned: AI agents must be supervised.** On the *data* side the agent is very hard to
fault:
- the automatic checks found no wrong number or calculation in 294 runs;
- every value I checked by hand on Basketball-Reference matched what the agent quoted.

The risk is in *how the data is used to reach an answer*. The agent can follow patterns that look
logical but do not match how basketball really works. B041 shows this:
- Its cautious reading of the small-sample, small-role players was reasonable on paper.
- But the trade went the other way: in hindsight Milwaukee's side produced more.
- Young players can grow into bigger roles, and statistics up to the trade date cannot show that.

So data extraction can be trusted far more than judgement. The evaluation of a trade still needs a
human check, by someone who knows the game.

**Connecting the dots.** AI output is fluent whether or not it is right, so trust must come from
structure:
- baselines before praise;
- sources, not memory;
- my own checks kept separate from the agent's;
- rules fixed before seeing results.

"Who won" also depends on the definition: my judgement, the WS proxy and the agent disagreed on
B016 and B054 for defensible reasons.

**Next time** I would start manual checks on day one. I would use an agent like this as a fast,
accurate reader of evidence, and keep the final judgement human.
