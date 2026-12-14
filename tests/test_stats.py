import numpy as np
import pytest

from hurdle.stats import (
    dsr,
    dsr_theory,
    pbo_cscv,
    required_sharpe,
    sharpe_to_pass,
    sr0_ann_theory,
)


def test_theory() -> None:
    assert sr0_ann_theory(144, 504) == pytest.approx(1.8783131559675919, abs=1e-9)
    for n, v in zip([10, 100, 1000, 10000], [1.1134, 1.7894, 2.3017, 2.7299]):
        assert sr0_ann_theory(n, 504) == pytest.approx(v, abs=0.001)
    for t, v in [(252, 2.6563), (1260, 1.1879)]:
        assert sr0_ann_theory(144, t) == pytest.approx(v, abs=0.001)
    for sr, v in [(2, 0.5679833309434701), (3, 0.94188168), (4, 0.9984165926308354)]:
        assert dsr_theory(sr, 144) == pytest.approx(v, abs=1e-9, rel=0)
    assert sharpe_to_pass(144, 504) == pytest.approx(3.0533, abs=0.001)
    assert required_sharpe(3, 504) == pytest.approx(2.12132, abs=1e-6)
    assert dsr_theory(3, 100) > dsr_theory(3, 144) > dsr_theory(2, 144)
    assert dsr(0.2, 504, 0.04, 0) > dsr(0.2, 504, 0.04, -1)


def test_pbo() -> None:
    values = []
    for seed in range(20):
        x = np.random.default_rng(seed).normal(size=(160, 8))
        values.append(pbo_cscv(x))
    assert 0.35 <= np.mean(values) <= 0.65
    x[:, 0] += 1
    assert pbo_cscv(x) == pbo_cscv(x[:, ::-1]) < 0.2
    assert pbo_cscv(x[:, :1]) is None
