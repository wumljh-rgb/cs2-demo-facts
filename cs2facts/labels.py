"""Canonical categories for explicit parser fields."""

from __future__ import annotations

import re
from enum import Enum
from typing import Any


class Side(str, Enum):
    T = "T"
    CT = "CT"
    UNKNOWN = "unknown"


class WinReason(str, Enum):
    ELIMINATION = "elimination"
    BOMB_EXPLODED = "bomb_exploded"
    BOMB_DEFUSED = "bomb_defused"
    TIME_EXPIRED = "time_expired"
    TARGET_SAVED = "target_saved"
    UNKNOWN = "unknown"


def normalize_side(value: Any) -> Side:
    """Normalize only explicit parser side/team-number values."""

    if isinstance(value, Side):
        return value
    if value is None or isinstance(value, bool):
        return Side.UNKNOWN
    clean = str(value).strip().casefold().replace(" ", "_")
    if clean in {"2", "t", "terrorist", "terrorists", "team_t", "t_side"}:
        return Side.T
    if clean in {
        "3",
        "ct",
        "counter-terrorist",
        "counterterrorist",
        "counter-terrorists",
        "counterterrorists",
        "team_ct",
        "ct_side",
    }:
        return Side.CT
    return Side.UNKNOWN


def normalize_win_reason(value: Any) -> WinReason:
    """Map confirmed parser values without exposing unknown vendor text."""

    if isinstance(value, WinReason):
        return value
    if value is None or isinstance(value, bool):
        return WinReason.UNKNOWN
    clean = re.sub(r"[^a-z0-9]+", "_", str(value).strip().casefold()).strip("_")
    aliases = {
        "elimination": WinReason.ELIMINATION,
        "eliminated": WinReason.ELIMINATION,
        "team_eliminated": WinReason.ELIMINATION,
        "opponents_eliminated": WinReason.ELIMINATION,
        "bomb_exploded": WinReason.BOMB_EXPLODED,
        "bomb_explosion": WinReason.BOMB_EXPLODED,
        "target_bombed": WinReason.BOMB_EXPLODED,
        "bomb_defused": WinReason.BOMB_DEFUSED,
        "defused": WinReason.BOMB_DEFUSED,
        "time_expired": WinReason.TIME_EXPIRED,
        "round_time_expired": WinReason.TIME_EXPIRED,
        "target_saved": WinReason.TARGET_SAVED,
        "bomb_saved": WinReason.TARGET_SAVED,
    }
    return aliases.get(clean, WinReason.UNKNOWN)
