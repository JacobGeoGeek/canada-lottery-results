# Western Max: expose complete prize breakdowns by draw date

Published issue: [#42](https://github.com/JacobGeoGeek/canada-lottery-results/issues/42), labelled ready-for-agent. Native parent and blocking relationships are verified in GitHub.

## Parent

[Western Max specification #37](https://github.com/JacobGeoGeek/canada-lottery-results/issues/37).

## What to build

An API consumer can inspect all main prize categories and all additional $1 million drawn combinations for a stored Western Max date, including combinations and categories with no winners.

## Acceptance criteria

- [ ] Register GET /western-max/results/{date}; return mainBreakdown and the existing draft alias maxMillionsBreakdown for Western Max additional $1 million draws. Extra remains outside the response.
- [ ] Use the shared main-breakdown shape: summary with totalWinners and totalPrizeFund, plus numbersMatched entries with match, prizePerWinner, totalWinners, and prizeFund.
- [ ] Retain every stored category and additional combination, including zero-winner entries. Preserve known numeric amounts, and return null for prizePerWinner when the source supplied NOT WON without a numeric amount.
- [ ] Keep FREE PLAY as text with prizeFund null. Include free-play winning selections in main totalWinners and exclude an invented free-play cash value from main totalPrizeFund. Zero-winner main entries have zero cash awarded.
- [ ] Every additional combination contains numbers, totalWinners, prizePerWinner, and totalFunds. Its advertised totalFunds stays $1,000,000; prizePerWinner is null with zero winners, $1,000,000 with one winner, and $500,000 with two winners. Use verified source payouts and currency-appropriate precision for other counts.
- [ ] Distinguish the additional advertised prize pool from the main summary cash payout total. Do not multiply the $1 million pool by the winner count. Return numeric counts rather than location-annotated strings.
- [ ] A valid date with no stored draw returns HTTP 400 with No lottery numbers were found for the date {YYYY-MM-DD}. The Western Max numbers are drawn on Tuesday and Friday evenings. Preserve normal malformed-date validation.
- [ ] Serve stored data with existing authentication and reconcile the unfinished Western Max entity, response-model, and response-construction mismatches needed for this route.
- [ ] Test the registered HTTP route against isolated PostgreSQL data with zero/one/two-winner combinations, complete row retention, unwon/null values, free plays, main totals, absent dates, malformed dates, and the agreed field aliases.

## Blocked by

#43 — historical snapshot migration and Western Max storage/game metadata. This endpoint does not depend on #40 or #41.
