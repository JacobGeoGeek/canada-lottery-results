# Western Max: import historical snapshot through the database migration

Published issue: [#43](https://github.com/JacobGeoGeek/canada-lottery-results/issues/43), labelled ready-for-agent. Native parent and blocking relationships are verified in GitHub.

## Parent

[Western Max specification #37](https://github.com/JacobGeoGeek/canada-lottery-results/issues/37).

## What to build

A maintainer can run the Western Max Alembic migration in a prepared environment and obtain queryable historical draw data and matching available-year metadata from the bundled snapshot. This preserves the existing migration issue while separating source acquisition into its own bounded ticket.

## Acceptance criteria

- [ ] Initialize Western Max draw storage and a distinct western_max game metadata record, preserving existing lottery tables and records.
- [ ] Import the validated snapshot, including summaries, all main categories, and all additional $1 million combinations with zero-winner and nullable-prize information intact.
- [ ] Enforce uniqueness for each Western Max game/date and make the imported years consistent with stored draw dates. Persist a complete draw consistently rather than leave partial summary/breakdown data.
- [ ] Keep the new Western Max migration independent of live WCLC requests and mutable application scraping behavior; include its fixed dataset in the packaged application image.
- [ ] Preserve the existing revision chain. If the existing empty Western Max draft migration has already been applied, deliver the schema/data change in a forward revision rather than rewrite applied behavior.
- [ ] Verify import counts, coverage cutoff, representative dates, available-year metadata, and full breakdown contents against the validated manifest using an isolated PostgreSQL database.
- [ ] Verify upgrade, downgrade, and re-upgrade for the supported Western Max change, including uniqueness and preservation of existing game data. Use a controlled preceding-schema setup; the offline guarantee applies to the new Western Max import, not all older migrations.
- [ ] Treat a source manifest or dataset validation failure as an explicit failure rather than silently publish an incomplete historical load. Applying the migration to a live database is outside this ticket.

## Blocked by

#44 — prepare the validated historical results snapshot.
