# Western Max response fixtures

- `lotto_spot.json` contains two complete Western Max rows from WCLC’s
  Lotto Spot history response for the December 3, 2026 cutoff. Pagination
  metadata reflects the two selected rows.
- `draw_269.html` uses the legacy WCLC markup and the April 20, 2018
  combinations from page 48 of WCLC’s since-inception archive. The
  controlled winner counts and payouts exercise annotation and split
  handling. They are synthetic and excluded from the bundled snapshot.
- `january_2026.html` contains the game fields from the January 9, 2026
  WCLC HTML response captured in `western_max.ipynb`. The notebook
  preserved the response body without the requested draw ID.
