# NBA statistics and synthetic GM starter

1. NBA_FULL_DATASET.zip contains all 22 raw source CSVs, a merged historical table, a 2025-26 snapshot, separate incomplete 2026-27 totals, a dictionary, provenance and validation records.
2. NBA_GM_STARTER.zip contains an isolated gm_workspace with three completed seasons of data, draft team/persona/condition templates, empty trade/output templates, and a separate evaluator_workspace for your answer checks.
3. Read guides/BUILD_IN_CODEX.md. It gives a sequential workflow and copy-ready prompts for every phase.

Start the development chat inside gm_workspace. For experimental runs, copy only authorised case inputs into a new isolated folder and start a fresh chat. Do not open the full archive in a historical forecast experiment; it contains later/current partial records. Sibling folders are not access-control boundaries.

The main historical table contains 25,753 player-seasons, 5,105 NBA/BAA players and 180 columns through completed season 2025-26. The 2025-26 table has 582 players. These are snapshot counts, not a claim that every possible NBA statistic is available. Salaries/contracts, detailed injuries and tracking data are not part of this collection. Missing older statistics remain blank. Actual rosters require dated verification; season-team affiliations are not a current roster.

No GM decisions, trade quality labels or experimental results have been invented. Config files labelled DRAFT and tables labelled TEMPLATE must be finalised before running. The existing nba_gm_project folder from the earlier historical-forecast pilot is separate and is not used by this behavioural starter.
