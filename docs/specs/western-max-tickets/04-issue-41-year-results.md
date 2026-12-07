# Western Max: expose draw summaries by year

Published issue: [#41](https://github.com/JacobGeoGeek/canada-lottery-results/issues/41), labelled ready-for-agent. Native parent and blocking relationships are verified in GitHub.

## Parent

[Western Max specification #37](https://github.com/JacobGeoGeek/canada-lottery-results/issues/37).

## What to build

An API consumer can retrieve stored Western Max draw summaries for a selected year, newest first, with the same concise summary concepts used by existing games.

## Acceptance criteria

- [ ] Register GET /western-max/years/{year} in the existing application and return stored draws from that year in newest-first order.
- [ ] Every summary contains exactly date, numbers, bonus, and prize. Date is an ISO calendar date; numbers contains the seven main numbers; bonus is a separate integer.
- [ ] The prize value is the advertised main jackpot even when nobody wins it. Keep additional $1 million combinations and Extra outside yearly summaries.
- [ ] A syntactically valid year without stored results returns HTTP 400 with No lottery numbers were found for the year {year}. Preserve normal malformed-input validation.
- [ ] Newly imported years are requestable without restarting the application; do not freeze validation bounds at application startup.
- [ ] Requests use the database and retain the existing authentication behavior. Reconcile only the necessary Western Max model, query, and response-construction groundwork.
- [ ] Test through the registered HTTP route with isolated PostgreSQL data covering chronological ordering, multiple years, jackpot/no-winner semantics, bonus separation, exact field set, missing years, and year rollover without restart.

## Blocked by

#43 — historical snapshot migration and Western Max storage/game metadata. This endpoint does not depend on #40 or #42.
