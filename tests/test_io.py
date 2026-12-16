import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from cs2facts import DataError, from_demo, from_json
from cs2facts.__main__ import main
from cs2facts.inputs import _read_parser


class Frame:
    def __init__(self, ticks):
        self.ticks = ticks

    def to_dict(self, orientation):
        assert orientation == "records"
        return [{"tick": t} for t in self.ticks]


class Parser:
    def parse_events(self, names, *, player):
        assert "round_start" in names
        assert player == ["team_num", "health", "is_alive"]
        return [("round_start", Frame([0])), ("round_end", Frame([5, 5]))]

    def parse_event(self, name):
        return Frame({"round_start": [0], "round_end": [5]}.get(name, []))


class AdapterTests(unittest.TestCase):
    def test_multiplicity(self):
        check = _read_parser(Parser(), compare=True)["marker_check"]
        self.assertFalse(check["round_start"]["differences"])
        self.assertEqual(
            check["round_end"]["differences"], [{"tick": 5, "batch": 2, "single": 1}]
        )

    def test_optional_empty_list(self):
        class Empty(Parser):
            def parse_event(self, name):
                return []

        result = _read_parser(Empty(), compare=True)
        self.assertEqual(result["marker_check"]["round_end"]["single_rows"], 0)
        self.assertEqual(result["marker_check"]["round_end"]["batch_rows"], 2)
        self.assertIsNone(result["tables"]["round_freeze_end"])

    def test_known_error_preserves_only_code(self):
        import sys
        from types import SimpleNamespace
        from unittest.mock import Mock

        for original, label in (
            ("IllegalPathOp", "IllegalPathOp"),
            ("EntityNotFound", "EntityNotFound"),
            ("private string", "parser failed"),
        ):
            mod = SimpleNamespace(DemoParser=Mock(side_effect=RuntimeError(original)))
            with (
                tempfile.TemporaryDirectory() as tmp,
                patch.dict(sys.modules, {"demoparser2": mod}),
                patch("cs2facts.inputs.metadata.version", return_value="0.42.2"),
            ):
                path = Path(tmp) / "secret.dem"
                path.touch()
                with self.assertRaises(DataError) as exc:
                    from_demo(path)
                self.assertIn(label, str(exc.exception))
                self.assertNotIn("private string", str(exc.exception))
                self.assertNotIn("secret.dem", str(exc.exception))

    def test_duplicate_tables_rejected(self):
        class Bad(Parser):
            def parse_events(self, names, *, player):
                return super().parse_events(names, player=player) * 2

        with self.assertRaises(DataError):
            _read_parser(Bad())

    def test_wrong_parser_version(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("cs2facts.inputs.metadata.version", return_value="0"),
        ):
            path = Path(tmp) / "local.dem"
            path.touch()
            with self.assertRaisesRegex(DataError, "0.41.3"):
                from_demo(path)


class Inputs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.src = Path(folder.name) / "离线 示例.json"
        self.dst = self.src.with_name("report.json")
        self.src.write_text('{"player_jump":[{"tick":0}]}', encoding="utf-8-sig")

    def run_cli(self, *args):
        with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
            code = main([str(self.src), *args])
        return code, out.getvalue(), err.getvalue()

    def test_summary_and_bom(self):
        code, out, err = self.run_cli("--summary")
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn("events", json.loads(out))
        self.assertEqual(json.loads(out)["summary"]["events"], 1)

    def test_fresh_output(self):
        code, out, err = self.run_cli("-o", str(self.dst))
        self.assertEqual((code, out, err), (0, "", ""))
        self.assertEqual(json.loads(self.dst.read_text()), from_json(self.src))

    def test_cannot_overwrite(self):
        self.dst.write_text("original")
        code, _, _ = self.run_cli("-o", str(self.dst))
        self.assertEqual(code, 2)
        self.assertEqual(self.dst.read_text(), "original")

    def test_no_raw_errors_or_partial_output(self):
        self.src.write_text('{"round_start":[{"tick":"PRIVATE_VALUE"}]}')
        code, out, err = self.run_cli("-o", str(self.dst))
        self.assertEqual((code, out), (2, ""))
        self.assertNotIn("PRIVATE_VALUE", err)
        self.assertFalse(self.dst.exists())

    def test_reject_ambiguous_or_corrupt_json(self):
        for raw in (
            "{",
            '{"player_hurt":[],"player_hurt":[]}',
            '{"player_hurt":[],"events":{}}',
            '{"round_end":[{"tick":NaN}]}',
        ):
            self.src.write_text(raw)
            with self.assertRaises(DataError):
                from_json(self.src)

    def test_compare_needs_demo(self):
        self.assertEqual(self.run_cli("--compare-markers")[0], 2)
