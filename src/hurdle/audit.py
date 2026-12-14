"""Audit one selected return series against the recorded trial population."""

import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass

import numpy as np
from numpy.typing import ArrayLike

from . import stats
from .ledger import Ledger


@dataclass(frozen=True)
class AuditResult:
    T: int
    n_trials: int
    selected: str
    col: int
    sr: float
    sr0: float
    dsr: float
    pbo: float | None
    hc: float
    t: float
    cost: float
    turnover: float
    hs: float
    V: float
    skew: float
    kurt: float
    srs: list[float]
    verdict: str
    note: str
    warnings: tuple[str, ...]
    pbo_trials: int
    min_dsr: float
    max_pbo: float
    selection_note: str

    def to_dict(self) -> dict:
        return asdict(self)


def audit(
    X: ArrayLike,
    select: str = "best",
    turnover: float = 0.35,
    hs_bps: float = 2.0,
    *,
    names: Sequence[str] | None = None,
    ledger: Ledger | None = None,
    min_dsr: float = 0.95,
    max_pbo: float = 0.5,
) -> AuditResult:
    x = stats.validated(X)
    T, M = x.shape
    labels = (
        list(names) if names is not None else [f"trial_{i + 1:03}" for i in range(M)]
    )
    if len(labels) != M or len(set(labels)) != M:
        raise ValueError("expected one unique name per column")
    if not (0 <= min_dsr <= 1 and 0 <= max_pbo <= 1):
        raise ValueError("thresholds must be between 0 and 1")
    cost = stats.cost_drag(turnover, hs_bps)
    sharpes = x.mean(0) / x.std(0, ddof=1)
    j = int(sharpes.argmax()) if select == "best" else labels.index(select)
    sr = float(sharpes[j])
    pbo_x = x
    if ledger is not None:
        entries = ledger.entries()
        if not entries:
            raise ValueError("empty ledger: log trials first")
        sharpes = np.array([e.sr_pp for e in entries])
        pbo_x = ledger.matrix(T, entries)
    N = len(sharpes)
    V = float(sharpes.var(ddof=1)) if N > 1 else 0.0
    s0 = stats.sr0(N, V)
    sk, ku = stats.moments(x[:, j])
    d = stats.dsr(sr, T, s0, sk, ku)
    count = pbo_x.shape[1]
    pbo = stats.pbo_cscv(pbo_x) if count >= 2 else None
    warnings = []
    if N == 1:
        warnings.append("N=1: nothing deflated. Log every idea you try.")
    elif pbo is None:
        warnings.append(
            f"PBO n/a: {count} ledger trials match T={T}. Gate uses DSR only."
        )
    passed = d >= min_dsr and (pbo is None or pbo <= max_pbo)
    note = (
        f"edge survives deflation at N={N}"
        if passed
        else (
            "edge indistinguishable from luck"
            if d < 0.75 or (pbo is not None and pbo > 0.50)
            else "close, but not enough evidence yet"
        )
    )
    ann = math.sqrt(stats.ANN)
    return AuditResult(
        T,
        N,
        labels[j],
        j,
        sr * ann,
        s0 * ann,
        d,
        pbo,
        max(0.0, (sr - s0) * ann),
        sr * math.sqrt(T),
        cost,
        turnover,
        hs_bps,
        V,
        sk,
        ku,
        (sharpes * ann).tolist(),
        "SURVIVED" if passed else "COOKED",
        note,
        tuple(warnings),
        count,
        min_dsr,
        max_pbo,
        f"best of {M}, in-sample" if select == "best" else "selected by name",
    )
