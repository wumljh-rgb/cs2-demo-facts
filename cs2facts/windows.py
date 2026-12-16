"""Tick windows for observations. No scoring or match-format rules."""

from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass

MARKERS = ("round_start", "round_freeze_end", "round_end", "round_officially_ended")
STATUSES = ("inside", "boundary", "outside", "unresolved")


@dataclass(frozen=True)
class Window:
    index: int
    start: int
    next_start: int | None
    end: int | None
    freeze_end: int | None
    issues: tuple[str, ...]

    def classify(self, tick, rate):
        if tick == self.start or tick == self.end:
            return _unassigned("boundary")
        if self.end is None:
            return _unassigned("unresolved")
        if tick > self.end:
            return _unassigned("outside")
        delta = None if self.freeze_end is None else tick - self.freeze_end
        phase = "unknown"
        if delta is not None:
            phase = "before_freeze_end" if delta < 0 else "from_freeze_end"
        return {
            "window": self.index,
            "status": "inside",
            "phase": phase,
            "offset_ticks": delta,
            "offset_seconds": None
            if delta is None or rate is None
            else round(delta / rate, 6),
        }


def _unassigned(status):
    return {
        "window": None,
        "status": status,
        "phase": "unknown",
        "offset_ticks": None,
        "offset_seconds": None,
    }


class WindowIndex:
    """Use half-open search buckets and require strict, unambiguous bounds."""

    def __init__(self, markers):
        counts = Counter(m["tick"] for m in markers if m["type"] == "round_start")
        self.starts = sorted(counts)
        self.windows = []
        self.boundaries = set(self.starts)
        ends = [[] for _ in self.starts]
        freezes = [[] for _ in self.starts]
        for m in markers:
            tick = m["tick"]
            i = bisect_right(self.starts, tick) - 1
            if m["type"] == "round_end":
                self.boundaries.add(tick)
                if i >= 0:
                    ends[i].append(tick)
            elif i >= 0 and m["type"] == "round_freeze_end":
                freezes[i].append(tick)

        for i, start in enumerate(self.starts):
            following = self.starts[i + 1] if i + 1 < len(self.starts) else None
            issues = []
            if counts[start] > 1:
                issues.append("duplicate_start")
            if len(ends[i]) != 1:
                issues.append("multiple_ends" if ends[i] else "missing_end")
            elif ends[i][0] <= start:
                issues.append("end_on_start")
            end = None if issues else ends[i][0]
            freeze = None
            if len(freezes[i]) != 1:
                issues.append("multiple_freezes" if freezes[i] else "missing_freeze")
            elif end is not None:
                if freezes[i][0] < end:
                    freeze = freezes[i][0]
                else:
                    issues.append("freeze_at_or_after_end")
            self.windows.append(
                Window(i + 1, start, following, end, freeze, tuple(issues))
            )

    def classify(self, tick, rate):
        if tick in self.boundaries:
            return _unassigned("boundary")
        i = bisect_right(self.starts, tick) - 1
        if i < 0:
            return _unassigned("outside" if self.starts else "unresolved")
        return self.windows[i].classify(tick, rate)
