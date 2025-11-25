"""Parsing and comparator factory for flexible --sort strings.

Sort spec grammar (informal):
  - A series of single-letter keys, optionally prefixed by '-' for reverse.
  - Keys:
      w = word count
      d = date (mtime)
      s = size (bytes)
      i = indent / depth
      n = name (basename)
      p = path (display path)
  - Examples:
      "w"     -> word count ascending
      "-w"    -> word count descending
      "wi"    -> word count, then indent
      "i-sd"  -> indent (asc), then size (desc), then date (asc)
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime


# one spec item
@dataclass(frozen=True)
class SortSpec:
    key: str
    reverse: bool = False


def parse_sort_spec(spec: str) -> list[SortSpec]:
    """Parse a spec string like 'wi-sd' into [SortSpec(...), ...]."""
    specs: list[SortSpec] = []
    if not spec:
        return specs
    negate = False
    for ch in spec:
        if ch == "-":
            negate = True
            continue
        if ch.isspace():
            continue
        specs.append(SortSpec(key=ch, reverse=negate))
        negate = False
    return specs


def _safe_num(v: int | None) -> float:
    """Normalize numeric values; treat None as -inf so that present numbers sort after absent ones."""
    if v is None:
        return float("-inf")
    return float(v)


def make_comparator(specs: Iterable[SortSpec]) -> Callable[[object, object], int]:
    """
    Return a comparator function suitable for cmp_to_key, that compares two
    *display records*.

    A display record is an object with attributes used below:
      - .is_dir: bool
      - .name: basename string
      - .path: full display path string (parent_path + name)
      - .size_bytes: int
      - .word_count: int | None
      - .mtime: datetime
      - .depth: int
    """
    specs = list(specs)

    def _cmp(a, b) -> int:
        for s in specs:
            key = s.key
            rev = -1 if s.reverse else 1

            va: float | str
            vb: float | str

            if key == "w":
                va = _safe_num(a.word_count)
                vb = _safe_num(b.word_count)
            elif key == "s":
                va = float(a.size_bytes)
                vb = float(b.size_bytes)
            elif key == "d":
                # compare timestamps (seconds resolution ok)
                ta = a.mtime.timestamp() if isinstance(a.mtime, datetime) else 0.0
                tb = b.mtime.timestamp() if isinstance(b.mtime, datetime) else 0.0
                va, vb = float(ta), float(tb)
            elif key == "i":
                va, vb = float(a.depth), float(b.depth)
            elif key == "n":
                va, vb = (a.name or "").lower(), (b.name or "").lower()
            elif key == "p":
                va, vb = (a.path or "").lower(), (b.path or "").lower()
            else:
                # unknown key -> fallback to name
                va, vb = (a.name or "").lower(), (b.name or "").lower()

            # numeric comparison
            if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                if va < vb:
                    return -1 * rev
                if va > vb:
                    return 1 * rev
            else:
                # string comparison
                if va < vb:  # type: ignore[operator]
                    return -1 * rev
                if va > vb:  # type: ignore[operator]
                    return 1 * rev
            # else equal -> continue to next spec
        return 0

    return _cmp
