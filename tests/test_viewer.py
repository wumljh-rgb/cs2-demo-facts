"""Ensure the offline demo is built from the same public synthetic input."""

import json
import re
import unittest
from pathlib import Path

from cs2facts import from_json
from cs2facts.core import EVENTS

ROOT = Path(__file__).resolve().parents[1]


class ViewerFixture(unittest.TestCase):
    def test_embedded_sample(self):
        html = (ROOT / "viewer.html").read_text(encoding="utf-8")
        body = html.split('<script id="sample" type="application/json">')[1].split(
            "</script>"
        )[0]
        self.assertEqual(
            json.loads(body), from_json(ROOT / "examples" / "synthetic.json")
        )

    def test_supported_events_and_local_assets(self):
        html = (ROOT / "viewer.html").read_text(encoding="utf-8")
        names = re.search(r"const typeNames = \[(.*?)\]", html, re.DOTALL)
        self.assertIsNotNone(names)
        self.assertEqual(re.findall(r'"(\w+)"', names[1]), list(EVENTS))
        self.assertIn("default-src 'none'", html)
        self.assertNotIn("src=", html)
