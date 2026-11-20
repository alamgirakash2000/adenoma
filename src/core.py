"""Core lesion-timing and sampling calculations.

Conventions
- Frames are 0-based after normalization. Frame i is shown at time i / fps.
- A periodic schedule at rate r has times phi + k / r, k = 0, 1, 2, ...,
  anchored to the recording start, with phase phi uniform on [0, 1 / r).
- Each scheduled time t selects the first native frame at or after t,
  which is frame ceil(t * fps). Frame i is therefore selected exactly when
  some scheduled time falls in the interval ((i - 1) / fps, i / fps].
- A lesion is retained under a schedule when at least one selected frame is
  an annotated (positive) frame of the set being evaluated.

Because the set of phases that selects frame i is one interval of length
1 / fps taken modulo the sampling period, the probability that a set of
positive frames is retained equals the measure of the union of those
intervals modulo the period, divided by the period. This gives exact loss
probabilities without simulating phases.
"""
from __future__ import annotations

import math
import numpy as np

EPS = 1e-12


# ---------------------------------------------------------------- frames ---
def to_runs(frames) -> np.ndarray:
    """Sorted unique frame indices -> array of inclusive runs [[a, b], ...]."""
    f = np.unique(np.asarray(frames, dtype=np.int64))
    if f.size == 0:
        return np.zeros((0, 2), dtype=np.int64)
    breaks = np.where(np.diff(f) > 1)[0]
    starts = np.concatenate(([f[0]], f[breaks + 1]))
    ends = np.concatenate((f[breaks], [f[-1]]))
    return np.stack([starts, ends], axis=1)


def from_runs(runs) -> np.ndarray:
    runs = np.asarray(runs, dtype=np.int64).reshape(-1, 2)
    if runs.size == 0:
        return np.zeros(0, dtype=np.int64)
    return np.concatenate([np.arange(a, b + 1) for a, b in runs])


def split_episodes(frames, fps: float, gap_s: float) -> list[np.ndarray]:
    """Split positive frames into appearance episodes.

    Successive positive frames stay in one episode when the number of
    intervening non-positive frames, converted to seconds, is at most gap_s.
    gap_s = 0 gives strictly contiguous runs. Bridged frames are not added:
    each episode holds only its positive frames.
    """
    f = np.unique(np.asarray(frames, dtype=np.int64))
    if f.size == 0:
        return []
    neg_between = np.diff(f) - 1                     # negative frames in gap
    cut = neg_between / fps > gap_s + 1e-9
    idx = np.where(cut)[0]
    return np.split(f, idx + 1)


def span_s(ep: np.ndarray, fps: float) -> float:
    """Episode duration from first to last positive frame, inclusive."""
    return float((ep[-1] - ep[0] + 1) / fps)


def visible_s(ep: np.ndarray, fps: float) -> float:
    """Annotated visible time: number of positive frames / fps."""
    return float(ep.size / fps)


# -------------------------------------------------------------- sampling ---
def _phase_segments(frames, fps: float, rate: float) -> tuple[list, float]:
    """Union (mod period) of phase intervals that select any of the frames."""
    T = 1.0 / rate
    segs = []
    for a, b in to_runs(frames):
        lo, hi = (a - 1) / fps, b / fps            # (lo, hi] selects run a..b
        L = hi - lo
        if L >= T - EPS:
            return [(0.0, T)], T
        lo_m = math.fmod(lo, T)
        if lo_m < 0:
            lo_m += T
        if lo_m + L <= T + EPS:
            segs.append((lo_m, min(T, lo_m + L)))
        else:
            segs.append((lo_m, T))
            segs.append((0.0, lo_m + L - T))
    segs.sort()
    merged = []
    for s, e in segs:
        if merged and s <= merged[-1][1] + EPS:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    return merged, T


def retain_prob(frames, fps: float, rate: float) -> float:
    """Exact probability (over uniform phase) that sampling keeps >= 1 frame."""
    frames = np.asarray(frames)
    if frames.size == 0:
        return 0.0
    if rate >= fps - 1e-9:
        return 1.0
    merged, T = _phase_segments(frames, fps, rate)
    cover = sum(e - s for s, e in merged)
    return float(min(1.0, max(0.0, cover / T)))


def loss_prob(frames, fps: float, rate: float) -> float:
    return 1.0 - retain_prob(frames, fps, rate)


def formula_loss(duration_s: float, rate: float) -> float:
    """Idealized loss for one uninterrupted interval: max(0, 1 - r d)."""
    return float(max(0.0, 1.0 - rate * duration_s))


# ----------------------------------------------------- grid-based checks ---
def phases(rate: float, n: int) -> np.ndarray:
    """n evenly spaced phase midpoints on [0, 1 / rate)."""
    return (np.arange(n) + 0.5) / n / rate


def retain_prob_grid(frames, fps: float, rate: float, n: int) -> float:
    """Brute-force check: simulate n phases, map times to frames."""
    f = np.unique(np.asarray(frames, dtype=np.int64))
    if f.size == 0:
        return 0.0
    T = 1.0 / rate
    t0, t1 = (f[0] - 1) / fps, f[-1] / fps
    mask = np.zeros(f[-1] - f[0] + 1, dtype=bool)
    mask[f - f[0]] = True
    kept = 0
    ph_all = phases(rate, n)
    for start in range(0, n, 1000):                  # chunk to bound memory
        ph = ph_all[start:start + 1000]
        kmin = np.floor((t0 - ph) / T)
        width = int(np.max(np.ceil((t1 - ph) / T) - kmin)) + 2
        t = ph[:, None] + (kmin[:, None] + np.arange(width)[None, :]) * T
        valid = (t > t0) & (t <= t1 + EPS)
        idx = np.ceil(t * fps - 1e-9).astype(np.int64) - f[0]
        ok = valid & (idx >= 0) & (idx < mask.size)
        hit = np.zeros_like(ok)
        hit[ok] = mask[idx[ok]]
        kept += int(hit.any(axis=1).sum())
    return kept / n


def first_capture_delay_grid(frames, first_frame: int, fps: float,
                             rate: float, n: int) -> np.ndarray:
    """Delay (s) from first appearance to the first selected positive frame,
    for n evenly spaced phases. NaN when no positive frame is ever selected.
    """
    T = 1.0 / rate
    ph = phases(rate, n)
    delay = np.full(n, np.nan)
    todo = np.ones(n, dtype=bool)
    for a, b in to_runs(frames):
        if not todo.any():
            break
        lo, hi = (a - 1) / fps, b / fps
        k = np.floor((lo - ph[todo]) / T) + 1
        t = ph[todo] + k * T
        hit = t <= hi + EPS
        sel = np.ceil(t[hit] * fps - 1e-9)
        idx = np.where(todo)[0][hit]
        delay[idx] = (sel - first_frame) / fps
        todo[idx] = False
    return delay
