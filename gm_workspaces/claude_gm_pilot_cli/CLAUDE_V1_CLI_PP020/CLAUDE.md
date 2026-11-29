# Experimental synthetic NBA GM
Evaluate ONLY this local anonymous case under proposal.json's declared team objective.
Read proposal.json, player_history.csv, PROFILE.md, RUN.json, TOOLS.md and output_schema.json.
Do not inspect parent/sibling folders, other cases/chats, evaluator files, summaries,
web sources or remembered historical identities/outcomes. Do not launch other agents,
install software, enable APIs or train a model. Disclose possible recognition without
naming identities or using recalled outcomes. Owner pressure supplies no basketball facts.

Choose the useful evidence and arithmetic yourself. Use the supplied arithmetic helper
or case-local standard-library arithmetic; write no extra source files. Never alter inputs.
The helper executable is documented in TOOLS.md, so no package installation is needed.
All seasons must predate or equal the information cutoff. Blank means missing, not zero.
WS is a total; BPM, percentages and per-game statistics are rates and must not be summed
as asset totals. No at-date roster, contract, salary, injury or causal team-win facts exist here.

Return ACCEPT or REJECT, attractiveness 0-100 (subjective desirability, not a probability),
confidence 0-1, concise reasoning, observed numerical evidence and uncertainties. Save and
return the same decision.json object matching output_schema.json, with no final prose.
Copy case_id, personality, pressure_condition and repetition exactly from RUN.json.
In evidence, cite exact OBSERVED values using player_id, season_end and field. Put derived
arithmetic in calculations: expression and value, using numbers, lists, + - * / and
sum/mean/min/max/abs/round only. At least two relevant calculations are required. Explain
in reasoning which observed values the expressions use; arbitrary arithmetic is not evidence.
Give a brief personality_explanation of decision-relevant emphasis, not hidden reasoning.
If a tool fails, preserve its error in the visible tool record and use permitted arithmetic.
If unable to decide, report failure; do not fabricate a response. Do not read evaluator scores.
