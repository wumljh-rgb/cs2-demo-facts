"""Project one demo's event tables into a bounded, pseudonymous timeline."""

import math
import re
from collections import Counter
from dataclasses import asdict

from .labels import normalize_side, normalize_win_reason
from .windows import MARKERS, STATUSES, WindowIndex

EVENTS = (
    "player_spawn",
    "player_jump",
    "player_footstep",
    "player_blind",
    "item_pickup",
    "item_equip",
    "weapon_fire",
    "weapon_reload",
    "player_hurt",
    "player_death",
    "bomb_beginplant",
    "bomb_abortplant",
    "bomb_planted",
    "bomb_begindefuse",
    "bomb_abortdefuse",
    "bomb_defused",
    "bomb_exploded",
)
TABLES = MARKERS + EVENTS


class DataError(ValueError):
    """A validation error that does not include input values."""


def exact_id(value):
    """Reject float IDs, including integer-looking floats above 2**53."""
    if type(value) is int:
        return value if 0 < value < 2**64 else None
    if isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,19}", value):
        return exact_id(int(value))
    return None


def _small(value):
    if type(value) is float and value.is_integer():
        value = int(value)
    return value if type(value) is int and 0 <= value <= 65535 else None


def _side(value):
    return normalize_side(_small(value) if type(value) is float else value).value


def _role(record, role, aliases):
    key = exact_id(record.get(role + "_steamid"))
    alias = None
    if key is not None:
        alias = aliases.setdefault(key, f"P{len(aliases) + 1:03d}")
    alive = record.get(role + "_is_alive")
    return {
        "player": alias,
        "side": _side(record.get(role + "_team_num")),
        "health": _small(record.get(role + "_health")),
        "is_alive": alive if type(alive) is bool else None,
    }


def _event(row, raw, aliases):
    roles = ["user"]
    if row["type"] in ("player_death", "player_hurt", "player_blind"):
        roles.append("attacker")
    if row["type"] == "player_death":
        roles.append("assister")
    row["roles"] = {k: _role(raw, k, aliases) for k in roles}
    row["data"] = {}
    if row["type"] == "player_hurt":
        health = _small(raw.get("health"))
        observed = row["roles"]["user"]["health"]
        row["data"] = {
            "health": health,
            "dmg_health": _small(raw.get("dmg_health")),
            "health_differs": None
            if health is None or observed is None
            else health != observed,
        }
    return row


def rows(tables, names):
    for name in names:
        records = tables.get(name, [])
        if not isinstance(records, list):
            raise DataError(f"{name} must be a list")
        for n, raw in enumerate(records):
            if not isinstance(raw, dict):
                raise DataError(f"{name}[{n}] must be an object")
            tick = raw.get("tick")
            if type(tick) is not int or not 0 <= tick <= 2**31 - 1:
                raise DataError(f"{name}[{n}] needs an integer tick in [0, 2^31-1]")
            yield {"tick": tick, "type": name, "row": n}, raw


def _key(pair):
    row = pair[0]
    # Stable presentation order only. A tie is not a causal order.
    return row["tick"], row["type"], row["row"]


def _markers(tables):
    result = []
    for row, raw in sorted(rows(tables, MARKERS), key=_key):
        if row["type"] == "round_end":
            reason = raw.get("reason")
            row.update(
                winner_side=_side(raw.get("winner")),
                reason_code=_small(reason),
                reason=normalize_win_reason(reason).value,
            )
        result.append(row)
    return result


def check_markers(batch_markers, single_tables):
    """Compare tick multiplicities across two parser query shapes."""
    result = {}
    for name in MARKERS:
        batch = Counter(m["tick"] for m in batch_markers if m["type"] == name)
        single = Counter(m["tick"] for m, _ in rows(single_tables, [name]))
        differences = [
            {"tick": t, "batch": batch[t], "single": single[t]}
            for t in sorted(set(batch) | set(single))
            if batch[t] != single[t]
        ]
        result[name] = {
            "batch_rows": sum(batch.values()),
            "single_rows": sum(single.values()),
            "differences": differences,
        }
    return result


def analyze(tables, *, tick_rate=None):
    """Accept one mapping of table name to rows. The input is not modified."""
    if not isinstance(tables, dict) or not set(TABLES).intersection(tables):
        raise DataError("expected one demo with at least one supported event table")
    if tick_rate is not None and not (
        type(tick_rate) in (int, float)
        and 0.001 <= tick_rate <= 1_000_000
        and math.isfinite(tick_rate)
    ):
        raise DataError("tick rate must be finite and in [0.001, 1000000]")
    markers = _markers(tables)
    index = WindowIndex(markers)
    aliases = {}
    events = []
    for row, raw in sorted(rows(tables, EVENTS), key=_key):
        row.update(index.classify(row["tick"], tick_rate))
        events.append(_event(row, raw, aliases))
    counts = Counter(e["status"] for e in events)
    multiplicity = Counter((m["type"], m["tick"]) for m in markers)
    health = Counter(
        e["data"]["health_differs"] for e in events if e["type"] == "player_hurt"
    )
    summary = {
        "windows": len(index.windows),
        "with_bounds": sum(w.end is not None for w in index.windows),
        "markers": len(markers),
        "repeated_marker_rows": sum(n - 1 for n in multiplicity.values()),
        "events": len(events),
        "players": len(aliases),
        "by_status": {key: counts[key] for key in STATUSES},
        "user_id_unresolved": sum(e["roles"]["user"]["player"] is None for e in events),
        "health_comparable": health[True] + health[False],
        "health_differences": health[True],
        "ignored_tables": len(set(tables) - set(TABLES)),
    }
    return {
        "schema": "cs2facts/v1",
        "source": "tables",
        "tick_rate": tick_rate,
        "tables": {
            name: len(tables[name]) if name in tables else None for name in TABLES
        },
        "summary": summary,
        "windows": [dict(asdict(w), issues=list(w.issues)) for w in index.windows],
        "markers": markers,
        "events": events,
        "marker_check": None,
    }


def select_events(report, *, player=None, window=None):
    """Select a local alias in any role and/or one strictly assigned window."""
    return [
        e
        for e in report["events"]
        if (window is None or e["window"] == window)
        and (player is None or any(r["player"] == player for r in e["roles"].values()))
    ]
