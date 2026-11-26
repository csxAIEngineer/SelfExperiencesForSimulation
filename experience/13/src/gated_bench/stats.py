"""Shared statistics used by every layer. Formulas are frozen."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable

import numpy as np


def clip01(x: float) -> float:
    if not np.isfinite(x):
        return float("nan")
    return float(min(1.0, max(0.0, x)))


def mean(x: Iterable[float]) -> float:
    arr = np.asarray(list(x), dtype=float)
    if arr.size == 0:
        return float("nan")
    return float(np.mean(arr))


def sd(x: Iterable[float], ddof: int = 1) -> float:
    arr = np.asarray(list(x), dtype=float)
    if arr.size <= ddof:
        return float("nan")
    return float(np.std(arr, ddof=ddof))


def pearson_r(x: Iterable[float], y: Iterable[float]) -> float:
    """Pearson r. A constant input is defined as r = 0, not NaN (protocol #1)."""
    xa = np.asarray(list(x), dtype=float)
    ya = np.asarray(list(y), dtype=float)
    if xa.size != ya.size or xa.size < 2:
        return float("nan")
    x_sd = float(np.std(xa, ddof=1))
    y_sd = float(np.std(ya, ddof=1))
    if x_sd == 0.0 or y_sd == 0.0:
        return 0.0
    xc = xa - xa.mean()
    yc = ya - ya.mean()
    return float((xc @ yc) / np.sqrt((xc @ xc) * (yc @ yc)))


def fisher_z_ci(r: float, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """95% Fisher-z CI for Pearson r. Undefined when n <= 3 or |r| > 1."""
    if n <= 3 or not np.isfinite(r) or abs(r) > 1.0:
        return (float("nan"), float("nan"))
    # Clip only the numerical edge |r|==1 so atanh is finite; report as a tight interval.
    r_clip = min(0.999999999999, max(-0.999999999999, r))
    z0 = np.arctanh(r_clip)
    se = 1.0 / np.sqrt(n - 3)
    lo = float(np.tanh(z0 - z * se))
    hi = float(np.tanh(z0 + z * se))
    return lo, hi


def ci_excludes_zero(ci: tuple[float, float]) -> bool:
    lo, hi = ci
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return False
    return (lo > 0.0) or (hi < 0.0)


@dataclass(frozen=True)
class BootstrapResult:
    point: float
    ci_low: float
    ci_high: float
    n_boot: int
    seed: int


def bootstrap_ci(
    values: np.ndarray,
    stat: Callable[[np.ndarray], float],
    n_boot: int = 1000,
    seed: int = 42,
    alpha: float = 0.05,
) -> BootstrapResult:
    """IID bootstrap over the first axis (usually persons / pid)."""
    rng = np.random.default_rng(seed)
    values = np.asarray(values)
    n = values.shape[0]
    point = float(stat(values))
    if n == 0:
        return BootstrapResult(point, float("nan"), float("nan"), n_boot, seed)
    draws = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        draws[b] = stat(values[idx])
    lo = float(np.nanquantile(draws, alpha / 2.0))
    hi = float(np.nanquantile(draws, 1.0 - alpha / 2.0))
    return BootstrapResult(point, lo, hi, n_boot, seed)


def paired_bootstrap_ci(
    x: np.ndarray,
    y: np.ndarray,
    stat: Callable[[np.ndarray, np.ndarray], float],
    n_boot: int = 1000,
    seed: int = 42,
    alpha: float = 0.05,
) -> BootstrapResult:
    """Pid-clustered bootstrap: resample people, keep their x/y pair together."""
    rng = np.random.default_rng(seed)
    x = np.asarray(x)
    y = np.asarray(y)
    n = x.shape[0]
    point = float(stat(x, y))
    if n == 0:
        return BootstrapResult(point, float("nan"), float("nan"), n_boot, seed)
    draws = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        draws[b] = stat(x[idx], y[idx])
    lo = float(np.nanquantile(draws, alpha / 2.0))
    hi = float(np.nanquantile(draws, 1.0 - alpha / 2.0))
    return BootstrapResult(point, lo, hi, n_boot, seed)
