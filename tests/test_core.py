import copy
import json
import unittest
from pathlib import Path

from cs2facts import DataError, analyze, from_json, select_events
from cs2facts.core import check_markers
from cs2facts.labels import normalize_side, normalize_win_reason

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "synthetic.json"


def match(ticks=(), starts=(0,), ends=(10,), freezes=(2,)):
    def records(values):
        return [{"tick": t} for t in values]

    return {
        "round_start": records(starts),
        "round_end": records(ends),
        "round_freeze_end": records(freezes),
        "player_jump": records(ticks),
    }


class Windows(unittest.TestCase):
    def test_edges_are_not_owned(self):
        events = analyze(match([0, 1, 2, 9, 10, 11]))["events"]
        self.assertEqual(
            [e["status"] for e in events],
            ["boundary", "inside", "inside", "inside", "boundary", "outside"],
        )
        self.assertEqual([e["window"] for e in events], [None, 1, 1, 1, None, None])

    def test_before_first_and_after_last(self):
        data = analyze(match([0, 4, 8, 12, 30], [1, 10], [5, 15], []))
        self.assertEqual(
            [e["window"] for e in data["events"]], [None, 1, None, 2, None]
        )
        self.assertEqual(data["summary"]["by_status"]["outside"], 3)

    def test_missing_start_never_synthesizes_a_round(self):
        report = analyze(match([3, 12], []))
        self.assertEqual(report["windows"], [])
        self.assertEqual(report["summary"]["by_status"]["unresolved"], 2)

    def test_incomplete_last_window(self):
        report = analyze(match([3, 12, 25], [0, 11], [10]))
        self.assertIn("missing_end", report["windows"][-1]["issues"])
        self.assertEqual(report["summary"]["by_status"]["unresolved"], 2)

    def test_multiple_ends(self):
        for ends in ([8, 9], [9, 9]):
            report = analyze(match([2, 8, 9], ends=ends))
            self.assertIn("multiple_ends", report["windows"][0]["issues"])
            self.assertEqual(report["events"][0]["status"], "unresolved")
            self.assertEqual(report["events"][-1]["status"], "boundary")

    def test_duplicate_start_is_retained_and_flagged(self):
        report = analyze(match([2, 3], [0, 0]))
        self.assertEqual(report["summary"]["repeated_marker_rows"], 1)
        self.assertEqual(report["summary"]["with_bounds"], 0)
        self.assertEqual(report["summary"]["markers"], 4)

    def test_start_end_collision(self):
        report = analyze(match([1, 8, 9], [0, 8], [8, 15]))
        self.assertEqual(
            [e["status"] for e in report["events"]],
            ["unresolved", "boundary", "unresolved"],
        )
        self.assertEqual(report["summary"]["with_bounds"], 0)

    def test_no_freeze_fallback(self):
        for freezes in ([], [1, 2], [10]):
            event = analyze(match([3], freezes=freezes), tick_rate=64)["events"][0]
            self.assertEqual(event["status"], "inside")
            self.assertIsNone(event["offset_seconds"])
            self.assertEqual(event["phase"], "unknown")

    def test_rate_is_opt_in_and_signed(self):
        data = match([1, 2, 6])
        self.assertIsNone(analyze(data)["events"][2]["offset_seconds"])
        events = analyze(data, tick_rate=2)["events"]
        self.assertEqual([e["offset_seconds"] for e in events], [-0.5, 0, 2])

    def test_bad_rates(self):
        for rate in (0, -1, "64", float("inf"), float("nan"), True, 1e-320):
            with self.subTest(rate=rate), self.assertRaises(DataError):
                analyze(match(), tick_rate=rate)

    def test_official_marker_is_just_an_observation(self):
        data = match([4, 5], ends=[])
        data["round_officially_ended"] = [{"tick": 5}] * 2
        result = analyze(data)
        self.assertEqual(result["summary"]["by_status"]["unresolved"], 2)
        single = {"round_officially_ended": [{"tick": 5}]}
        result = check_markers(result["markers"], single)
        self.assertEqual(
            result["round_officially_ended"]["differences"],
            [{"tick": 5, "batch": 2, "single": 1}],
        )

    def test_no_invented_score_or_phase(self):
        data = match()
        data["round_end"][0].update(winner=3, reason=7, score=12)
        m = analyze(data)["markers"][-1]
        self.assertEqual(
            (m["reason"], m["reason_code"], m["winner_side"]), ("unknown", 7, "CT")
        )
        self.assertNotIn("score", m)


