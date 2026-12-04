"""Acquire and version a Western Max results snapshot without touching the database."""

import argparse
from collections.abc import Iterator
from datetime import date, timedelta
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Any

from requests import Session

from .snapshot_normalization import (
    Draw,
    FIRST_DRAW_DATE,
    FIRST_DRAW_ID,
    lotto_spot_date,
    normalize_legacy,
    normalize_lotto_spot,
)


HISTORY_URL = "https://lottospot.ca/api/gamedata/get-draw-results-history"
LEGACY_URL = "https://www.wclc.com/western-max-prize-details.htm?drawNumber={draw_id}"
GAME_CONDITIONS = (
    "https://www.playnow.com/mb/resources/documents/lottery/"
    "western-max/western-max-game-conditions.pdf#page=2"
)
EARLY_GAME_EVIDENCE = (
    "https://filestore.nasplmatrix.org/public/insights/pdf/2013NovemberDecember.pdf#page=81"
)
EARLY_PRIZE_TABLE = "https://www.scribd.com/document/272348267/LottoFacts-Web"
OFFICIAL_NUMBERS_ARCHIVE = (
    "https://www.wclc.com/display-on/display-on-downloads/western-max-since-inception.htm#page=48"
)
LOTTO_SPOT_NUMBERS_ARCHIVE = "https://lottospot.ca/media/0ymdycte/western-max-winning-numbers.pdf"
WCLC_NOTEBOOK_CAPTURE_DATE = date(2026, 1, 9)
PAGE_SIZE = 100
TIMEOUT = 30


def history_rows(http: Session, cutoff: date) -> Iterator[dict[str, Any]]:
    page = 1
    received = 0
    total = None
    while True:
        response = http.post(HISTORY_URL, json={
            "GlobalGameName": "WCL_WMAX",
            "StartDate": FIRST_DRAW_DATE.isoformat(),
            # The operator timestamps night draws on the next UTC date.
            "EndDate": (cutoff + timedelta(days=1)).isoformat(),
            "PageSize": PAGE_SIZE,
            "StartPage": page,
        }, timeout=TIMEOUT)
        response.raise_for_status()
        payload = response.json()
        rows = payload["DetailedDrawResults"]
        reported_total = payload["TotalResults"]
        if (
            not isinstance(rows, list) or type(reported_total) is not int
            or reported_total < 0 or payload["StartPage"] != page
            or (total is not None and total != reported_total)
        ):
            raise ValueError("Invalid or changing Lotto Spot pagination")
        total = reported_total
        received += len(rows)
        if received > total or (received < total and not rows):
            raise ValueError("Incomplete Lotto Spot pagination")
        yield from rows
        if received == total:
            return
        page += 1


def read_legacy(http: Session, draw_id: int) -> tuple[Draw | None, str | None]:
    url = LEGACY_URL.format(draw_id=draw_id)
    response = http.get(url, timeout=TIMEOUT)
    if response.status_code in (404, 410):
        return None, f"Legacy WCLC returned HTTP {response.status_code}"
    response.raise_for_status()
    if re.search(r"\bno prize (?:information|details)\b", response.text, re.I):
        return None, "Legacy WCLC reports no prize information"
    try:
        return normalize_legacy(response.text, draw_id, url), None
    except (KeyError, ValueError) as error:
        return None, f"Invalid legacy WCLC draw: {error}"


def backfill_legacy(
    http: Session,
    cutoff: date,
    upper_id: int,
    draws: dict[int, Draw],
    rejected: dict[int, str],
    scan_legacy: bool,
) -> list[dict[str, str | int]]:
    missing = sorted(set(range(FIRST_DRAW_ID, upper_id + 1)) - draws.keys())
    if not missing:
        return []

    probes = {draw_id: read_legacy(http, draw_id) for draw_id in dict.fromkeys((missing[0], missing[-1]))}
    scan_remaining = scan_legacy or any(
        reason not in ("Legacy WCLC returned HTTP 404", "Legacy WCLC returned HTTP 410")
        for _, reason in probes.values()
    )
    for draw_id in missing:
        if draw_id in probes:
            draw, reason = probes[draw_id]
        elif scan_remaining:
            draw, reason = read_legacy(http, draw_id)
        else:
            draw, reason = None, "Absent from Lotto Spot history; legacy ID not individually probed"
        if draw is not None:
            if draw["date"] > cutoff.isoformat():
                raise ValueError(f"Requested range includes legacy draw {draw_id} after the cutoff")
            draws[draw_id] = draw
            rejected.pop(draw_id, None)
        elif draw_id in rejected:
            rejected[draw_id] += f"; {reason}"
        else:
            rejected[draw_id] = reason or "No verified detail"

    return [
        {"id": draw_id, "url": LEGACY_URL.format(draw_id=draw_id), "outcome": reason or "verified"}
        for draw_id, (_, reason) in probes.items()
    ]


