from datetime import date
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from requests import Response, Session

from src.provincial_lotteries.western.western_max.snapshot import (
    collect_snapshot,
    write_snapshot,
)


FIXTURES = Path(__file__).parent / "fixtures" / "western_max"
BUNDLED_SNAPSHOT = (
    Path(__file__).resolve().parents[1]
    / "src/provincial_lotteries/western/western_max/data/v1"
)


def response(status: int, text: str) -> Response:
    result = Response()
    result.status_code = status
    result._content = text.encode()
    return result


class WesternMaxSnapshotTest(unittest.TestCase):
    def test_collects_verified_draws_and_reports_unavailable_ids(self):
        with Session() as session:
            with patch.object(session, "post", return_value=response(
                200, (FIXTURES / "lotto_spot.json").read_text()
            )), patch.object(session, "get", return_value=response(404, "")):
                draws, manifest = collect_snapshot(session, date(2026, 12, 3))

        self.assertEqual([draw["sourceDrawId"] for draw in draws], [1111, 1113])
        latest = draws[-1]
        self.assertEqual(latest["date"], "2026-12-01")
        self.assertEqual(latest["numbers"], [9, 13, 18, 20, 22, 29, 32])
        self.assertEqual(latest["bonus"], 7)
        self.assertEqual(latest["prize"], 2_000_000)
        self.assertEqual(latest["mainBreakdown"]["summary"], {
            "totalWinners": 19_145, "totalPrizeFund": 45_370,
        })
        main = latest["mainBreakdown"]["numbersMatched"]
        self.assertEqual(main[0]["prizePerWinner"], 2_000_000)
        self.assertEqual(main[0]["prizeFund"], 0)
        self.assertEqual(main[-1]["prizePerWinner"], "FREE PLAY")
        self.assertIsNone(main[-1]["prizeFund"])
        self.assertEqual(len(latest["maxMillionsBreakdown"]), 14)
        self.assertEqual(latest["maxMillionsBreakdown"][0], {
            "numbers": [20, 34, 36, 39, 41, 43, 49],
            "totalWinners": 0, "prizePerWinner": None, "totalFunds": 1_000_000,
        })
        self.assertEqual(draws[0]["maxMillionsBreakdown"][8]["prizePerWinner"], 1_000_000)
        self.assertNotIn("extra", json.dumps(draws).lower())
        self.assertEqual(manifest["latestVerifiedDraw"], {"id": 1113, "date": "2026-12-01"})
        self.assertEqual(manifest["excludedSourceRecords"], [{
            "date": "2026-01-09",
            "source": "western_max.ipynb",
            "reason": "The captured WCLC prize details lack the original requested draw ID.",
        }])
        self.assertEqual(
            [(gap["firstId"], gap["lastId"]) for gap in manifest["gaps"]],
            [(269, 269), (270, 1110), (1112, 1112)],
        )

        with TemporaryDirectory() as root:
            output = Path(root) / "v1"
            write_snapshot(output, draws, manifest)
            with self.assertRaises(FileExistsError):
                write_snapshot(output, draws, manifest)
            self.assertEqual(json.loads((output / "draws.json").read_text()), draws)

    def test_legacy_draw_keeps_historical_rules_and_shared_payouts(self):
        early = response(200, (FIXTURES / "draw_269.html").read_text())
        empty_history = response(200, json.dumps({
            "StartPage": 1, "DetailedDrawResults": [], "TotalResults": 0,
        }))
        with Session() as session:
            with patch.object(session, "post", return_value=empty_history), patch.object(
                session, "get", side_effect=[early, response(200, "No prize information available.")],
            ):
                draws, manifest = collect_snapshot(session, date(2018, 4, 27), last_draw_id=270)

        self.assertEqual(len(draws), 1)
        draw = draws[0]
        self.assertTrue(draw["sourceUrl"].endswith("?drawNumber=269"))
        self.assertEqual(draw["date"], "2018-04-20")
        self.assertEqual(draw["numbers"], [4, 5, 12, 15, 21, 43, 45])
        self.assertEqual(draw["bonus"], 25)
        self.assertEqual(draw["prize"], 2_000_000)
        main = draw["mainBreakdown"]
        self.assertEqual(main["summary"], {"totalWinners": 11_786, "totalPrizeFund": 42_900})
        self.assertEqual(len(main["numbersMatched"]), 7)
        self.assertIsNone(main["numbersMatched"][0]["prizePerWinner"])
        self.assertEqual(main["numbersMatched"][1]["prizePerWinner"], 100_000)
        self.assertEqual(main["numbersMatched"][-1]["prizePerWinner"], 2)
        additional = draw["maxMillionsBreakdown"]
        self.assertEqual(len(additional), 7)
        self.assertEqual([row["totalWinners"] for row in additional[:3]], [0, 1, 2])
        self.assertEqual([row["prizePerWinner"] for row in additional[:3]], [None, 1_000_000, 500_000])
        self.assertEqual({row["totalFunds"] for row in additional}, {1_000_000})
        self.assertEqual(manifest["gaps"], [{
            "firstId": 270, "lastId": 270, "reason": "Legacy WCLC reports no prize information",
        }])
        self.assertNotIn("excludedSourceRecords", manifest)

    def test_rejects_legacy_draw_when_regional_winners_exceed_total(self):
        early = (FIXTURES / "draw_269.html").read_text()
        conflicting = early.replace(
            '2 - Manitoba</li>',
            'Total 1</li><li class="prizeBreakdownWinnerListItems">2 - Manitoba</li>',
        )
        partial = early.replace("April 20", "April 27").replace(
            '2 - Manitoba</li>',
            'Total 2</li><li class="prizeBreakdownWinnerListItems">1 - Manitoba</li>',
        )
        empty_history = response(200, json.dumps({
            "StartPage": 1, "DetailedDrawResults": [], "TotalResults": 0,
        }))
        with Session() as session:
            with patch.object(session, "post", return_value=empty_history), patch.object(
                session, "get", side_effect=[response(200, conflicting), response(200, partial)],
            ):
                draws, manifest = collect_snapshot(session, date(2018, 4, 27), last_draw_id=270)

        self.assertEqual([draw["sourceDrawId"] for draw in draws], [270])
        self.assertEqual(draws[0]["mainBreakdown"]["summary"], {
            "totalWinners": 11_786, "totalPrizeFund": 42_900,
        })
        self.assertEqual(manifest["missingDrawCount"], 1)
        self.assertEqual(manifest["gaps"][0]["firstId"], 269)
        self.assertIn("Regional winner counts exceed the published total", manifest["gaps"][0]["reason"])

    def test_collects_a_captured_wclc_legacy_response(self):
        legacy = response(200, (FIXTURES / "january_2026.html").read_text())
        empty_history = response(200, json.dumps({
            "StartPage": 1, "DetailedDrawResults": [], "TotalResults": 0,
        }))

        def fetch(url: str, *, timeout: int) -> Response:
            return legacy if url.endswith("=1020") else response(404, "")

        with Session() as session:
            with patch.object(session, "post", return_value=empty_history):
                with patch.object(session, "get", side_effect=fetch):
                    draws, manifest = collect_snapshot(session, date(2026, 1, 9), last_draw_id=1020)

        self.assertEqual(len(draws), 1)
        self.assertEqual(draws[0]["date"], "2026-01-09")
        self.assertEqual(draws[0]["numbers"], [1, 10, 12, 17, 35, 38, 42])
        self.assertEqual(draws[0]["bonus"], 5)
        self.assertEqual(draws[0]["mainBreakdown"]["summary"], {
            "totalWinners": 25_212, "totalPrizeFund": 59_540,
        })
        self.assertEqual(len(draws[0]["maxMillionsBreakdown"]), 14)
        self.assertNotIn("excludedSourceRecords", manifest)

    def test_malformed_draw_is_reported_without_being_published(self):
        payload = json.loads((FIXTURES / "lotto_spot.json").read_text())
        payload["DetailedDrawResults"][0]["DrawResults"] = "9,13,18,20,22,29,32,32"
        with Session() as session:
            with patch.object(session, "post", return_value=response(200, json.dumps(payload))):
                with patch.object(session, "get", return_value=response(404, "")):
                    draws, manifest = collect_snapshot(session, date(2026, 12, 3))

        self.assertEqual([draw["sourceDrawId"] for draw in draws], [1111])
        self.assertEqual(manifest["lastDrawIdInCoverage"], 1113)
        self.assertIn("Expected 8 distinct numbers", manifest["gaps"][-1]["reason"])

    def test_rejects_lotto_spot_draws_when_regional_winners_exceed_total(self):
        for prize_type in ("main", "additional"):
            with self.subTest(prize_type=prize_type):
                payload = json.loads((FIXTURES / "lotto_spot.json").read_text())
                source_draw = payload["DetailedDrawResults"][1]
                properties = {
                    item["PropertyName"]: item["PropertyValue"]
                    for item in source_draw["DrawExtendedProperties"]
                }
                if prize_type == "main":
                    prize = next(row for row in properties["PrizePayouts"]["Results"] if row["Type"] == "6/7")
                else:
                    prize = properties["AdditionalResults"]["Groups"][0]["Results"][8]
                prize["RegionBreakdowns"] = [
                    {"NumberOfPrizes": prize["NumberOfWinners"]},
                    {"NumberOfPrizes": 1},
                ]
                with Session() as session:
                    with patch.object(session, "post", return_value=response(200, json.dumps(payload))):
                        with patch.object(session, "get", return_value=response(404, "")):
                            draws, manifest = collect_snapshot(session, date(2026, 12, 3))

                self.assertEqual([draw["sourceDrawId"] for draw in draws], [1113])
                gap = next(gap for gap in manifest["gaps"] if gap["firstId"] == 1111)
                self.assertIn("Regional winner counts exceed the published total", gap["reason"])

    def test_duplicate_response_cannot_produce_duplicate_draws(self):
        payload = json.loads((FIXTURES / "lotto_spot.json").read_text())
        payload["DetailedDrawResults"][1] = payload["DetailedDrawResults"][0]
        with Session() as session:
            with patch.object(session, "post", return_value=response(200, json.dumps(payload))):
                with self.assertRaisesRegex(ValueError, "Duplicate Lotto Spot draw ID 1113"):
                    collect_snapshot(session, date(2026, 12, 3))

    def test_incomplete_history_page_fails_acquisition(self):
        payload = {
            "StartPage": 1, "DetailedDrawResults": [], "TotalResults": 2,
        }
        with Session() as session:
            with patch.object(session, "post", return_value=response(200, json.dumps(payload))):
                with self.assertRaisesRegex(ValueError, "Incomplete Lotto Spot pagination"):
                    collect_snapshot(session, date(2026, 12, 3))

    def test_bundled_snapshot_matches_its_offline_manifest(self):
        manifest = json.loads((BUNDLED_SNAPSHOT / "manifest.json").read_text())
        dataset = (BUNDLED_SNAPSHOT / manifest["dataset"]).read_bytes()
        draws = json.loads(dataset)
        self.assertEqual(sha256(dataset).hexdigest(), manifest["datasetSha256"])
        self.assertEqual(manifest["schemaVersion"], 1)
        self.assertEqual(manifest["cutoffDate"], "2026-12-03")
        self.assertEqual(manifest["latestVerifiedDraw"], {"id": 1113, "date": "2026-12-01"})
        self.assertEqual(manifest["excludedSourceRecords"][0]["date"], "2026-01-09")
        draw_ids = [draw["sourceDrawId"] for draw in draws]
        self.assertEqual(draw_ids, list(range(1105, 1114)))
        self.assertEqual(len(draw_ids), manifest["verifiedDrawCount"])
        gap_ids = [
            draw_id
            for gap in manifest["gaps"]
            for draw_id in range(gap["firstId"], gap["lastId"] + 1)
        ]
        self.assertEqual(len(gap_ids), manifest["missingDrawCount"])
        self.assertEqual(sorted(draw_ids + gap_ids), list(range(269, 1114)))
        dates = [draw["date"] for draw in draws]
        self.assertEqual(dates, sorted(set(dates)))
        for draw in draws:
            main = draw["mainBreakdown"]
            prizes = main["numbersMatched"]
            self.assertEqual(main["summary"]["totalWinners"], sum(row["totalWinners"] for row in prizes))
            self.assertEqual(
                Decimal(str(main["summary"]["totalPrizeFund"])),
                sum(Decimal(str(row["prizeFund"])) for row in prizes if row["prizeFund"] is not None),
            )

    def test_full_legacy_scan_can_recover_an_interior_draw(self):
        early = (FIXTURES / "draw_269.html").read_text().replace("April 20", "April 27")
        empty_history = response(200, json.dumps({
            "StartPage": 1, "DetailedDrawResults": [], "TotalResults": 0,
        }))

        def fetch(url: str, *, timeout: int) -> Response:
            return response(200, early) if url.endswith("=270") else response(404, "")

        with Session() as session:
            with patch.object(session, "post", return_value=empty_history):
                with patch.object(session, "get", side_effect=fetch):
                    draws, manifest = collect_snapshot(
                        session, date(2018, 5, 4), last_draw_id=271, scan_legacy=True,
                    )

        self.assertEqual([draw["sourceDrawId"] for draw in draws], [270])
        self.assertEqual(manifest["missingDrawCount"], 2)

    def test_invalid_source_types_are_reported_with_the_draw_id(self):
        payload = json.loads((FIXTURES / "lotto_spot.json").read_text())
        payload["DetailedDrawResults"][0]["DrawResults"] = None
        with Session() as session:
            with patch.object(session, "post", return_value=response(200, json.dumps(payload))):
                with patch.object(session, "get", return_value=response(404, "")):
                    draws, manifest = collect_snapshot(session, date(2026, 12, 3))

        self.assertEqual([draw["sourceDrawId"] for draw in draws], [1111])
        self.assertEqual(manifest["gaps"][-1]["firstId"], 1113)
        self.assertIn("Invalid source draw numbers", manifest["gaps"][-1]["reason"])
