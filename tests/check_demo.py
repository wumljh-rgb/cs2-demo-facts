"""Explicit opt-in check against a pinned local copy of the public test fixture."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from cs2facts import from_demo
from cs2facts.core import TABLES

FULL = "84a1a4191302bdd2a3bbb5a727842093744b1fb1a228aeec630369e44b622cb2"


SHORT = "0961911c64baa1bf4183708d7adc62bbbade2301031b250e10c1efa96c9526c2"


def require(condition, reason):
    if not condition:
        raise SystemExit("FAILED: " + reason)


def main(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            h.update(block)
    require(h.hexdigest() in {FULL, SHORT}, "select the pinned upstream test file")
    report = from_demo(path, compare=True)
    s = report["summary"]
    if h.hexdigest() == SHORT:
        require(
            (s["events"], s["markers"], s["with_bounds"]) == (5, 2, 0),
            "short sample changed",
        )
        require(
            s["by_status"]["unresolved"] == 5, "ambiguous start must stay unresolved"
        )
    else:
        require(
            (s["windows"], s["players"], s["events"], s["markers"])
            == (10, 10, 6342, 38),
            "unexpected row counts",
        )
        require(
            s["by_status"]
            == {"inside": 5577, "outside": 328, "boundary": 437, "unresolved": 0},
            "status totals changed",
        )
        require(
            (s["health_comparable"], s["health_differences"]) == (264, 263),
            "field observations changed",
        )
    require(
        not any(t["differences"] for t in report["marker_check"].values()),
        "marker multiplicities changed",
    )

    # Cross-check batch table ticks via a different query, one table at a time.
    from demoparser2 import DemoParser

    parser = DemoParser(str(path))
    projected = Counter(
        (x["type"], x["tick"]) for x in report["markers"] + report["events"]
    )
    singles = Counter()
    for name in TABLES:
        frame = parser.parse_event(name)
        if len(frame):
            singles.update((name, int(t)) for t in frame["tick"])
    require(projected == singles, "event/tick multiset differs across queries")
    print(
        json.dumps(
            {
                "input_sha256": h.hexdigest(),
                "source": report["source"],
                "summary": s,
                "single_queries": len(TABLES),
                "matched_rows": sum(singles.values()),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("python -m tests.check_demo PATH_TO_UPSTREAM_TEST_FILE")
    main(Path(sys.argv[1]))
