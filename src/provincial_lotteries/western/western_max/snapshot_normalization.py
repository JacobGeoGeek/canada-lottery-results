"""Normalize Western Max prize details independently of the application database."""

from collections.abc import Iterator
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import re
from typing import Any, NamedTuple, TypedDict
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup, Tag


FIRST_DRAW_ID = 269
FIRST_DRAW_DATE = date(2018, 4, 20)
NEW_RULES_DRAW = date(2019, 5, 14)
JACKPOT = Decimal(2_000_000)
ADDITIONAL_POOL = Decimal(1_000_000)
CENT = Decimal("0.01")

MATCHES = {
    "7/7": "7 of 7",
    "6/7+": "6 of 7 + Bonus",
    "6/7": "6 of 7",
    "5/7+": "5 of 7 + Bonus",
    "5/7": "5 of 7",
    "4/7+": "4 of 7 + Bonus",
    "4/7": "4 of 7",
    "3/7+": "3 of 7 + Bonus",
    "3/7": "3 of 7",
}
FIXED_PRIZES = {
    "6/7": 1_000, "5/7+": 200, "5/7": 100, "4/7+": 20,
    "4/7": 10, "3/7+": 10, "3/7": 2,
}
SHARED_MAIN_POOLS = {"7/7": JACKPOT, "6/7+": Decimal(100_000)}


class MainPrize(TypedDict):
    match: str
    totalWinners: int
    prizePerWinner: float | str | None
    prizeFund: float | None


class MainSummary(TypedDict):
    totalWinners: int
    totalPrizeFund: float


class MainBreakdown(TypedDict):
    summary: MainSummary
    numbersMatched: list[MainPrize]


class AdditionalPrize(TypedDict):
    numbers: list[int]
    totalWinners: int
    prizePerWinner: float | None
    totalFunds: int


class Draw(TypedDict):
    sourceDrawId: int
    sourceUrl: str
    date: str
    numbers: list[int]
    bonus: int
    prize: int
    mainBreakdown: MainBreakdown
    maxMillionsBreakdown: list[AdditionalPrize]


class SourcePrize(NamedTuple):
    winners: int
    displayed_prize: str
    source_amount: Decimal | None = None


