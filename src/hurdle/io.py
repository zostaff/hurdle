"""Read rectangular daily simple-return columns without dropping observations."""

import csv
from dataclasses import dataclass
from pathlib import Path

from .stats import Array, validated


@dataclass
class Tape:
    x: Array
    names: list[str]
    dates: list[str] | None


def read_csv(path: Path, prefix: str = "trial") -> Tape:
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)
        header = next(reader, [])
        offset = int(header[:1] == ["date"])
        names = [
            s.strip() or f"{prefix}_{i + 1:03}" for i, s in enumerate(header[offset:])
        ]
        if not names or len(set(names)) != len(names):
            raise ValueError("expected unique trial column headers")
        try:
            list(map(float, names))
        except ValueError:
            pass
        else:
            raise ValueError("expected a header row before numeric returns")
        dates = [] if offset else None
        rows = []
        for i, row in enumerate(reader, 2):
            if len(row) != len(header):
                raise ValueError(f"ragged CSV at row {i}")
            try:
                rows.append(list(map(float, row[offset:])))
            except ValueError as exc:
                raise ValueError(f"invalid numeric return at row {i}") from exc
            if dates is not None:
                dates.append(row[0])
    return Tape(validated(rows), names, dates)
