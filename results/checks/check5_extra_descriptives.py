"""Extra descriptive numbers for REPORT.md that the pipeline does not print.

Uses only saved pipeline outputs (no new definitions):
- results/lesion_level_results.csv
- results/bootstrap_replicates.csv (same 2,000 stratified resamples as all CIs)
- data/derived/lesions.json (duplicate-box lesions)

Reports, for adenomas (AD) and hyperplastic polyps (HP):
1. first appearances with an internal unannotated gap (span > visible time)
2. first appearance is the longest episode (time_to_longest_s == 0)
3. first appearance share of total visible time (median, IQR)
4. exact loss minus duration-only prediction (mean, percentage points) with
   a paired 95% CI from the saved bootstrap replicates, lesions with a gap
   > 0.1 pp, and the largest single-lesion gap
5. lesions with any loss at 1 frame/s: uid, fps, span, visible, loss, prediction
6. delay > 1 s probability and probability never captured (whole recording)
7. which lesions had duplicate lesion-frame boxes

Run from the project root:  python results/checks/check5_extra_descriptives.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RATES = [1, 2, 5, 10]


def iqr(x):
    x = np.asarray(x, float)
    return f"{np.median(x):.3f} ({np.quantile(x, .25):.3f} to {np.quantile(x, .75):.3f})"


def main():
    df = pd.read_csv(ROOT / "results" / "lesion_level_results.csv", dtype={"cohort": str})
    boot = pd.read_csv(ROOT / "results" / "bootstrap_replicates.csv")
    for grp in ("AD", "HP"):
        d = df[df.histology == grp]
        n = len(d)
        g = grp.lower()
        print(f"\n===== {grp} (n = {n})")
        gap = d.first_span_s_g02 - d.first_visible_s_g02
        k = int((gap > 1e-9).sum())
        print(f"1. first appearance with internal unannotated gap: {k} of {n} ({100 * k / n:.1f}%); "
              f"unannotated time in those: {iqr(gap[gap > 1e-9]) if k else 'NA'} s")
        k0 = int((d.n_episodes_g0 > 0).sum())
        diff0 = int((d.first_span_s_g0 < d.first_span_s_g02 - 1e-9).sum())
        print(f"   first appearance shorter under strict-continuous rule than 0.2 s rule: {diff0} of {n}")
        lng = int((d.time_to_longest_s <= 1e-9).sum())
        print(f"2. first appearance is the longest episode: {lng} of {n} ({100 * lng / n:.1f}%)")
        print(f"3. first-appearance share of total visible time, median (IQR): {iqr(d.first_share_of_visible)}")
        print(f"   first-appearance span / longest-episode span, median (IQR): "
              f"{iqr(d.first_span_s_g02 / d.longest_span_s)}")
        print(f"   lesions with a single episode in the whole recording (0.2 s rule): "
              f"{int((d.n_episodes_g02 == 1).sum())}")
        print("4. exact loss minus duration-only prediction (visible time):")
        for r in RATES:
            e = d[f"loss_r{r}_g02"] - d[f"fvis_r{r}"]
            es = d[f"loss_r{r}_g02"] - d[f"fspan_r{r}"]
            bd = boot[f"{g}_loss_r{r}"] - boot[f"{g}_fvis_r{r}"]
            lo, hi = np.nanpercentile(bd, [2.5, 97.5])
            ratio = (d[f"loss_r{r}_g02"].mean() / d[f"fvis_r{r}"].mean()) if d[f"fvis_r{r}"].mean() > 0 else np.nan
            print(f"   r={r:>2}: mean {100 * e.mean():.2f} pp (95% CI {100 * lo:.2f} to {100 * hi:.2f}); "
                  f"exact/prediction ratio {ratio:.3f}; lesions with gap > 0.1 pp: {int((e > 1e-3).sum())}; "
                  f"largest {100 * e.max():.1f} pp; vs span-based prediction mean {100 * es.mean():.2f} pp")
        print("5. lesions with any loss at 1 frame/s:")
        cols = ["uid", "fps", "size_mm", "site", "first_span_s_g02", "first_visible_s_g02",
                "n_episodes_g02", "loss_r1_g02", "fvis_r1", "loss_r2_g02", "fvis_r2"]
        at = d[d.loss_r1_g02 > 1e-9].sort_values("loss_r1_g02", ascending=False)[cols]
        print(at.round(3).to_string(index=False))
        print("6. probability first kept annotated frame comes > 1 s after first appearance (mean), "
              "and never kept anywhere in the recording (mean):")
        for r in RATES:
            print(f"   r={r:>2}: delay>1 s {100 * d[f'p_delay_gt1_r{r}'].mean():.1f}%; "
                  f"never {100 * d[f'p_never_r{r}'].mean():.2f}%; "
                  f"mean delay {d[f'delay_mean_r{r}'].mean():.3f} s, max {d[f'delay_mean_r{r}'].max():.2f} s")
        print(f"   native fps among {grp}: {d.fps.value_counts().to_dict()}")

    print("\n===== exact versus grid (10,000 phases), largest per rate over all 132 lesions")
    for r in RATES:
        print(f"   r={r:>2}: {(df[f'loss_r{r}_g02'] - df[f'gridloss_r{r}']).abs().max():.6f}")

    les = json.loads((ROOT / "data" / "derived" / "lesions.json").read_text())

    # Episodes before the longest episode (0.2 s rule), computed here from the
    # frame runs with plain Python (same rule as the protocol, no core import).
    print("\n===== episodes (0.2 s rule) that come before the longest episode")
    for grp in ("AD", "HP"):
        before = []
        for x in les:
            if x["histology"] != grp:
                continue
            fr = sorted({i for a, b in x["runs"] for i in range(a, b + 1)})
            eps, cur = [], [fr[0]]
            for p, c in zip(fr, fr[1:]):
                if (c - p - 1) / x["fps"] > 0.2 + 1e-9:
                    eps.append(cur)
                    cur = []
                cur.append(c)
            eps.append(cur)
            spans = [e[-1] - e[0] + 1 for e in eps]
            before.append(spans.index(max(spans)))
        b = np.asarray(before)
        print(f"   {grp}: median {np.median(b):g} (IQR {np.quantile(b, .25):g} to {np.quantile(b, .75):g}), "
              f"range {b.min()} to {b.max()}; zero (first is longest) in {int((b == 0).sum())}")

    print("\n===== adenoma minus hyperplastic, extra paired differences from the saved replicates")
    for k, lab in [("neps_med", "episodes per lesion, median"), ("tlong_med", "time to longest, median s"),
                   ("vis_med", "visible time, median s"), ("totvis_med", "total visible time, median s")]:
        pt = df[df.histology == "AD"]
        pt_h = df[df.histology == "HP"]
        col = {"neps_med": "n_episodes_g02", "tlong_med": "time_to_longest_s",
               "vis_med": "first_visible_s_g02", "totvis_med": "total_visible_s"}[k]
        point = pt[col].median() - pt_h[col].median()
        bd = boot[f"ad_{k}"] - boot[f"hp_{k}"]
        lo, hi = np.nanpercentile(bd, [2.5, 97.5])
        print(f"   {lab}: {point:.2f} (95% CI {lo:.2f} to {hi:.2f})")

    dup =[(x["uid"], x["histology"], x["n_dup_lesion_frame"], x["n_box"]) for x in les
           if x["n_dup_lesion_frame"] > 0]
    print("\n===== lesions with duplicate lesion-frame boxes (uid, histology, duplicates, boxes):", dup)
    print("Other histologies (counted only):",
          df[~df.histology.isin(["AD", "HP"])].histology.value_counts().to_dict())


if __name__ == "__main__":
    main()
