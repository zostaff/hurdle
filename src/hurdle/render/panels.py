"""Analytic panel grids. The luck model uses V=1/T and Gaussian moments."""

from dataclasses import dataclass

import numpy as np

from hurdle.audit import AuditResult
from hurdle.stats import (
    ANN,
    Array,
    cost_drag,
    dsr_theory,
    required_sharpe,
    sr0_ann_theory,
)


@dataclass
class Panel:
    title: str
    x: Array
    y: Array
    values: Array
    vmax: float
    contours: tuple[int, ...]
    xlabel: str
    ylabel: str
    marker: tuple[float, float]
    caption: str


def heatmaps(a: AuditResult, width: int = 96, height: int = 60) -> list[Panel]:
    logs = np.linspace(0.3, 5, width)
    years = np.linspace(0.5, 10, height)
    ideas = np.maximum(2, np.rint(10**logs).astype(int))
    base = np.array([sr0_ann_theory(n, ANN) for n in ideas])
    days = np.linspace(20, 1000, width)
    targets = np.linspace(1.5, 4, height)
    turnovers = np.linspace(0.02, 1, width)
    spreads = np.linspace(0.5, 10, height)
    return [
        Panel(
            "Luck hurdle: best Sharpe from zero-edge ideas",
            logs,
            years,
            base[None, :] / np.sqrt(years[:, None]),
            6,
            (2, 3, 4),
            "log10(ideas)",
            "years of data",
            (np.log10(a.n_trials), a.T / ANN),
            f"SR0 {sr0_ann_theory(a.n_trials, a.T):.2f} @ N={a.n_trials}, {a.T / ANN:g}y",
        ),
        Panel(
            "Sharpe needed on clean forward data",
            days,
            targets,
            targets[:, None] * np.sqrt(ANN / days),
            8,
            (2, 4),
            "trading days",
            "target t-stat",
            (a.T, 3),
            f"t=3 @ {a.T}d → SR {required_sharpe(3, a.T):.2f}",
        ),
        Panel(
            "Spread cost drag, % of book per year",
            turnovers,
            spreads,
            2 * turnovers * spreads[:, None] * ANN / 100,
            50,
            (5, 10, 25),
            "daily turnover",
            "half-spread (bps)",
            (a.turnover, a.hs),
            f"{a.turnover:g} · {a.hs:g} bps → {cost_drag(a.turnover, a.hs):.2f}%",
        ),
    ]


def surface(
    T: int, width: int, height: int, low: float = 0.5, high: float = 4.0
) -> tuple[Array, Array, Array]:
    logs = np.linspace(1, 5, width)
    sr = np.linspace(low, high, height)
    z = np.array([[dsr_theory(v, round(10**n), T) for n in logs] for v in sr])
    return logs, sr, z
