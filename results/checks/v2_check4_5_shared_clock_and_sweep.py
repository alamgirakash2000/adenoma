"""Version 2, Steps 3.4 and 3.5.

3.4 Shared clock: for recordings with exactly one adenoma, the per-procedure
    probability (results/extra_recording_level.csv, 4,000 phases) equals that
    adenoma's exact lesion-level loss (results/lesion_level_results.csv) within 0.002.
3.5 Sweep: the X4 sweep values at 1, 2, 5 and 10 frames/s equal the primary values,
    per lesion (extra_lesion_level.csv vs lesion_level_results.csv) and as group
    means (extra_results.json vs results.json).

Run from the project root:  python results/checks/v2_check4_5_shared_clock_and_sweep.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "results"


def main():
    ok = True
    lev = pd.read_csv(R / "lesion_level_results.csv")
    ex = pd.read_csv(R / "extra_lesion_level.csv")
    rec = pd.read_csv(R / "extra_recording_level.csv")
    one = rec[rec.n_adenomas == 1]
    print(f"3.4 recordings with adenomas: {len(rec)}; with exactly one adenoma: {len(one)}")
    ad = lev[lev.histology == "AD"].set_index("video")
    worst = 0.0
    for r in (1, 2, 5, 10):
        diffs = [abs(row[f"any_lost_r{r}"] - ad.loc[row.video, f"loss_r{r}_g02"]) for _, row in one.iterrows()]
        worst = max(worst, max(diffs))
        print(f"  r={r:>2}: max |per-procedure - lesion-level| = {max(diffs):.6f}")
    r_ = worst <= 0.002
    ok &= r_
    print(f"  largest difference {worst:.6f} (limit 0.002) -> {'PASS' if r_ else 'FAIL'}")
    # extra: with more adenomas, per-procedure loss must be at least the largest single loss
    # and at most the sum of single losses
    lo_bad = hi_bad = 0
    for _, row in rec.iterrows():
        d = lev[(lev.video == row.video) & (lev.histology == "AD")]
        for r in (1, 2, 5, 10):
            v = row[f"any_lost_r{r}"]
            if v < d[f"loss_r{r}_g02"].max() - 0.002:
                lo_bad += 1
            if v > min(1, d[f"loss_r{r}_g02"].sum()) + 0.002:
                hi_bad += 1
    r_ = lo_bad == 0 and hi_bad == 0
    ok &= r_
    print(f"  all recordings: max single loss <= per-procedure <= sum of losses: "
          f"violations {lo_bad} below, {hi_bad} above -> {'PASS' if r_ else 'FAIL'}")

    print("\n3.5 sweep versus primary")
    m = lev.merge(ex, on="uid", suffixes=("", "_x"))
    for r in (1, 2, 5, 10):
        d = (m[f"loss_r{r}_g02"] - m[f"loss_r{r}"]).abs().max()
        r_ = d < 1e-12
        ok &= r_
        print(f"  r={r:>2}: per-lesion max |primary - sweep| = {d:.2e} over {len(m)} lesions "
              f"-> {'PASS' if r_ else 'FAIL'}")
    P = json.loads((R / "results.json").read_text())["raw"]
    X = json.loads((R / "extra_results.json").read_text())["raw"]
    for g in ("ad", "hp"):
        for r in (1, 2, 5, 10):
            d = abs(P[f"{g}_loss_r{r}"] - X[f"{g}_loss_r{r}"])
            r_ = d < 1e-12
            ok &= r_
            print(f"  {g} mean r={r:>2}: primary {P[f'{g}_loss_r{r}']:.6f} sweep {X[f'{g}_loss_r{r}']:.6f} "
                  f"-> {'PASS' if r_ else 'FAIL'}")
    # first-view duration in extra file equals primary
    d = (m.first_span_s_g02 - m.first_span_s).abs().max()
    print(f"  first-view duration, max |primary - extra| = {d:.2e}")
    ok &= d < 1e-12
    print("OVERALL:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
