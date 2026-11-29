# Data guide

## Scope
This is the complete set of 22 CSV tables in the pinned third-party Basketball-Reference collection, not every statistic ever recorded by the NBA. Raw files are unchanged. They include historical NBA, BAA and some ABA records. The merged completed-season table includes NBA and BAA only, through season_end 2026. ABA rows remain in raw files. Most player-season tables are regular-season statistics; they are not possession-level logs or playoff player totals. The file named Player Play By Play contains season-level summaries, not individual events.

No salary/contract data, detailed injury diagnoses, psychological traits, future forecasts, full player-tracking data, or every defensive matchup measure is supplied. Games played is availability observed in that season, not a diagnosis or forecast of injury risk. Missing historical statistics remain blank. Their introduction dates differ. League history is not complete for every metric. Awards and other auxiliary tables may end earlier than the main statistics; see source_manifest.json.

## Seasons
season=2026 means 2025-26. The 2026-27 rows (season=2027) are incomplete in this November 2026 snapshot and are kept in a separate clearly labelled prepared file. They are not mixed with completed seasons. The GM workspace currently uses the three completed seasons 2023-24, 2024-25 and 2025-26. Its hypothetical decision is after 2025-26, before the 2026 draft. No 2026 draft selections are exposed there. Ages use the source season age label, not an exact birthday age at the decision date.

## Merged rows
One row per player_id + season + league. For a multi-team player, use the source combined row (2TM, 3TM, TOT, etc.) once, not together with individual team rows. Team codes on a combined row are not actual franchises. all_player_team_stints.csv contains team-specific rows without combined rows; summing that file requires care because rate statistics cannot be summed. A team-season affiliation is not a verified current roster. Choose a dated roster or explicitly assign synthetic rosters for the experiment.

The merge anchor is Player Totals. Each of eight season-level input tables is unique on season + lg + player_id + team; joins are exact, one-to-one, and preserve the chosen anchor rows. Metadata columns are season, lg, player, player_id, age, team, pos. record_scope describes combined/single-team rows. source_line_totals points to the physical CSV line in Player Totals.csv (header is line 1).

Prefixes retain each source's fields without name collisions: totals__, per_game__, advanced__, per36__, per100__, shooting__, play_by_play__, season_info__. Thus totals__pts is total points; per_game__pts_per_game is points per game. Some common measures appear in multiple sources; use the prefix in reports. Per-36 and per-100 measures are rates; do not sum them across players/seasons as totals. WS is additive in the declared scoring model, but BPM, PER and WS/48 are rates and are not additive asset values.

## Units and missing data
Conventional shooting percentages such as totals__fg_percent, totals__x3p_percent and advanced__ts_percent are stored as fractions (0.38 = 38%). advanced__usg_percent, ast_percent and tov_percent use percentage points (20 = 20%). Some specialist percentages have different source conventions; inspect and document the raw range before using them. Do not assume every field containing percent shares a scale. Minutes are minutes. Blank means source NA or unavailable, not zero. Preserve zero and negative values where present. Do not infer recent roster, injury, contract or draft ownership from a player's statistics.

## Not flattened into the player table
Awards, All-Star selections, career biography, drafts and team statistics remain separate relational tables in datasets/raw. Award tables can have several records per player-season. Player Career Info includes career-ending fields and later honours; do not use those as historical pre-decision features. Draft selections after an experiment's decision date must remain hidden. Raw files include later seasons than some experiment cutoffs; do not give the entire archive to an agent used in a historical forecast experiment.

## Experiment and evidence
Team profiles and owner messages are fictional researcher-controlled inputs. Drafts labelled DRAFT and files labelled TEMPLATE contain no approved roster, trade or model output. The pilot intentionally omits real salary-cap legality and contracts. If those become part of the decision, obtain dated contract data and the applicable rules first. For equivalent wording, asset order and added-free-pick tests, state the invariance or monotonicity assumptions before running. Owner-pressure changes are descriptive behaviour unless they also violate a declared objective or constraint. A favourable trade opinion is not an objective truth label.

## Provenance
Source: https://github.com/sumitrodatta/bball-reference-datasets . Original data credited to Basketball-Reference. source_manifest.json records exact commit, download URLs, byte counts, SHA256 hashes, per-table row counts, schemas and coverage. data_validation.json records merge checks. This is a downloaded snapshot rather than an official live NBA feed. Verify a selection of important inputs against original Basketball-Reference/NBA pages before the final project.