class Fields(unittest.TestCase):
    def test_zero_is_known_missing_is_not(self):
        data = analyze({"player_blind": []})
        self.assertEqual(data["tables"]["player_blind"], 0)
        self.assertIsNone(data["tables"]["player_hurt"])

    def test_invalid_rows_rejected(self):
        for d in (
            None,
            {},
            {"other": []},
            {"player_hurt": None},
            {"round_start": [42]},
            {"round_end": [{}]},
        ):
            with self.assertRaises(DataError):
                analyze(d)

    def test_invalid_ticks_rejected(self):
        for tick in (False, -1, 4.0, None, "4", 2**31):
            with self.assertRaises(DataError):
                analyze(match([tick]))

    def test_aliases_are_report_local(self):
        data = match([2, 3, 4])
        for r, sid in zip(data["player_jump"], ["21", 22, 21]):
            r["user_steamid"] = sid
        self.assertEqual(len(select_events(analyze(data), player="P001")), 2)
        other = analyze({"player_jump": [data["player_jump"][1]]})
        self.assertEqual(other["events"][0]["roles"]["user"]["player"], "P001")

    def test_float_and_bad_identifiers_never_bind(self):
        for sid in [
            2**53 * 1.0,
            21.0,
            "01",
            False,
            0,
            "0",
            "1.0",
            " 2",
            None,
            "9" * 21,
            2**64,
        ]:
            o = analyze(
                {"player_jump": [{"tick": 0, "user_steamid": sid, "user_name": "same"}]}
            )
            self.assertEqual(o["summary"]["players"], 0)
            self.assertEqual(o["summary"]["user_id_unresolved"], 1)

    def test_large_neighbor_ids_do_not_merge(self):
        r = [{"tick": 1, "user_steamid": str(2**54 + k)} for k in (1, 2)]
        self.assertEqual(analyze({"player_jump": r})["summary"]["players"], 2)

    def test_same_tick_not_deduplicated(self):
        report = analyze(match([7, 3, 3]))
        self.assertEqual([e["row"] for e in report["events"]], [1, 2, 0])

    def test_known_fields_only(self):
        marker = "UNPUBLISHED_SECRET"
        data = {
            "player_hurt": [
                {
                    "tick": 1,
                    "user_steamid": "123456789",
                    "user_name": marker,
                    "attacker_team_num": marker,
                    "user_health": marker,
                    "health": 0,
                    "chat": marker,
                    "user_is_alive": False,
                    "user_team_num": 2.0,
                }
            ],
            marker: [{"file": marker}],
            "round_end": [{"tick": 5, "reason": marker}],
        }
        report = analyze(data)
        self.assertNotIn(marker, json.dumps(report))
        self.assertNotIn("123456789", json.dumps(report))
        self.assertEqual(report["summary"]["ignored_tables"], 1)
        user = report["events"][0]["roles"]["user"]
        self.assertIs(user["is_alive"], False)
        self.assertEqual(user["side"], "T")
        self.assertIsNone(report["events"][0]["data"]["health_differs"])

    def test_health_fields_retained_separately(self):
        data = {
            "player_hurt": [
                {"tick": 1, "user_health": 95, "health": 0, "dmg_health": 100}
            ]
        }
        report = analyze(data)
        event = report["events"][0]
        self.assertEqual(event["data"]["health"], 0)
        self.assertEqual(event["roles"]["user"]["health"], 95)
        self.assertIs(event["data"]["health_differs"], True)

    def test_no_mutation_and_serializable(self):
        data = json.loads(FIXTURE.read_text())["events"]
        before = copy.deepcopy(data)
        output = analyze(data)
        self.assertEqual(before, data)
        self.assertEqual(json.loads(json.dumps(output, allow_nan=False)), output)
        self.assertEqual(analyze(dict(reversed(list(data.items())))), output)

    def test_side_switch_and_multi_role_selection(self):
        report = from_json(FIXTURE)
        rows = select_events(report, player="P001", window=2)
        self.assertEqual(
            [r["type"] for r in rows], ["player_spawn", "player_death", "player_hurt"]
        )
        self.assertEqual(rows[0]["roles"]["user"]["side"], "CT")
        self.assertEqual(rows[-1]["roles"]["attacker"]["side"], "CT")
        first = select_events(report, player="P001", window=1)
        self.assertEqual(first[0]["roles"]["user"]["side"], "T")

    def test_normalizers(self):
        self.assertEqual(normalize_side("team_ct"), "CT")
        self.assertEqual(normalize_side("mystery"), "unknown")
        self.assertEqual(normalize_win_reason("Time expired"), "time_expired")
        self.assertEqual(normalize_win_reason("7"), "unknown")