def winner_count(value: str | int) -> int:
    match = re.fullmatch(
        r"(?:Total\s+)?(\d{1,3}(?:,\d{3})+|\d+)(?:\s*[-–]\s*\S.*)?",
        str(value).strip(),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError(f"Invalid winner count {value!r}")
    return int(match[1].replace(",", ""))


def money(value: str) -> Decimal:
    if not re.fullmatch(r"\$?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?", value):
        raise ValueError(f"Invalid prize amount {value!r}")
    return Decimal(value.strip("$").replace(",", ""))


def numbers(values: list[str], expected_count: int, maximum: int) -> list[int]:
    if not all(re.fullmatch(r"[0-9]{1,2}", value) for value in values):
        raise ValueError("Invalid number format")
    result = [int(value) for value in values]
    if len(result) != expected_count or len(set(result)) != expected_count:
        raise ValueError(f"Expected {expected_count} distinct numbers")
    if any(not 1 <= value <= maximum for value in result):
        raise ValueError(f"Draw number outside 1–{maximum}")
    return result


def main_prize(source: SourcePrize, match: str, early_rules: bool) -> tuple[MainPrize, Decimal]:
    winners, displayed_prize, source_amount = source
    cash = Decimal(0)
    payout: Decimal | str | None
    free_play = match == "3/7" and not early_rules
    if free_play:
        if displayed_prize != "FREE PLAY" or source_amount not in (None, 0):
            raise ValueError("Invalid free play")
        payout = "FREE PLAY"
    else:
        if displayed_prize == "NOT WON":
            if winners:
                raise ValueError(f"Winning category {match} marked NOT WON")
            payout = source_amount
        else:
            payout = money(displayed_prize)
        pool = SHARED_MAIN_POOLS.get(match)
        expected = (
            (pool / (winners or 1)).quantize(CENT, rounding=ROUND_HALF_UP)
            if pool is not None else Decimal(FIXED_PRIZES[match])
        )
        if payout not in (None, expected) or source_amount not in (None, pool, expected):
            raise ValueError(f"Unexpected cash prize for {match}")
        if payout is not None:
            cash = payout * winners

    return {
        "match": MATCHES[match],
        "totalWinners": winners,
        "prizePerWinner": float(payout) if isinstance(payout, Decimal) else payout,
        "prizeFund": None if free_play else float(cash),
    }, cash


def additional_prize(draw_numbers: list[int], source: SourcePrize) -> AdditionalPrize:
    winners, displayed_prize, source_amount = source
    payout = (ADDITIONAL_POOL / winners).quantize(CENT, rounding=ROUND_HALF_UP) if winners else None
    if displayed_prize == "NOT WON":
        if winners:
            raise ValueError("Winning additional draw marked NOT WON")
    elif money(displayed_prize) != (payout if winners else ADDITIONAL_POOL):
        raise ValueError("Unexpected additional draw payout")
    if source_amount not in (None, ADDITIONAL_POOL, payout):
        raise ValueError("Unexpected additional draw prize amount")
    return {
        "numbers": draw_numbers,
        "totalWinners": winners,
        "prizePerWinner": float(payout) if payout is not None else None,
        "totalFunds": int(ADDITIONAL_POOL),
    }


def build_draw(
    draw_id: int,
    url: str,
    drawn_on: date,
    main_numbers: list[str],
    main: dict[str, SourcePrize],
    additional: list[tuple[list[str], SourcePrize]],
) -> Draw:
    early_rules = drawn_on < NEW_RULES_DRAW
    if drawn_on.weekday() not in ((4,) if early_rules else (1, 4)):
        raise ValueError("Date is not a Western Max draw day")
    if drawn_on < FIRST_DRAW_DATE or (draw_id == FIRST_DRAW_ID) != (drawn_on == FIRST_DRAW_DATE):
        raise ValueError("Draw does not match the verified archive start")
    maximum = 49 if early_rules else 50
    winning_numbers = numbers(main_numbers, 8, maximum)
    expected_matches = set(MATCHES)
    if early_rules:
        expected_matches.difference_update(("5/7+", "4/7+"))
    if set(main) != expected_matches:
        raise ValueError("Incomplete or unexpected main prize categories")
    if len(additional) != (7 if early_rules else 14):
        raise ValueError("Incomplete or unexpected additional draws")
    main_rows, cash = zip(*(main_prize(main[key], key, early_rules) for key in MATCHES if key in main))
    additional_rows = [
        additional_prize(numbers(values, 7, maximum), source)
        for values, source in additional
    ]
    return {
        "sourceDrawId": draw_id,
        "sourceUrl": url,
        "date": drawn_on.isoformat(),
        "numbers": winning_numbers[:-1],
        "bonus": winning_numbers[-1],
        "prize": int(JACKPOT),
        "mainBreakdown": {
            "summary": {
                "totalWinners": sum(row["totalWinners"] for row in main_rows),
                "totalPrizeFund": float(sum(cash)),
            },
            "numbersMatched": list(main_rows),
        },
        "maxMillionsBreakdown": additional_rows,
    }


def lotto_spot_date(value: str) -> date:
    timestamp = datetime.fromisoformat(value)
    if "T" not in value:
        raise ValueError("Lotto Spot draw timestamp is missing the time")
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return timestamp.astimezone(ZoneInfo("America/Winnipeg")).date()


def lotto_spot_prize(row: dict[str, Any]) -> SourcePrize:
    count = winner_count(row["NumberOfWinners"])
    if winner_count(row["NumberOfWinnersLabel"]) != count:
        raise ValueError("Source winner count and label disagree")
    regional_count = sum(
        winner_count(region["NumberOfPrizes"]) for region in row.get("RegionBreakdowns", [])
    )
    if regional_count > count:
        raise ValueError("Regional winner counts exceed the published total")
    amount = row.get("PrizeValue")
    return SourcePrize(count, row["PrizeValueLabel"], money(amount) if amount else None)


def lotto_spot_numbers(value: object) -> list[str]:
    if not isinstance(value, str):
        raise ValueError("Invalid source draw numbers")
    return value.split(",")


def normalize_lotto_spot(row: dict[str, Any], draw_id: int, drawn_on: date, url: str) -> Draw:
    if row["GlobalGameName"] != "WCL_WMAX":
        raise ValueError("Source result is not a Western Max draw")
    source_properties = row["DrawExtendedProperties"]
    properties = {item["PropertyName"]: item["PropertyValue"] for item in source_properties}
    if len(properties) != len(source_properties):
        raise ValueError("Duplicate extended draw property")
    main_rows = properties["PrizePayouts"]["Results"]
    main = {item["Type"]: lotto_spot_prize(item) for item in main_rows}
    if len(main) != len(main_rows):
        raise ValueError("Duplicate main prize category")
    additional = {}
    for group in properties["AdditionalResults"]["Groups"]:
        for item in group["Results"]:
            match = re.fullmatch(r"\$1 Million #(\d+)", item["Type"])
            if match is None or int(match[1]) in additional:
                raise ValueError("Invalid or duplicate additional draw label")
            additional[int(match[1])] = (lotto_spot_numbers(item["WinningNumber"]), lotto_spot_prize(item))
    if set(additional) != set(range(1, len(additional) + 1)):
        raise ValueError("Additional draw sequence has a gap")

    return build_draw(
        draw_id, url, drawn_on, lotto_spot_numbers(row["DrawResults"]), main,
        [additional[key] for key in sorted(additional)],
    )


def legacy_rows(table: Tag) -> Iterator[list[Tag]]:
    for row in table.select("tr"):
        cells = row.find_all("td", recursive=False)
        if cells:
            if len(cells) != 3:
                raise ValueError("Malformed prize breakdown row")
            yield list(cells)


def legacy_prize(cells: list[Tag]) -> SourcePrize:
    items = cells[1].select(".prizeBreakdownWinnerListItems")
    entries = [item.get_text(" ", strip=True) for item in items]
    if not entries:
        entries = [cells[1].get_text(" ", strip=True)]
    published_total = None
    listed_winners = 0
    for entry in entries:
        count = winner_count(entry)
        if re.match(r"total\s", entry, re.IGNORECASE):
            if published_total is not None:
                raise ValueError("Multiple winner totals in prize breakdown")
            published_total = count
        else:
            listed_winners += count
    if published_total is not None and listed_winners > published_total:
        raise ValueError("Regional winner counts exceed the published total")
    winners = published_total if published_total is not None else listed_winners
    return SourcePrize(winners, cells[2].get_text(" ", strip=True))


def normalize_legacy(html: str, draw_id: int, url: str) -> Draw:
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.select_one(".pastWinNumPrizeBreakdownPanel h2")
    date_tag = soup.select_one(".pastWinNumDate h4")
    main_table = soup.select_one("table.prizeBreakdownLottoMax")
    additional_table = soup.select_one("table.prizeBreakdownLottoMaxMaximillions")
    bonus = soup.select_one(".pastWinNumbers .pastWinNumberBonus")
    if (
        heading is None or heading.get_text(" ", strip=True) != "WESTERN MAX Prize Breakdown"
        or date_tag is None or main_table is None or additional_table is None or bonus is None
    ):
        raise ValueError("Missing Western Max draw date, numbers or prize breakdown")
    date_text = date_tag.get_text(" ", strip=True)
    drawn_on = datetime.strptime(date_text, "%A, %B %d, %Y").date()
    if date_text.split(",", 1)[0] != drawn_on.strftime("%A"):
        raise ValueError("Source weekday and date disagree")
    values = [item.get_text(strip=True) for item in soup.select(".pastWinNumbers .pastWinNumber")]
    values.append(bonus.get_text(" ", strip=True).removeprefix("Bonus").strip())
    main = {}
    match_codes = {label.replace(" ", ""): code for code, label in MATCHES.items()}
    for cells in legacy_rows(main_table):
        code = match_codes[re.sub(r"\s+", "", cells[0].get_text())]
        if code in main:
            raise ValueError("Duplicate main prize category")
        main[code] = legacy_prize(cells)
    additional = [
        ([ball.get_text(strip=True) for ball in cells[0].select(".prizeBreadkownLottoMaximillionsNum")],
         legacy_prize(cells))
        for cells in legacy_rows(additional_table)
    ]
    return build_draw(draw_id, url, drawn_on, values, main, additional)
