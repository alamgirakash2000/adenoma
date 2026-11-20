"""Constructed examples that check the core calculations.

These are not dataset findings. Run: python -m pytest tests -q
(or python tests/test_core.py)
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import core  # noqa: E402

TOL = 1e-9


def test_runs_roundtrip():
    f = np.array([5, 1, 2, 3, 9, 10, 3])
    runs = core.to_runs(f)
    assert runs.tolist() == [[1, 3], [5, 5], [9, 10]]
    assert core.from_runs(runs).tolist() == [1, 2, 3, 5, 9, 10]


def test_single_positive_frame():
    # One frame at 30 fps is kept by 1-fps sampling with probability 1/30.
    assert abs(core.retain_prob([100], 30, 1) - 1 / 30) < TOL
    assert abs(core.retain_prob([100], 30, 10) - 10 / 30) < TOL


def test_long_continuous_episode():
    # Two seconds of continuous view is always kept at 1 fps or faster.
    ep = np.arange(300, 360)
    for r in (1, 2, 5, 10):
        assert core.retain_prob(ep, 30, r) == 1.0


def test_native_rate_keeps_everything():
    assert core.retain_prob([7], 25, 25) == 1.0
    assert core.retain_prob([7], 29.97, 30) == 1.0


def test_contiguous_run_matches_formula():
    # For an uninterrupted run, exact loss equals max(0, 1 - r d).
    for fps in (25, 29.97, 50):
        for n in (1, 3, 7, 12):
            ep = np.arange(1000, 1000 + n)
            for r in (1, 2, 5, 10):
                exact = core.loss_prob(ep, fps, r)
                assert abs(exact - core.formula_loss(n / fps, r)) < 1e-9


def test_noninteger_rate_ratio_exact_vs_grid():
    rng = np.random.default_rng(0)
    for fps in (29.97, 25.0, 59.94):
        for _ in range(20):
            start = int(rng.integers(0, 5000))
            frames = np.unique(start + rng.integers(0, 40, size=8))
            for r in (1, 2, 5, 10):
                exact = core.retain_prob(frames, fps, r)
                grid = core.retain_prob_grid(frames, fps, r, 4000)
                assert abs(exact - grid) < 2e-3, (fps, r, exact, grid)


def test_bridged_gap_frames_stay_negative():
    # Frames 0-2 and 6-8 at 30 fps with a 3-frame (0.1 s) gap form one
    # episode under a 0.2 s tolerance, but the gap frames are not positive.
    frames = np.array([0, 1, 2, 6, 7, 8])
    eps = core.split_episodes(frames, 30, 0.2)
    assert len(eps) == 1 and eps[0].tolist() == frames.tolist()
    assert len(core.split_episodes(frames, 30, 0.0)) == 2
    assert abs(core.span_s(eps[0], 30) - 0.3) < TOL
    assert abs(core.visible_s(eps[0], 30) - 0.2) < TOL
    # The second run starts exactly one 5-fps period (6 frames) after the
    # first, so both runs are kept by the same phases: loss is one half.
    exact_loss = core.loss_prob(eps[0], 30, 5)
    assert abs(exact_loss - 0.5) < 1e-9
    # The simple formula on span or on visible time understates this loss.
    assert core.formula_loss(0.3, 5) == 0.0
    assert core.formula_loss(0.2, 5) == 0.0
    # If gap frames were wrongly treated as positive, loss would vanish.
    assert core.loss_prob(np.arange(0, 9), 30, 5) == 0.0


def test_formula_is_lower_bound_on_loss():
    rng = np.random.default_rng(1)
    for _ in range(200):
        fps = float(rng.choice([25, 29.97, 50]))
        frames = np.unique(rng.integers(0, 60, size=int(rng.integers(1, 15))))
        for r in (1, 2, 5, 10):
            exact = core.loss_prob(frames, fps, r)
            assert exact >= core.formula_loss(frames.size / fps, r) - 1e-9
            span = (frames[-1] - frames[0] + 1) / fps
            assert exact >= core.formula_loss(span, r) - 1e-9


def test_episode_between_samples_delay():
    # At 1 fps and 30 fps a single positive frame at 0.5 s is selected only
    # for phases in (14/30, 15/30]. Other phases never select it.
    d = core.first_capture_delay_grid([15], 15, 30, 1, 3000)
    kept = ~np.isnan(d)
    assert abs(kept.mean() - 1 / 30) < 1e-3
    assert np.allclose(d[kept], 0.0)


def test_delay_reaches_later_episode():
    # First view is one frame, a second long view starts 2 s later.
    frames = np.concatenate(([0], np.arange(60, 120)))
    d = core.first_capture_delay_grid(frames, 0, 30, 1, 3000)
    assert np.isnan(d).sum() == 0
    assert abs((d == 0).mean() - 1 / 30) < 1e-3
    assert d.max() <= 3.0 + 1e-9


def test_shared_clock_matches_single_lesion_and_union():
    import analysis_extra as X
    runs, fps = core.to_runs(np.arange(100, 110)).tolist(), 30
    for r in (1, 2, 5):
        single = X.any_lost_shared_clock([runs], [fps], r, 6000)
        assert abs(single - core.loss_prob(np.arange(100, 110), fps, r)) < 2e-3
    # two views exactly one period apart are lost together, so the chance that
    # at least one is lost equals the chance for one of them
    a = core.to_runs([0]).tolist()
    b = core.to_runs([30]).tolist()
    both = X.any_lost_shared_clock([a, b], [30, 30], 1, 6000)
    assert abs(both - (1 - 1 / 30)) < 2e-3
    # two views half a period apart: lost together never overlaps, union is larger
    c = core.to_runs([15]).tolist()
    either = X.any_lost_shared_clock([a, c], [30, 30], 1, 6000)
    assert abs(either - 1.0) < 2e-3


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
