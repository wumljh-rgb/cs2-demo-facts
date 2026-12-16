"""I/O adapters. No third-party imports are required for JSON input."""

import json
from importlib import metadata
from pathlib import Path

from .core import TABLES, DataError, analyze, check_markers
from .windows import MARKERS

PARSER_VERSIONS = ("0.42.2", "0.41.3")


def _object(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise DataError("duplicate JSON key")
        result[k] = v
    return result


def _reject_constant(_):
    raise DataError("non-finite JSON number")


def from_json(path, *, tick_rate=None):
    """Read a single table map or an envelope with an events field."""
    try:
        with Path(path).open(encoding="utf-8-sig") as stream:
            document = json.load(
                stream, object_pairs_hook=_object, parse_constant=_reject_constant
            )
    except DataError:
        raise
    except (ValueError, RecursionError) as exc:
        raise DataError("invalid UTF-8 JSON") from exc
    if isinstance(document, dict) and "events" in document:
        if set(document).intersection(TABLES):
            raise DataError("mixed table map and envelope")
        document = document["events"]
    return analyze(document, tick_rate=tick_rate)


def _records(frame):
    # Some binding versions return [] for a single absent event.
    if isinstance(frame, list):
        return frame
    return frame.to_dict("records")


def _read_parser(parser, tick_rate=None, compare=False):
    frames = parser.parse_events(
        list(TABLES), player=["team_num", "health", "is_alive"]
    )
    tables = {}
    for name, df in frames:
        if name not in TABLES:
            continue
        if name in tables:
            raise DataError("duplicate parser table")
        tables[name] = _records(df)
    report = analyze(tables, tick_rate=tick_rate)
    if compare:
        singles = {name: _records(parser.parse_event(name)) for name in MARKERS}
        report["marker_check"] = check_markers(report["markers"], singles)
    return report


def from_demo(path, *, tick_rate=None, compare=False):
    """Read a trusted local .dem via the optional parser."""
    path = Path(path)
    if path.suffix.lower() != ".dem" or not path.is_file():
        raise DataError("expected a local .dem file")
    try:
        version = metadata.version("demoparser2")
        if version not in PARSER_VERSIONS:
            raise DataError("use demoparser2 " + " or ".join(PARSER_VERSIONS))
        from demoparser2 import DemoParser
    except (ImportError, metadata.PackageNotFoundError) as exc:
        raise DataError("install the demo extra to read .dem files") from exc
    try:
        report = _read_parser(DemoParser(str(path)), tick_rate, compare)
        report["source"] = "demoparser2/" + version
        return report
    except DataError:
        raise
    except Exception as exc:
        # Only expose known, non-identifying parser codes. No paths or raw exceptions.
        code = str(exc)
        if code in {"IllegalPathOp", "EntityNotFound"}:
            raise DataError(
                f"demoparser2 {version} returned {code}. No report generated."
            ) from exc
        raise DataError(
            "parser failed. Check demo compatibility and dependencies."
        ) from exc
