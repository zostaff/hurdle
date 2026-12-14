import numpy as np
from rich.text import Text

from hurdle import audit
from hurdle.render.palette import bar, plasma, sparkline
from hurdle.render.telemetry import ansi_panels


def test_render() -> None:
    assert plasma(0) == (13, 8, 135) and plasma(1) == (240, 249, 33)
    assert len(sparkline(range(100), 64)) == 64
    assert bar(0.33, plain=True).plain.count("#") == round(0.33 * 40)
    rows = ansi_panels(audit(np.random.default_rng(2).normal(size=(100, 3))), False)
    assert len(rows) == 24
    assert all(isinstance(row, Text) and row.cell_len == 102 for row in rows)
