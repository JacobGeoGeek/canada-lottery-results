# Western Max: prepare validated historical results snapshot

Published issue: [#44](https://github.com/JacobGeoGeek/canada-lottery-results/issues/44), labelled ready-for-agent. Native parent and blocking relationships are verified in GitHub.

## Parent

[Western Max specification #37](https://github.com/JacobGeoGeek/canada-lottery-results/issues/37).

## What to build

A maintainer can collect the verified WCLC Western Max archive into a normalized, versioned dataset and inspect its validation and coverage report. This is a complete source-to-artifact workflow that later migration and collection work can reuse.

## Acceptance criteria

- [ ] Provide a repeatable acquisition and validation entry point that produces the historical dataset and an inspectable source/coverage manifest.
- [ ] Begin with verified WCLC draw 269, dated April 20, 2018, and include all available verified draws through a declared cutoff/latest verified draw; record unavailable IDs and source gaps explicitly rather than fabricate results or claim unverified completeness.
- [ ] Each normalized draw preserves its source draw identifier/URL, calendar date, seven main numbers, separate bonus, verified advertised main jackpot, complete main prize breakdown, and every additional $1 million combination.
- [ ] Retain zero-winner main categories and additional combinations. Preserve known numeric amounts; use null for an unwon per-winner amount when the source supplies NOT WON instead of a number. Keep free plays as FREE PLAY text with no assumed cash value.
- [ ] Normalize additional combinations to numbers, totalWinners, prizePerWinner, and totalFunds; totalFunds is always the advertised $1,000,000 pool, and per-winner amounts are null for zero winners or the verified shared payout for positive winner counts.
- [ ] Normalize annotated source winner counts correctly. Validate dates, uniqueness, number/bonus separation, monetary meanings, main winner totals, and main cash totals; do not treat current published jackpot information alone as proof of historical amounts.
- [ ] Produce a stable, inspectable artifact suitable for bundling with the application and later importing without network access. Keep migration input fixed once released; retries must not introduce duplicate draw records.
- [ ] Exclude WCLC Extra from normalized Western Max data.
- [ ] Verify acquisition and normalization through their callable interface using fixed early/recent WCLC responses, zero/one/two additional-draw winners, free plays, location annotations, unavailable IDs, and malformed responses. Tests use controlled HTTP fixtures and do not depend on live WCLC availability.

## Blocked by

None (can start immediately).
