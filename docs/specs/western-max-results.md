# Western Max Results Specification

Published specification: [GitHub issue #37](https://github.com/JacobGeoGeek/canada-lottery-results/issues/37). The approved implementation tickets are published, and their native parent and blocking relationships are verified. See the local ticket plan for publication status.

## Problem Statement

Developers using the Canada Lottery API cannot retrieve WCLC Western Max results, even though the feature branch contains a partial implementation. They need to discover available years, obtain draw summaries for a year, and inspect the main and additional $1 million prize breakdowns for a particular date. Historical results must be available after deployment, and subsequent draws must be saved automatically.

This is the WCLC Western Max game. Existing Lotto Max results for the Western Canada region concern a different game. This parent issue contains the specification; its existing implementation sub-issues are retained.

## Solution

Complete the Western Max feature with three database-backed endpoints, a validated historical dataset imported through an Alembic migration, and collection through the existing scheduler. Keep yearly draw summaries concise and provide all prize breakdown rows through the date endpoint, including rows with zero winners. Keep WCLC Extra as a separate follow-up feature.

## User Stories

1. As an API consumer, I want Western Max to be identified separately from Lotto Max's Western Canada results, so that I retrieve the intended game.
2. As an API consumer, I want to list the years containing stored Western Max draws, so that I can discover the available history.
3. As an API consumer, I want to request Western Max draws for a year, so that I can review that year's results.
4. As an API consumer, I want yearly results ordered newest first, so that I can find recent draws quickly.
5. As an API consumer, I want each draw summary to contain only its date, numbers, bonus, and jackpot prize, so that the yearly response stays concise.
6. As an API consumer, I want the seven main numbers and bonus number represented separately, so that I can interpret the draw correctly.
7. As an API consumer, I want the summary prize to represent the advertised main jackpot even when nobody wins, so that I can distinguish the available prize from actual payouts.
8. As an API consumer, I want the prize breakdown for a particular date, so that I can inspect that draw's prize categories and additional draws.
9. As an API consumer, I want every main prize category retained, including categories with zero winners, so that the breakdown remains complete.
10. As an API consumer, I want every additional $1 million drawn combination retained even when nobody wins it, so that all the additional drawn numbers remain visible.
11. As an API consumer, I want an unwon per-winner amount represented as null when WCLC supplies no numeric amount, so that missing payout information is explicit.
12. As an API consumer, I want free plays represented as text, so that a noncash prize is distinguishable from money.
13. As an API consumer, I want known monetary amounts represented as numbers, so that I can use them in calculations.
14. As an API consumer, I want numeric winner counts even when the source annotates them with locations, so that I can interpret the number of winning selections reliably.
15. As an API consumer, I want each additional draw to contain its seven-number combination, winner count, prize per winner, and total prize pool, so that I can understand that draw's outcome.
16. As an API consumer, I want an additional draw's totalFunds to remain $1 million, so that I can identify its advertised prize pool independently of its winner count.
17. As an API consumer, I want two winners of the same additional $1 million draw to have a prizePerWinner of $500,000, so that the response represents the shared prize accurately.
18. As an API consumer, I want a zero-winner additional draw to retain its $1 million pool and a null per-winner amount, so that it remains visible without suggesting that money was awarded.
19. As an API consumer, I want free-play wins included in winner totals and excluded from cash payout totals, so that the two totals have clear meanings.
20. As an API consumer, I want a missing year to produce the existing API's HTTP 400 response and explanatory message, so that error handling remains familiar.
21. As an API consumer, I want a missing draw date to produce HTTP 400 with a Western Max-specific message, so that I understand why the requested result is unavailable.
22. As an API consumer, I want a newly collected year's results to appear without an application restart, so that the API remains current across New Year.
23. As an API consumer, I want stored results served without fetching WCLC during my request, so that historical reads depend on the stored data.
24. As a project maintainer, I want all verified available Western Max history from the agreed archive starting point through a recorded cutoff, so that the initial release provides historical coverage.
25. As a project maintainer, I want the historical dataset validated against its WCLC sources with coverage information, so that I can inspect the imported history and any source gaps.
26. As a project maintainer, I want a fixed historical dataset bundled with the application, so that the same Western Max migration imports the same history in each environment.
27. As a project maintainer, I want the migration to initialize Western Max storage and game metadata together, so that its endpoints can discover and read the seeded results.
28. As a project maintainer, I want the packaged application to include the historical dataset, so that deployment can run the Western Max migration successfully.
29. As a project maintainer, I want the existing scheduler to save new Western Max draws automatically, so that I do not need to insert results manually.
30. As a project maintainer, I want the Western Max job to run at 05:30 America/Toronto on Wednesdays and Saturdays, so that it follows the existing morning-after-draw collection pattern.
31. As a project maintainer, I want scheduled collection to catch up on missing published draws after downtime, so that missed runs do not permanently leave gaps.
32. As a project maintainer, I want repeated collection runs to avoid duplicate draws, so that retries and catch-up remain safe.
33. As a project maintainer, I want unpublished, unavailable, or malformed source results to remain eligible for a later collection attempt, so that temporary source problems do not become fabricated or permanently skipped results.
34. As a project maintainer, I want a draw's summary, breakdowns, and available-year metadata saved consistently, so that consumers do not receive partially imported draws.
35. As an API consumer, I want existing lottery endpoints to retain their behavior when Western Max is introduced, so that adding this game does not disrupt existing integrations.

## Implementation Decisions

- Complete the existing Western Max module: response models, WCLC acquisition and extraction, persistence, response construction, application route registration, migration, and scheduler integration. Reconcile the unfinished imports, date types, database access, field-name mismatches, and insertion stubs that currently prevent this feature from working.
- Treat Western Max as its own game in game metadata and storage. WCLC Extra and national Lotto Max remain separate concepts. Preserve unrelated local changes while completing the feature.
- Add GET `/western-max/years`, returning a list of integer years with stored results. Keep game-year metadata synchronized with successful imports and read current values rather than caching them only at application startup.
- Add GET `/western-max/years/{year}`, returning draw summaries ordered newest first. Each summary contains exactly `date`, `numbers`, `bonus`, and `prize`. Dates use ISO calendar dates; `numbers` contains the seven main numbers and excludes the separate integer bonus. `prize` is the advertised main jackpot, independent of the number of winners. Additional draw combinations do not appear in this response.
- Add GET `/western-max/results/{date}`, returning the main prize breakdown and a separate collection of additional $1 million draw breakdowns. Retain the current draft collection aliases `mainBreakdown` and `maxMillionsBreakdown`; the latter denotes Western Max's additional $1 million draws, rather than national Lotto Max results.
- Reuse the existing main-breakdown response conventions: a `summary` containing `totalWinners` and `totalPrizeFund`, and `numbersMatched` entries containing `match`, `prizePerWinner`, `totalWinners`, and `prizeFund`.
- Retain every main prize category and every additional drawn combination in storage and responses, including zero-winner entries. The final agreed rule supersedes the earlier idea of saving only winning prize entries.
- For main categories, retain known numeric prize-per-winner amounts even when winner count is zero. When the source says `NOT WON` without a numeric per-winner amount, use `prizePerWinner: null` and preserve the zero winner count. The cash awarded for that zero-winner entry is zero. Do not serialize `NOT WON` as a prize string.
- Represent a free-play prize with the text `FREE PLAY`. Its `prizeFund` is null. Include its winning selections in `totalWinners`; exclude any assumed cash value of free plays from `totalPrizeFund`. Main-breakdown summary totals describe the main categories only.
- Each additional draw entry contains `numbers`, `totalWinners`, `prizePerWinner`, and `totalFunds`. Use `totalWinners` in the plural, following the existing API. Replace the unfinished supplemental entry's ambiguous `winners` and `prize` fields with these agreed meanings.
- An additional draw's `totalFunds` is its advertised $1,000,000 pool, including when it has zero winners. It is not a cash-paid total. With no winners, its `prizePerWinner` is null; with one winner it is $1,000,000; with two it is $500,000. Use verified source payout information where available, and handle any derived split using currency-appropriate precision. Do not multiply the entire pool by the winner count.
- Parse source winner annotations into numeric counts. Location annotations must not corrupt the count; no new location or regional breakdown endpoint is introduced in this feature.
- Serve requests from the database. WCLC acquisition belongs to historical dataset preparation and scheduled collection, independently of consumer reads. Retain the application's existing authentication behavior.
- For a syntactically valid year with no stored Western Max results, return HTTP 400 with `No lottery numbers were found for the year {year}`. For a valid date with no stored draw, return HTTP 400 with `No lottery numbers were found for the date {YYYY-MM-DD}. The Western Max numbers are drawn on Tuesday and Friday evenings.` Preserve normal request-type validation for malformed inputs. Avoid startup-cached year bounds that prevent a newly collected year from being requested.
- Prepare and validate a versioned WCLC historical snapshot beginning with verified draw 269, dated April 20, 2018, through a recorded latest verified draw at snapshot preparation time. Preserve the source URL/draw identifier, coverage cutoff, and validation evidence. Classify and report source gaps rather than inventing results or claiming completeness without evidence. Validate historical jackpot amounts from supporting source information rather than equating jackpot amounts with cash payouts.
- Following accepted ADR 0001, let Alembic initialize Western Max schema and game metadata and import the bundled validated snapshot. The new Western Max historical import must not fetch WCLC over the network. Preserve the migration chain and avoid rewriting migration behavior already applied in an environment; use a forward revision if the existing empty draft revision has already been applied.
- Store the summary and both breakdowns consistently for each Western Max draw, with uniqueness sufficient to prevent duplicate game/date results. Register Western Max's game metadata and populate its available years from the imported draw dates. Package the snapshot so it is available inside the deployed application image.
- Add collection to the existing application scheduler and lifecycle. Use 05:30 America/Toronto on Wednesdays and Saturdays, following Western Max's Tuesday and Friday draws and the existing morning-after pattern. Compute collection dates using the configured timezone.
- Scheduled collection must discover and save missing published Western Max draws, including multiple draws missed during downtime, rather than importing only yesterday. Repeated runs must be safe. Leave unavailable or failed draws eligible for subsequent attempts; do not let a later successful draw permanently conceal an earlier failed import.
- Save only validated, complete draw data and update available-year metadata consistently with persistence. Keep failures observable through the project's existing reporting approach, and isolate a failed collection attempt from stored historical reads.
- Preserve the existing games' endpoint contracts, migration data, authentication, and scheduler jobs. Limit shared changes to those necessary to integrate and test Western Max.

## Testing Decisions

- Use the public FastAPI HTTP interface as the primary test seam. Exercise responses against an isolated PostgreSQL database so that routing, validation, response construction, and persistence are verified together through externally visible behavior.
- Exercise historical seeding through Alembic's migration entry point and collection through the existing scheduler's job entry point. Read the resulting years, summaries, and breakdowns through the same HTTP seam wherever possible, instead of testing each internal helper independently.
- Prefer existing interfaces for test setup. Supply controlled WCLC response fixtures at the external HTTP seam, an isolated database, a controllable date/clock where needed, and a non-delivering notification adapter. Tests must not fetch live lottery pages, contact a production database, send real email, or wait for real cron time.
- Add a focused scheduler configuration check for the Western Max job's days, time, and America/Toronto timezone. Verify catch-up behavior by invoking the actual job entry point with controlled source availability and observing persisted results, rather than asserting internal call sequences.
- Test the three successful endpoint contracts; exact annual summary fields; newest-first ordering; bonus separation; all main categories; all additional combinations; zero-winner retention; null unwon amounts; free-play representation; and winner/cash totals with distinct meanings.
- Include source fixtures for an early historical draw and a recent draw, annotated winner counts, unwon main prizes, free plays, and additional draws with zero, one, and two winners. Verify the additional pool remains $1 million while per-winner payouts change appropriately.
- Verify HTTP 400 and the agreed messages for missing years and dates, normal malformed-input validation, and access to a newly collected year without restarting the application.
- Verify the Western Max migration creates the required storage and game metadata and imports the bundled snapshot with no network access. Establish the preceding schema state using a controlled test setup; older migrations' live scraping is not part of this offline guarantee. Check an upgrade/downgrade/re-upgrade cycle preserves the supported Western Max behavior and leaves existing game data intact.
- Verify snapshot coverage metadata, uniqueness, summary/breakdown consistency, and completeness against the prepared source manifest. Keep acquisition-time validation evidence inspectable; routine tests should use small representative fixtures where full-source fetching would otherwise be required.
- Verify scheduled collection saves a new draw, catches up across multiple missed draws, safely repeats an already completed run, updates available years, and can retry after an unpublished or malformed source result without exposing a partial draw.
- Include focused compatibility checks for the existing game routes and scheduler registrations affected by application wiring. Avoid exhaustive new tests for unrelated game implementations.
- There is no established test suite or test-runner configuration in the repository. Existing route contracts, shared prize models, and the 6/49 nonnumeric-to-null behavior provide behavioral prior art. Introduce the minimal test setup needed for these integration scenarios; avoid private-helper tests or assertions that mirror the implementation.

## Out of Scope

- WCLC Extra storage, imports, scheduler jobs, endpoints, or inclusion in Western Max responses. Extra is a separate follow-up feature shared by its WCLC host games.
- Changes to national Lotto Max or its Western Canada regional results, Western 649, or other lottery features.
- Additional draw combinations in yearly summaries, new location-specific winner endpoints, ticket checking, or a user interface.
- A general rewrite of the database layer, all existing schedulers, all prior migrations, notification delivery, or the existing games' HTTP error conventions.
- A promise of history earlier than the agreed, verified WCLC starting point, or fabricated records for unavailable source data.
- Deployment, applying migrations to a live database, or changing unrelated local work as part of specification publication.

## Further Notes

- This specification expands the acceptance criteria of [issue #37](https://github.com/JacobGeoGeek/canada-lottery-results/issues/37), whose original title uses the ambiguous phrase "Western Lotto-Max." The intended game has been confirmed as WCLC Western Max.
- The existing feature branch contains useful groundwork, but its routes are unregistered, historical migration is empty, ingestion is unfinished, and scheduler integration is absent. Treat draft names and models as starting points to reconcile with this contract.
- [WCLC draw 269](https://www.wclc.com/western-max-prize-details.htm?drawNumber=269) was verified during design as Friday, April 20, 2018, correcting the initially recalled April 18 date. [Draw 268](https://www.wclc.com/western-max-prize-details.htm?drawNumber=268) reported no prize information; that check establishes an observed source boundary rather than the game's launch date.
- [WCLC's Western Max game information](https://www.wclc.com/games/western-max.htm) describes the main prize and additional $1 million draws. The collection source is WCLC's draw-detail pages and winning-number archive; historical source structure and coverage still require implementation-time verification during snapshot preparation.
- The fixed snapshot decision applies to the Western Max import. Existing earlier migrations still have live external-data dependencies; removing those is separate work.
- The domain glossary and accepted snapshot ADR capture the resolved terminology and historical-import decision. The testing seams were reviewed in the design conversation. Reuse existing child issues #40, #41, #42, and #43 when splitting implementation into self-contained tickets with explicit blocking dependencies; create children only for missing work.

### Existing implementation sub-issues

- #40: available years endpoint.
- #41: results by year endpoint.
- #42: prize breakdown by date endpoint.
- #43: historical data migration.

These relationships are retained. Additional ticket scopes and blocking edges are being prepared for review before ticket publication.
