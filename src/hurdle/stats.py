"""Selection-adjusted Sharpe (Bailey & López de Prado, 2014) and CSCV (2015)."""

import itertools
import math
from functools import lru_cache
from statistics import NormalDist

import numpy as np
from numpy.typing import ArrayLike, NDArray

ANN = 252
G = 0.5772156649015329
ND = NormalDist()
Array = NDArray[np.float64]


def validated(x: ArrayLike) -> Array:
    """Return a finite T-by-N matrix with estimable trial Sharpes."""
    a = np.asarray(x, dtype="<f8")
    if a.ndim == 1:
        a = a[:, None]
    if a.ndim != 2 or not a.shape[1] or len(a) < 60:
        raise ValueError("expected at least 60 bars and one trial")
    if not np.isfinite(a).all():
        raise ValueError("returns must be finite")
    if np.any(np.ptp(a, axis=0) == 0):
        raise ValueError("zero-variance trial")
    return a


def sr_pp(r: Array) -> float:
    return float(r.mean() / r.std(ddof=1))


def moments(r: Array) -> tuple[float, float]:
    z = (r - r.mean()) / r.std()
    return float((z**3).mean()), float((z**4).mean())


def sr0(N: int, V: float) -> float:
    """Expected maximum of N null Sharpes, with cross-trial variance V."""
    if N < 1 or V < 0 or not math.isfinite(V):
        raise ValueError(
            "expected positive trial count and finite nonnegative variance"
        )
    if N == 1:
        return 0.0
    # Normal symmetry avoids cancellation for large N.
    return -math.sqrt(V) * (
        (1 - G) * ND.inv_cdf(1 / N) + G * ND.inv_cdf(1 / (N * math.e))
    )


def dsr(sr: float, T: int, sr0: float, skew: float = 0.0, kurt: float = 3.0) -> float:
    """Phi((SR-SR0)/SE), using raw kurtosis and per-period Sharpes."""
    den = math.sqrt(max(1e-12, 1 - skew * sr + (kurt - 1) * sr**2 / 4))
    return ND.cdf((sr - sr0) * math.sqrt(T - 1) / den)


@lru_cache(maxsize=4)
def _membership(S: int) -> Array:
    groups = np.array(list(itertools.combinations(range(S), S // 2)))
    mask = np.zeros((len(groups), S))
    np.put_along_axis(mask, groups, 1.0, axis=1)
    return mask


def pbo_cscv(X: ArrayLike, S: int = 16) -> float | None:
    """Fraction of IS winners with complementary OOS rank/(N+1) <= 1/2."""
    x = validated(X)
    if x.shape[1] < 2:
        return None
    if S < 2 or S % 2 or S > min(20, len(x)):
        raise ValueError("CSCV requires an even block count between 2 and 20")
    n = len(x) // S
    blocks = x[: n * S].reshape(S, n, -1)
    mask = _membership(S)
    count = n * (S // 2)
    mean = (mask @ blocks.sum(1)) / count
    var = mask @ (blocks**2).sum(1) / count - mean**2
    scores = mean / np.sqrt(np.maximum(var, 1e-18))
    # Reversing the lexicographic combination list gives its complements.
    oos = scores[::-1]
    winners = oos[np.arange(len(mask)), scores.argmax(axis=1)]
    rank = (oos < winners[:, None]).sum(1) + 1
    w = rank / (x.shape[1] + 1)
    return float((np.log(w / (1 - w)) <= 0).mean())


def sr0_ann_theory(N: int, T: float) -> float:
    return sr0(max(N, 2), 1 / T) * math.sqrt(ANN)


def dsr_theory(sr_ann: float, N: int, T: int = 504) -> float:
    return dsr(sr_ann / math.sqrt(ANN), T, sr0(max(N, 2), 1 / T))


def sharpe_to_pass(N: int, T: int, target: float = 0.95) -> float:
    """Bisect the Gaussian DSR on annual Sharpe."""
    lo, hi = 0.0, 1.0
    while dsr_theory(hi, N, T) < target:
        hi *= 2
        if hi > 1e8:
            raise ValueError("DSR target out of range")
    for _ in range(60):
        mid = (lo + hi) / 2
        if dsr_theory(mid, N, T) < target:
            lo = mid
        else:
            hi = mid
    return hi


def required_sharpe(target_t: float, bars: float) -> float:
    return target_t * math.sqrt(ANN / bars)


def cost_drag(turnover: float, hs_bps: float) -> float:
    """Annual percent of book, both sides at the half-spread. Impact excluded."""
    if not all(math.isfinite(v) and v >= 0 for v in (turnover, hs_bps)):
        raise ValueError("turnover and half-spread must be finite and nonnegative")
    return 2 * turnover * hs_bps * ANN / 100
