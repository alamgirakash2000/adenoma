"""Version 2, extra checks behind REPORT_v2.md (not required by the task).

1. Effect of the phase-numbering fix: phase at the first view of every adenoma and
   hyperplastic polyp under the corrected mapping (CSV frame k = 0-based frame k - 1)
   versus the original code's mapping (k = k). Label of the first frame only.
2. Adenomas first seen during insertion: list with first-view duration, minutes to
   the first withdrawal view, and loss at 1 frame/s.
3. Rate sweep: lesions whose loss rises between two higher rates (non-monotone
   steps), and the raw adenoma means at 3, 4, 5 frames/s.
4. First view counted from a 1% box: why it is shorter than the primary first view
   (number of conspicuous views, how many conspicuous first views are split by the
   threshold), per-lesion comparison of loss at 1 frame/s.
5. Box size at first frame for adenomas first seen in insertion versus withdrawal.

Run from the project root:  python results/checks/v2_check7_phase_fix_and_details.py
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
WD = {"ceacum", "cecum", "caecum", "ileum", "ascending", "transverse", "descending", "sigmoid", "rectum"}
NUM = re.compile(r"_(\d+)(?:\.0+)?\.(?:jpg|jpeg|png)$", re.I)


def ph(label):
    return "insertion" if label == "insertion" else "withdrawal" if label in WD else \
        "outside" if label == "outside" else "unknown"


def main():
    lesions = json.loads((ROOT / "data" / "derived" / "lesions.json").read_text())
    ex = pd.read_csv(ROOT / "results" / "extra_lesion_level.csv")
    lev = pd.read_csv(ROOT / "results" / "lesion_level_results.csv")
    X = json.loads((ROOT / "results" / "extra_results.json").read_text())

    print("1. phase-numbering fix: first-frame phase, corrected vs original mapping")
    cache, changed = {}, []
    for L in lesions:
        if L["histology"] not in ("AD", "HP"):
            continue
        v = L["video"]
        if v not in cache:
            d = pd.read_csv(ROOT / "data" / "raw" / "phase" / f"{v}.csv")
            k = d.frame_filename.astype(str).str.extract(NUM)[0].astype(int)
            cache[v] = dict(zip(k, d.GT.astype(str).str.strip().str.lower()))
        first = L["runs"][0][0]
        new, old = ph(cache[v].get(first + 1, "")), ph(cache[v].get(first, ""))
        if new != old:
            changed.append((L["uid"], old, new))
    print(f"   lesions whose first-frame phase differs between mappings: {len(changed)} {changed}")
    for uid, _, _ in changed:
        r = ex.set_index("uid").loc[uid]
        print(f"   {uid}: histology {r.histology}, first annotated frame {[l for l in lesions if l['uid'] == uid][0]['runs'][0][0]}, "
              f"pipeline phase_first_view '{r.phase_first_view}' (the original code would have fallen back to the "
              f"most common known label of the view, which is the rule for an unknown first frame)")
    print("   phase_index_base per recording:",
          pd.Series({v: i.get("phase_index_base") for v, i in X["phase_files"].items()}).value_counts().to_dict())

    print("\n2. adenomas first seen during insertion")
    a = ex[(ex.histology == "AD") & (ex.phase_first_view == "insertion")]
    print(a[["uid", "size_mm", "region", "first_span_s", "wd_time_from_first_view_min", "wd_first_span_s",
             "loss_r1", "wd_loss_r1", "box_area_first_frame_pct"]].round(3).to_string(index=False))
    h = ex[(ex.histology == "HP")]
    print(f"   hyperplastic first seen in insertion: {(h.phase_first_view == 'insertion').sum()} of {len(h)}")
    ad = ex[ex.histology == "AD"]
    print(f"   adenomas whose first withdrawal view is their first view: {int(ad.wd_is_first_view.sum())} of "
          f"{int(ad.wd_is_first_view.notna().sum())}")
    print(f"   adenomas with no annotated frame during withdrawal: {int(ad.wd_first_span_s.isna().sum())}")

    print("\n3. rate sweep")
    rates = X["settings"]["sweep_rates"]
    for g in ("AD", "HP"):
        d = ex[ex.histology == g]
        steps = []
        for _, r in d.iterrows():
            for r1, r2 in zip(rates, rates[1:]):
                if r[f"loss_r{r2:g}"] > r[f"loss_r{r1:g}"] + 1e-9:
                    steps.append((r.uid, r1, round(r[f"loss_r{r1:g}"], 4), r2, round(r[f"loss_r{r2:g}"], 4),
                                  round(r.first_span_s, 3), round(r.first_visible_s, 3)))
        print(f"   {g}: loss rises with rate in {len(steps)} lesion-steps: {steps}")
    print("   adenoma raw means 3/4/5/6/8 fps:",
          [round(X['raw'][f'ad_loss_r{r:g}'], 5) for r in (3, 4, 5, 6, 8)],
          "| minrate 1%:", X["raw"]["ad_minrate_1pct"], "5%:", X["raw"]["ad_minrate_5pct"],
          "| hp minrate 1%:", X["raw"]["hp_minrate_1pct"], "5%:", X["raw"]["hp_minrate_5pct"])

    print("\n4. first view counted once the box covers 1% of the screen (adenomas)")
    m = ad.merge(lev[["uid", "first_span_s_g02", "loss_r1_g02"]], on="uid")
    print(f"   conspicuous first view shorter than primary first view: "
          f"{int((m.conspic_a10_span_s < m.first_span_s_g02 - 1e-9).sum())} of {len(m)}; "
          f"longer: {int((m.conspic_a10_span_s > m.first_span_s_g02 + 1e-9).sum())}")
    print(f"   conspicuous first view starts at the first annotated frame (delay 0): "
          f"{int((m.conspic_a10_delay_s == 0).sum())}; starts after the primary first view ended: "
          f"{int((m.conspic_a10_delay_s > m.first_span_s_g02).sum())}")
    print(f"   loss at 1 fps higher with 1% rule: {int((m.conspic_a10_loss_r1 > m.loss_r1_g02 + 1e-9).sum())}, "
          f"lower: {int((m.conspic_a10_loss_r1 < m.loss_r1_g02 - 1e-9).sum())}")
    print(f"   conspicuous first view under 1 s: {int((m.conspic_a10_span_s < 1).sum())} of {len(m)} "
          f"(primary {int((m.first_span_s_g02 < 1).sum())})")
    for t in ("a5", "a10", "a20"):
        s = m[f"conspic_{t}_span_s"]
        print(f"   {t}: conspicuous first views < 0.1 s {int((s < 0.1).sum())}, single frame "
              f"{int((np.round(s * m.fps) == 1).sum())}, < 0.2 s {int((s < 0.2).sum())}, < 1 s {int((s < 1).sum())}")
        print(f"   {t}: median conspicuous first view {m[f'conspic_{t}_span_s'].median():.2f} s, "
              f"mean loss 1 fps {100 * m[f'conspic_{t}_loss_r1'].mean():.1f}%, "
              f"2 fps {100 * m[f'conspic_{t}_loss_r2'].mean():.1f}%, "
              f"5 fps {100 * m[f'conspic_{t}_loss_r5'].mean():.1f}%, 10 fps {100 * m[f'conspic_{t}_loss_r10'].mean():.1f}%")

    print("\n5. box size and position by phase at first view (adenomas)")
    for p in ("insertion", "withdrawal"):
        d = ad[ad.phase_first_view == p]
        print(f"   {p} (n = {len(d)}): first-frame box median {d.box_area_first_frame_pct.median():.2f}% "
              f"(IQR {d.box_area_first_frame_pct.quantile(.25):.2f}-{d.box_area_first_frame_pct.quantile(.75):.2f}), "
              f"first view median {d.first_span_s.median():.2f} s, loss 1 fps {100 * d.loss_r1.mean():.1f}%")
    print(f"   adenoma first-frame box below 1% of screen: {int((ad.box_area_first_frame_pct < 1).sum())} of {len(ad)}; "
          f"median ratio longest/first {np.median(ad.box_area_longest_view_pct / ad.box_area_first_frame_pct):.1f}")
    hp = ex[ex.histology == "HP"]
    print(f"   hyperplastic first-frame box median {hp.box_area_first_frame_pct.median():.2f}% "
          f"(IQR {hp.box_area_first_frame_pct.quantile(.25):.2f}-{hp.box_area_first_frame_pct.quantile(.75):.2f}); "
          f"longest view {hp.box_area_longest_view_pct.median():.2f}%")


if __name__ == "__main__":
    main()
