"""Reproducible synthetic return tapes."""

import math
from pathlib import Path

import numpy as np

from .stats import Array

TAPES = {
    "best_of_144_noise": ("noise", 6),
    "pairs_real_edge": ("edge", 6),
    "trend_mild_edge": ("mild", 8),
}


def make_tape(
    kind: str, seed: int, T: int = 504, M: int = 144, sig: float = 0.01
) -> Array:
    rng = np.random.default_rng(seed)
    X = rng.standard_normal((T, M)) * sig
    if kind == "edge":
        X[:, rng.integers(M)] += (3.4 / math.sqrt(252)) * sig
    elif kind == "mild":
        X[:, rng.integers(M)] += (2.2 / math.sqrt(252)) * sig
    elif kind != "noise":
        raise ValueError("unknown synthetic tape")
    return X


def write_tape(path: Path, x: Array) -> None:
    header = ",".join(f"trial_{i + 1:03}" for i in range(x.shape[1]))
    np.savetxt(path, x, delimiter=",", fmt="%.17g", header=header, comments="")
