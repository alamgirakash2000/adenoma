"""Exploratory analysis X7 (added after review, 2026-11-16): delay to the first chance
of seeing a lesion under periodic sampling.

For each lesion and each of N_PHASE_DELAY evenly spaced clock phases, the delay is the
time from the first annotated frame to the first annotated frame that sampling keeps,
in any view. At the native frame rate the delay is 0, so this is the delay that
sampling adds. Each lesion has equal weight. Reported per group and rate: median,
90th, 95th and 99th percentile and maximum of the pooled delays, the share above 1 and
3 s, and the median delay when the first view itself is lost. 95% intervals come from
2,000 bootstrap resamples of whole recordings stratified by clinical study (seed from
config; draws are separate from the main analysis).

Outputs: results/delay_results.json, results/delay_summary.md
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

import config as C
import core

RATES = C.PROCEDURE_RATES
GROUPS = {"ad": C.PRIMARY_CLASS, "hp": C.COMPARATOR_CLASS}


def lesion_delays(L):
    f = np.sort(core.from_runs(L["runs"]))
    fps, first = float(L["fps"]), int(f[0])
    e1 = core.split_episodes(f, fps, C.GAP_PRIMARY_S)[0]
    end1 = (int(e1[-1]) - first + 1) / fps          # end of the first view, s after onset
    return {r: core.first_capture_delay_grid(f, first, fps, r, C.N_PHASE_DELAY) for r in RATES}, end1


def stats(dl, ends):
    s = {}
    for r in RATES:
        d = np.concatenate([x[r] for x in dl])
        lost = np.concatenate([x[r][x[r] > e + 1e-9] for x, e in zip(dl, ends)])
        s[f"med_r{r}"] = float(np.nanmedian(d))
        for p in (90, 95, 99):
            s[f"p{p}_r{r}"] = float(np.nanpercentile(d, p))
        s[f"max_r{r}"] = float(np.nanmax(d))
        s[f"gt1_r{r}"] = float(np.mean(d > 1.0))
        s[f"gt3_r{r}"] = float(np.mean(d > 3.0))
        s[f"lostmed_r{r}"] = float(np.median(lost)) if lost.size else float("nan")
        s[f"never_r{r}"] = float(np.mean(np.isnan(d)))
    return s


def main():
    lesions = json.loads((C.DERIVED / "lesions.json").read_text())
    rows, D, E = [], {}, {}
    for L in lesions:
        g = next((k for k, h in GROUPS.items() if L["histology"] == h), None)
        if g is None:
            continue
        D[L["uid"]], E[L["uid"]] = lesion_delays(L)
        rows.append(dict(uid=L["uid"], video=L["video"], cohort=str(L["cohort"]).zfill(3), group=g))
    df = pd.DataFrame(rows)
    point = {g: stats([D[u] for u in df[df.group == g].uid], [E[u] for u in df[df.group == g].uid])
             for g in GROUPS}
    rng = np.random.default_rng(C.SEED)
    rec = df.groupby("video").cohort.first()
    by_cohort = {c: list(v) for c, v in rec.groupby(rec).groups.items()}
    reps = {g: [] for g in GROUPS}
    for _ in range(C.N_BOOT):
        vids = np.concatenate([rng.choice(v, size=len(v), replace=True) for v in by_cohort.values()])
        sub = pd.concat([df[df.video == v] for v in vids])
        for g in GROUPS:
            u = sub[sub.group == g].uid
            reps[g].append(stats([D[x] for x in u], [E[x] for x in u]))
    out = {"settings": {"rates": RATES, "n_phase": C.N_PHASE_DELAY, "n_boot": C.N_BOOT, "seed": C.SEED},
           "n": {g: int((df.group == g).sum()) for g in GROUPS}}
    for g in GROUPS:
        R = pd.DataFrame(reps[g])
        out[g] = {k: {"value": v, "ci": [float(R[k].quantile(.025)), float(R[k].quantile(.975))]}
                  for k, v in point[g].items()}
    (C.RESULTS / "delay_results.json").write_text(json.dumps(out, indent=1))
    lines = ["# X7 Delay to the first kept annotated frame (s), pooled over lesions and clock phases", ""]
    for g in GROUPS:
        lines.append(f"## {g} (n = {out['n'][g]})")
        for r in RATES:
            v = out[g]
            f = lambda k, d=2: f"{v[k]['value']:.{d}f} ({v[k]['ci'][0]:.{d}f} to {v[k]['ci'][1]:.{d}f})"
            lines.append(f"- {r} fps: median {f(f'med_r{r}')}, p90 {f(f'p90_r{r}')}, p95 {f(f'p95_r{r}')}, "
                         f"p99 {f(f'p99_r{r}')}, max {v[f'max_r{r}']['value']:.2f}, "
                         f">1 s {100*v[f'gt1_r{r}']['value']:.1f}%, >3 s {100*v[f'gt3_r{r}']['value']:.1f}%, "
                         f"median when first view lost {f(f'lostmed_r{r}')}, never {v[f'never_r{r}']['value']:.3f}")
        lines.append("")
    (C.RESULTS / "delay_summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