def collect_snapshot(
    http: Session, cutoff: date, *, last_draw_id: int | None = None, scan_legacy: bool = False,
) -> tuple[list[Draw], dict[str, Any]]:
    """Collect published draws and account for each ID from draw 269 through the upper bound."""
    if cutoff < FIRST_DRAW_DATE:
        raise ValueError("Cutoff predates draw 269")
    if last_draw_id is not None and last_draw_id < FIRST_DRAW_ID:
        raise ValueError("Last draw ID predates draw 269")

    draws: dict[int, Draw] = {}
    rejected: dict[int, str] = {}
    seen = set()
    after_cutoff = set()
    for row in history_rows(http, cutoff):
        raw_id = str(row["ExternalDrawID"])
        if not raw_id.isdecimal() or int(raw_id) < FIRST_DRAW_ID:
            raise ValueError(f"Unexpected Lotto Spot draw ID {raw_id!r}")
        draw_id = int(raw_id)
        if draw_id in seen:
            raise ValueError(f"Duplicate Lotto Spot draw ID {draw_id}")
        seen.add(draw_id)
        try:
            drawn_on = lotto_spot_date(row["DrawDate"])
            if drawn_on > cutoff:
                after_cutoff.add(draw_id)
                continue
            draws[draw_id] = normalize_lotto_spot(row, draw_id, drawn_on, HISTORY_URL)
        except (KeyError, TypeError, ValueError) as error:
            rejected[draw_id] = f"Invalid Lotto Spot draw: {error}"

    observed = draws.keys() | rejected.keys()
    if not observed and last_draw_id is None:
        raise ValueError("No Lotto Spot IDs at the cutoff. Supply --last-draw-id from verified source evidence.")
    if last_draw_id is not None and observed and last_draw_id < max(observed):
        raise ValueError("Last draw ID is below a Lotto Spot ID observed within the cutoff")
    upper_id = last_draw_id if last_draw_id is not None else max(observed)
    if any(draw_id <= upper_id for draw_id in after_cutoff):
        raise ValueError("Requested range includes a Lotto Spot draw after the cutoff")
    legacy_probes = backfill_legacy(http, cutoff, upper_id, draws, rejected, scan_legacy)

    ordered = [draws[key] for key in sorted(draws)]
    if not ordered:
        raise ValueError("No complete Western Max draws were verified")
    dates = [draw["date"] for draw in ordered]
    if dates != sorted(set(dates)):
        raise ValueError("Draw dates must be unique and increase with draw ID")

    # Coalesce consecutive IDs with the same source outcome.
    gaps = []
    for (reason, _), entries in groupby(
        enumerate(sorted(rejected)),
        key=lambda entry: (rejected[entry[1]], entry[1] - entry[0]),
    ):
        ids = [draw_id for _, draw_id in entries]
        gaps.append({"firstId": ids[0], "lastId": ids[-1], "reason": reason})

    latest = ordered[-1]
    manifest = {
        "schemaVersion": 1,
        "cutoffDate": cutoff.isoformat(),
        "firstExpectedDraw": {"id": FIRST_DRAW_ID, "date": FIRST_DRAW_DATE.isoformat()},
        "lastDrawIdInCoverage": upper_id,
        "latestVerifiedDraw": {"id": latest["sourceDrawId"], "date": latest["date"]},
        "verifiedDrawCount": len(ordered),
        "missingDrawCount": len(rejected),
        "gaps": gaps,
        "legacyEndpointProbes": legacy_probes,
        "sources": {
            "lottoSpotHistory": HISTORY_URL,
            "legacyPrizeDetails": LEGACY_URL,
            "lottoSpotHistoricalNumbersOnly": LOTTO_SPOT_NUMBERS_ARCHIVE,
            "wclcSinceInceptionNumbersOnly": OFFICIAL_NUMBERS_ARCHIVE,
            "jackpotAndRulesFromMay2019": GAME_CONDITIONS,
            "originalJackpotAndDrawFormat": EARLY_GAME_EVIDENCE,
            "originalPrizeTableWclcBooklet": EARLY_PRIZE_TABLE,
        },
        "validation": {
            "dateBasis": "Lotto Spot UTC timestamps converted to the Winnipeg calendar date",
            "uniqueDrawIdsAndDates": True,
            "mainTotals": "Winner counts and cash funds are calculated from validated main rows.",
            "additionalPrizePool": 1_000_000,
            "currency": "CAD",
        },
    }
    # Record the known offline capture separately from the HTTP coverage results.
    if cutoff >= WCLC_NOTEBOOK_CAPTURE_DATE and WCLC_NOTEBOOK_CAPTURE_DATE.isoformat() not in dates:
        manifest["excludedSourceRecords"] = [{
            "date": WCLC_NOTEBOOK_CAPTURE_DATE.isoformat(),
            "source": "western_max.ipynb",
            "reason": "The captured WCLC prize details lack the original requested draw ID.",
        }]
    return ordered, manifest


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def write_snapshot(output: Path, draws: list[Draw], manifest: dict[str, Any]) -> None:
    """Write a new release directory and record the checksum of its exact import input."""
    dataset = json_bytes(draws)
    report = {**manifest, "dataset": "draws.json", "datasetSha256": sha256(dataset).hexdigest()}
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Snapshot directory already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=f".{output.name}-", dir=output.parent) as temporary:
        release = Path(temporary) / "release"
        release.mkdir()
        (release / "draws.json").write_bytes(dataset)
        (release / "manifest.json").write_bytes(json_bytes(report))
        release.rename(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff", required=True, type=date.fromisoformat)
    parser.add_argument("--last-draw-id", type=int, help="Explicit upper ID from verified source evidence")
    parser.add_argument("--scan-legacy", action="store_true", help="Request each ID missing from Lotto Spot")
    parser.add_argument("--output", required=True, type=Path, help="New version directory")
    args = parser.parse_args()
    try:
        with Session() as http:
            draws, manifest = collect_snapshot(
                http, args.cutoff, last_draw_id=args.last_draw_id, scan_legacy=args.scan_legacy,
            )
        write_snapshot(args.output, draws, manifest)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"Snapshot could not be created: {error}\n")
    print(f"Wrote {len(draws)} verified draws and {manifest['missingDrawCount']} uncovered IDs to {args.output}")


if __name__ == "__main__":
    main()
