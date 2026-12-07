# Western Max ticket breakdown

Parent specification: [#37](https://github.com/JacobGeoGeek/canada-lottery-results/issues/37), published with ready-for-agent.

Status: approved breakdown published to GitHub. Existing issues #40–43 have full descriptions, and new issues #44 and #45 have been created. All six carry ready-for-agent, are native children of #37, and have their approved native blocking relationships verified.

1. **Western Max: prepare validated historical results snapshot (#44)**

   **Blocked by:** None (can start immediately).

   **Delivers:** A maintainer can collect the verified WCLC Western Max archive into a normalized, versioned dataset and inspect its validation and coverage report. This is a complete source-to-artifact workflow that later migration and collection work can reuse.

   [Local ticket copy](western-max-tickets/01-historical-snapshot.md)

2. **Western Max: import historical snapshot through the database migration (#43)**

   **Blocked by:** #44 — prepare the validated historical results snapshot.

   **Delivers:** A maintainer can run the Western Max Alembic migration in a prepared environment and obtain queryable historical draw data and matching available-year metadata from the bundled snapshot. This preserves the existing migration issue while separating source acquisition into its own bounded ticket.

   [Local ticket copy](western-max-tickets/02-issue-43-migration.md)

3. **Western Max: expose available draw years (#40)**

   **Blocked by:** #43 — historical snapshot migration and Western Max storage/game metadata.

   **Delivers:** An API consumer can request the years containing stored Western Max draws through the registered application route, including years added after the application starts.

   [Local ticket copy](western-max-tickets/03-issue-40-years.md)

4. **Western Max: expose draw summaries by year (#41)**

   **Blocked by:** #43 — historical snapshot migration and Western Max storage/game metadata. This endpoint does not depend on #40 or #42.

   **Delivers:** An API consumer can retrieve stored Western Max draw summaries for a selected year, newest first, with the same concise summary concepts used by existing games.

   [Local ticket copy](western-max-tickets/04-issue-41-year-results.md)

5. **Western Max: expose complete prize breakdowns by draw date (#42)**

   **Blocked by:** #43 — historical snapshot migration and Western Max storage/game metadata. This endpoint does not depend on #40 or #41.

   **Delivers:** An API consumer can inspect all main prize categories and all additional $1 million drawn combinations for a stored Western Max date, including combinations and categories with no winners.

   [Local ticket copy](western-max-tickets/05-issue-42-date-breakdown.md)

6. **Western Max: collect new draws and catch up through the scheduler (#45)**

   **Blocked by:** #43 — historical snapshot migration and Western Max storage/game metadata (which also depends on #44, the snapshot/acquisition ticket). The HTTP endpoint tickets do not gate scheduled persistence.

   **Delivers:** A maintainer can leave the application running and have new and missed published Western Max draws saved automatically, using the existing scheduler lifecycle and the validated acquisition/persistence behavior established by the historical work.

   [Local ticket copy](western-max-tickets/06-scheduled-collection.md)

The migration and snapshot are independently verifiable maintainer workflows. The three read endpoints depend on populated storage, not one another. Scheduled persistence depends on the validated source and storage, not completion of the read endpoints. Tests belong inside each behavior ticket.

The published work order is #44 → #43 → #40, #41, #42, and #45. Only #44 currently has no blockers. Verified native relationships: #44 and #45 are children of #37 alongside the original four tickets; #43 is blocked by #44; and #40, #41, #42, and #45 are blocked by #43.

## Published issues

- [#44: Western Max: prepare validated historical results snapshot](https://github.com/JacobGeoGeek/canada-lottery-results/issues/44)
- [#43: Western Max: import historical snapshot through the database migration](https://github.com/JacobGeoGeek/canada-lottery-results/issues/43)
- [#40: Western Max: expose available draw years](https://github.com/JacobGeoGeek/canada-lottery-results/issues/40)
- [#41: Western Max: expose draw summaries by year](https://github.com/JacobGeoGeek/canada-lottery-results/issues/41)
- [#42: Western Max: expose complete prize breakdowns by draw date](https://github.com/JacobGeoGeek/canada-lottery-results/issues/42)
- [#45: Western Max: collect new draws and catch up through the scheduler](https://github.com/JacobGeoGeek/canada-lottery-results/issues/45)
