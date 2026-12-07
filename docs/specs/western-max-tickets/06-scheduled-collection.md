# Western Max: collect new draws and catch up through the scheduler

Published issue: [#45](https://github.com/JacobGeoGeek/canada-lottery-results/issues/45), labelled ready-for-agent. Native parent and blocking relationships are verified in GitHub.

## Parent

[Western Max specification #37](https://github.com/JacobGeoGeek/canada-lottery-results/issues/37).

## What to build

A maintainer can leave the application running and have new and missed published Western Max draws saved automatically, using the existing scheduler lifecycle and the validated acquisition/persistence behavior established by the historical work.

## Acceptance criteria

- [ ] Register a Western Max job with the existing scheduler at 05:30 America/Toronto on Wednesdays and Saturdays, following the application start/stop lifecycle.
- [ ] Discover and save missing published Western Max draws, including multiple draws missed during downtime. Compute dates using the configured timezone rather than assume the host timezone matches it.
- [ ] Reuse validated WCLC acquisition/normalization and persist complete draw summaries plus both breakdowns using the parent specification, including zero-winner rows, null unwon amounts, FREE PLAY, and fixed additional prize pools.
- [ ] Save draws without duplicates across repeated jobs, retries, and catch-up. Avoid duplicate-result notification storms during normal repeat runs.
- [ ] Update the available years consistently with saved draws. A draw from a newly entered year is represented in storage and current year metadata.
- [ ] An unavailable, unpublished, or malformed draw must remain eligible for a later attempt. A later successful draw must not permanently conceal an earlier failed import, and failures must not expose partial draw records.
- [ ] Keep failures observable through the existing reporting approach, preserve other games scheduler registrations, and leave existing stored historical reads usable during upstream failures.
- [ ] Test the real job entry point with controlled HTTP responses, time, notifications, and isolated PostgreSQL persistence for new draws, multiple missed draws, duplicate runs, year rollover, and unavailable/malformed-then-successful retries.
- [ ] Verify cron days/time/timezone directly without real-time waits. Read results through the HTTP seam where those routes are available; direct persistence verification keeps this ticket independent of the separate read-endpoint tickets. Tests do not send real email or contact production systems.

## Blocked by

#43 — historical snapshot migration and Western Max storage/game metadata (which also depends on #44, the snapshot/acquisition ticket). The HTTP endpoint tickets do not gate scheduled persistence.
