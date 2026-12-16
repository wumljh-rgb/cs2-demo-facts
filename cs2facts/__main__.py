"""Local CLI. Never overwrite an existing file."""

import argparse
import json
import sys
from pathlib import Path

from . import DataError, __version__, from_demo, from_json


def main(argv=None):
    cli = argparse.ArgumentParser(
        prog="cs2facts", description="Inspect one CS2 demo or event table export."
    )
    cli.add_argument("input", type=Path, help="trusted .dem or UTF-8 .json")
    cli.add_argument(
        "-o", "--output", type=Path, help="write a NEW JSON file instead of stdout"
    )
    cli.add_argument("--summary", action="store_true", help="omit per-row sections")
    cli.add_argument(
        "--tick-rate", type=float, help="explicit ticks per second (no default)"
    )
    cli.add_argument(
        "--compare-markers",
        action="store_true",
        help="also run 4 single-event queries and compare tick counts (.dem only)",
    )
    cli.add_argument("--version", action="version", version=__version__)
    args = cli.parse_args(argv)
    try:
        ext = args.input.suffix.lower()
        if ext == ".dem":
            report = from_demo(
                args.input, tick_rate=args.tick_rate, compare=args.compare_markers
            )
        elif ext == ".json" and not args.compare_markers:
            report = from_json(args.input, tick_rate=args.tick_rate)
        else:
            raise DataError("use .dem or .json; --compare-markers requires a .dem")
        if args.summary:
            report = {
                k: v
                for k, v in report.items()
                if k not in ("markers", "windows", "events")
            }
        data = (
            json.dumps(report, allow_nan=False, indent=2 if args.summary else None)
            + "\n"
        )
        if args.output:
            with args.output.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(data)
        else:
            sys.stdout.write(data)
        return 0
    except DataError as exc:
        print(f"cs2facts: {exc}", file=sys.stderr)
    except FileExistsError:
        print("cs2facts: output exists. Choose a new path.", file=sys.stderr)
    except OSError:
        print("cs2facts: cannot read input or write output.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
