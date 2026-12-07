# Western Max: expose available draw years

Published issue: [#40](https://github.com/JacobGeoGeek/canada-lottery-results/issues/40), labelled ready-for-agent. Native parent and blocking relationships are verified in GitHub.

## Parent

[Western Max specification #37](https://github.com/JacobGeoGeek/canada-lottery-results/issues/37).

## What to build

An API consumer can request the years containing stored Western Max draws through the registered application route, including years added after the application starts.

## Acceptance criteria

- [ ] Register GET /western-max/years in the existing FastAPI application and return integer years consistent with stored Western Max draws and game metadata.
- [ ] Read current available years rather than cache the year list or its bounds at application import. A newly persisted year appears without restarting the application.
- [ ] The application can initialize with empty Western Max history and return an empty year list without min/max errors.
- [ ] Requests read stored data and do not fetch WCLC. Preserve the existing authentication policy and other lottery route behavior.
- [ ] Resolve only the unfinished Western Max imports, dependency wiring, or persistence access needed to deliver this endpoint; preserve unrelated user changes.
- [ ] Test the registered HTTP route against isolated PostgreSQL data for multiple years, empty history, and a newly added year without application restart. No live upstream requests or real notification delivery occur.

## Blocked by

#43 — historical snapshot migration and Western Max storage/game metadata.
