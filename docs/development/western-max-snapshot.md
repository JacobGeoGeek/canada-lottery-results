# Western Max historical snapshot

The [bundled version 1 snapshot](../../src/provincial_lotteries/western/western_max/data/v1/manifest.json)
contains nine complete WCLC draws, from November 3 to December 1, 2026.
The manifest accounts for the requested range starting at draw 269 and
records the December 3, 2026 cutoff, the verified ID range, and all
uncovered IDs. WCLC’s replacement Lotto Spot service returned nine
complete prize breakdowns. WCLC’s legacy detail URLs returned HTTP 404
at both ends of the earlier gap. The initial run left the interior
legacy detail URLs unprobed. The official historical downloads
verify older combinations, including April 20, 2018. Those downloads
contain no winner counts or payouts, so the earlier IDs remain uncovered.
The manifest links to the official sources and records the exact
legacy probes.

## Collect a new version

From the repository root with the application requirements installed,
run:

```sh
python -m src.provincial_lotteries.western.western_max.snapshot \
  --cutoff 2026-12-03 \
  --output /tmp/western-max-v2
```

Use a new output directory for each release. When Lotto Spot returns
no draw IDs for an earlier cutoff, pass `--last-draw-id` with the upper
ID shown by your source. To probe every ID absent from Lotto Spot,
including gaps bounded by HTTP 404 or 410 responses, pass
`--scan-legacy`. Review `manifest.json` for coverage and rejected
draws before adding the directory to the application.

`draws.json` is an offline import input with one record per draw ID and
calendar date, in ascending ID order. Each record contains the source
draw ID and URL, main numbers and bonus, advertised jackpot, and both
prize breakdowns. Amounts are Canadian dollars. Main cash totals exclude
free plays. For each additional combination, `totalFunds` is the
advertised $1 million pool. A version’s manifest includes the SHA-256 of
the exact dataset bytes. Preserve released versions for reproducible
migrations under [ADR 0001](../adr/0001-seed-western-max-from-a-versioned-snapshot.md).

Run the offline checks with `python -m unittest discover -s tests`.
