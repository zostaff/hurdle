"""Linear RGB plasma stops and fixed-cell terminal primitives."""

from collections.abc import Iterable

import numpy as np
from rich.text import Text

STOPS = (
    (13, 8, 135),
    (75, 3, 161),
    (126, 3, 168),
    (168, 34, 150),
    (203, 70, 121),
    (229, 107, 93),
    (248, 148, 65),
    (253, 195, 40),
    (240, 249, 33),
)
GREEN = "#57d66b"
RED = "#ff5f56"
CYAN = "#56b6c2"
DIM = "#68707a"
BODY = "#d6dae0"


def plasma(x: float) -> tuple[int, int, int]:
    pos = max(0.0, min(1.0, x)) * (len(STOPS) - 1)
    i = min(int(pos), len(STOPS) - 2)
    a, b = STOPS[i : i + 2]
    return tuple(round(v + (w - v) * (pos - i)) for v, w in zip(a, b))


def color(x: float) -> str:
    return "#{:02x}{:02x}{:02x}".format(*plasma(x))


def sparkline(
    values: Iterable[float], width: int, plain: bool = False, by_position: bool = False
) -> Text:
    data = np.asarray(list(values), dtype=float)
    points = np.interp(np.linspace(0, len(data) - 1, width), np.arange(len(data)), data)
    levels = (points - points.min()) / (np.ptp(points) or 1)
    glyphs = "._:-=+*#" if plain else "▁▂▃▄▅▆▇█"
    out = Text()
    for i, level in enumerate(levels):
        out.append(
            glyphs[round(level * 7)],
            color(i / max(1, width - 1) if by_position else level),
        )
    return out


def bar(
    frac: float,
    plain: bool = False,
    tick: float | None = None,
    tick_color: str = "white",
) -> Text:
    out = Text()
    filled = round(max(0.0, min(1.0, frac)) * 40)
    for i in range(40):
        if tick is not None and i == min(39, round(tick * 40)):
            out.append("|" if plain else "│", tick_color)
        elif i < filled:
            out.append("#" if plain else "█", color(i / 39))
        else:
            out.append("." if plain else "█", "#181a21")
    return out
