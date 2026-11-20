"""Prespecified analysis (see docs/protocol.md).

Aim 1, descriptive: how long and how patchily adenomas are visible when they
first appear, with hyperplastic polyps as the comparison group.
Aim 2, applied: how often periodic frame sampling at 1, 2, 5 and 10 frames
per second keeps no annotated frame of that first appearance.

Inputs : data/derived/lesions.json (from audit.py)
Outputs: results/lesion_level_results.csv
         results/aggregate_results.csv   (one row per statistic)
         results/results.json            (raw and formatted values)
"""
from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

import config as C
import core

GRP_CODE = {C.PRIMARY_CLASS: "ad", C.COMPARATOR_CLASS: "hp"}


def gtag(g):
    return {0.0: "g0", 0.2: "g02", 0.5: "g05", 1.0: "g1"}[g]


# ----------------------------------------------------------- lesion level ---
def lesion_metrics(L):
    fps = L["fps"]
    f = core.from_runs(L["runs"])
    first = int(f[0])
    out = dict(uid=L["uid"], video=L["video"], cohort=L["cohort"], fps=fps,
               histology=L["histology"], size_mm=L["size_mm"], site=L["site"],
               region=L["region"], n_pos=int(f.size),
               total_visible_s=f.size / fps,
               track_s=(f[-1] - f[0] + 1) / fps,
               missing_xml_near_first=L.get("missing_xml_near_first", 0))
    for g in C.ALL_GAPS_S:
        t = gtag(g)
        eps = core.split_episodes(f, fps, g)
        e1 = eps[0]
        out[f"n_episodes_{t}"] = len(eps)
        out[f"first_span_s_{t}"] = core.span_s(e1, fps)
        out[f"first_visible_s_{t}"] = core.visible_s(e1, fps)
        if g == C.GAP_PRIMARY_S:
            spans = [core.span_s(e, fps) for e in eps]
            j = int(np.argmax(spans))
            out["longest_span_s"] = spans[j]
            out["time_to_longest_s"] = (eps[j][0] - first) / fps
            out["first_share_of_visible"] = e1.size / f.size
        for r in C.RATES:
            out[f"loss_r{r}_{t}"] = core.loss_prob(e1, fps, r)
            if g == C.GAP_PRIMARY_S:
                out[f"fvis_r{r}"] = core.formula_loss(core.visible_s(e1, fps), r)
                out[f"fspan_r{r}"] = core.formula_loss(core.span_s(e1, fps), r)
                out[f"gridloss_r{r}"] = 1 - core.retain_prob_grid(e1, fps, r, C.N_PHASE_CHECK) \
                    if out[f"loss_r{r}_{t}"] > 0 else 0.0
    for w in C.WINDOWS_S:
        fw = f[(f - first) / fps < w]
        for r in C.RATES:
            out[f"ret_w{int(w)}_r{r}"] = core.retain_prob(fw, fps, r)
    for r in C.RATES:
        d = core.first_capture_delay_grid(f, first, fps, r, C.N_PHASE_DELAY)
        out[f"delay_mean_r{r}"] = float(np.nanmean(d)) if np.isfinite(d).any() else np.nan
        out[f"p_delay_gt1_r{r}"] = float(np.mean(~(d <= 1.0)))
        out[f"p_never_r{r}"] = float(np.mean(np.isnan(d)))
    return out


# ------------------------------------------------------------- statistics ---
def q(x, p):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return float(np.quantile(x, p)) if x.size else np.nan


def group_stats(d: pd.DataFrame, grp: str) -> dict:
    """Point statistics for one lesion group (equal weight per lesion)."""
    s = {}
    if len(d) == 0:
        return s
    pg = gtag(C.GAP_PRIMARY_S)
    span = d[f"first_span_s_{pg}"].to_numpy()
    s[f"{grp}_n"] = len(d)
    s[f"{grp}_nrec"] = d.video.nunique()
    for k, col in [("span", f"first_span_s_{pg}"), ("vis", f"first_visible_s_{pg}"),
                   ("neps", f"n_episodes_{pg}"), ("neps1s", "n_episodes_g1"),
                   ("tlong", "time_to_longest_s"), ("totvis", "total_visible_s"),
                   ("share", "first_share_of_visible")]:
        x = d[col].to_numpy()
        s[f"{grp}_{k}_med"], s[f"{grp}_{k}_q1"], s[f"{grp}_{k}_q3"] = q(x, .5), q(x, .25), q(x, .75)
    for thr in C.SHORT_THRESHOLDS_S:
        s[f"{grp}_lt{int(thr)}_n"] = int((span < thr).sum())
        s[f"{grp}_lt{int(thr)}"] = float((span < thr).mean())
    for r in C.RATES:
        loss = d[f"loss_r{r}_{pg}"].to_numpy()
        s[f"{grp}_loss_r{r}"] = float(loss.mean())
        s[f"{grp}_fvis_r{r}"] = float(d[f"fvis_r{r}"].mean())
        s[f"{grp}_fspan_r{r}"] = float(d[f"fspan_r{r}"].mean())
        s[f"{grp}_nany_r{r}"] = int((loss > 1e-9).sum())
        s[f"{grp}_nhalf_r{r}"] = int((loss >= 0.5).sum())
        if r != C.REFERENCE_RATE:
            s[f"{grp}_dloss_r{r}"] = float((loss - d[f"loss_r{C.REFERENCE_RATE}_{pg}"]).mean())
        for w in C.WINDOWS_S:
            s[f"{grp}_ret_w{int(w)}_r{r}"] = float(d[f"ret_w{int(w)}_r{r}"].mean())
        s[f"{grp}_delay_r{r}_med"] = q(d[f"delay_mean_r{r}"], .5)
        s[f"{grp}_delay_r{r}_q1"] = q(d[f"delay_mean_r{r}"], .25)
        s[f"{grp}_delay_r{r}_q3"] = q(d[f"delay_mean_r{r}"], .75)
        s[f"{grp}_pdelay1_r{r}"] = float(d[f"p_delay_gt1_r{r}"].mean())
        for g in C.GAP_SENSITIVITY_S:
            s[f"{grp}_{gtag(g)}_loss_r{r}"] = float(d[f"loss_r{r}_{gtag(g)}"].mean())
        # equal weight per recording: average within recording, then across
        s[f"{grp}_recw_loss_r{r}"] = float(d.groupby("video")[f"loss_r{r}_{pg}"].mean().mean())
    return s


def all_stats(df: pd.DataFrame) -> dict:
    ad = df[df.histology == C.PRIMARY_CLASS]
    hp = df[df.histology == C.COMPARATOR_CLASS]
    s = {}
    s.update(group_stats(ad, "ad"))
    s.update(group_stats(hp, "hp"))
    if len(ad) and len(hp):
        pg = gtag(C.GAP_PRIMARY_S)
        s["cmp_lt1"] = s["ad_lt1"] - s["hp_lt1"]
        s["cmp_lt2"] = s["ad_lt2"] - s["hp_lt2"]
        s["cmp_span_med"] = s["ad_span_med"] - s["hp_span_med"]
        for r in C.RATES:
            s[f"cmp_loss_r{r}"] = s[f"ad_loss_r{r}"] - s[f"hp_loss_r{r}"]
    return s


def bootstrap(df: pd.DataFrame, rng) -> pd.DataFrame:
    """Resample whole recordings (with all their lesions), stratified by
    acquisition cohort when every cohort has enough recordings."""
    pool = df[df.histology.isin([C.PRIMARY_CLASS, C.COMPARATOR_CLASS])]
    rec = pool.groupby("video").cohort.first()
    by_cohort = rec.groupby(rec).groups
    stratified = all(len(v) >= C.MIN_RECORDINGS_PER_COHORT_FOR_STRATA for v in by_cohort.values())
    rows_of = {v: np.where(df.video.to_numpy() == v)[0] for v in rec.index}
    reps = []
    for _ in range(C.N_BOOT):
        if stratified:
            vids = np.concatenate([rng.choice(list(v), size=len(v), replace=True)
                                   for v in by_cohort.values()])
        else:
            vids = rng.choice(rec.index.to_numpy(), size=len(rec), replace=True)
        idx = np.concatenate([rows_of[v] for v in vids])
        reps.append(all_stats(df.iloc[idx]))
    out = pd.DataFrame(reps)
    out.attrs["stratified"] = stratified
    return out


def loco(df: pd.DataFrame) -> dict:
    s = {}
    pg = gtag(C.GAP_PRIMARY_S)
    ad = df[df.histology == C.PRIMARY_CLASS]
    for r in C.RATES:
        vals = {c: ad[ad.cohort != c][f"loss_r{r}_{pg}"].mean() for c in sorted(ad.cohort.unique())}
        s[f"loco_loss_r{r}_min"] = float(min(vals.values()))
        s[f"loco_loss_r{r}_max"] = float(max(vals.values()))
        s[f"loco_loss_r{r}_by_cohort"] = {k: float(v) for k, v in vals.items()}
    return s


# ---------------------------------------------------------- formatting -----
def pct(x):
    return "NA" if x is None or not np.isfinite(x) else f"{100 * x:.1f}"


def sec(x):
    return "NA" if x is None or not np.isfinite(x) else (f"{x:.2f}" if x < 10 else f"{x:.1f}")


def formatted(point: dict, boot: pd.DataFrame) -> dict:
    F = {}
    for k, v in point.items():
        if isinstance(v, dict):
            continue
        is_rate = any(t in k for t in ("loss", "_lt1", "_lt2", "ret_w", "fvis", "fspan",
                                       "pdelay", "cmp_lt", "share")) \
            and not k.endswith(("_n", "_med", "_q1", "_q3")) and "nany" not in k \
            and "nhalf" not in k and not k.startswith("loco")
        if isinstance(v, (int, np.integer)):
            F[k] = str(int(v))
        elif is_rate:
            F[k] = pct(v)
        elif k.startswith("loco"):
            F[k] = pct(v)
        elif k == "grid_maxdiff":
            F[k] = f"{v:.4f}"
        elif "neps" in k:
            F[k] = f"{v:g}"
        else:
            F[k] = sec(v) if any(t in k for t in ("span", "vis", "tlong", "delay", "totvis")) \
                else (f"{v:.1f}" if isinstance(v, float) else str(v))
        if k in boot.columns:
            lo, hi = np.nanpercentile(boot[k].to_numpy(float), [2.5, 97.5])
            fn = pct if is_rate else sec
            F[k + "_ci"] = f"{fn(lo)} to {fn(hi)}"
            F[k + "_lo"], F[k + "_hi"] = fn(lo), fn(hi)
    return F


def main():
    t0 = time.time()
    lesions = json.loads((C.DERIVED / "lesions.json").read_text())
    rows = [lesion_metrics(L) for L in lesions]
    df = pd.DataFrame(rows).sort_values(["video", "uid"]).reset_index(drop=True)
    df.to_csv(C.RESULTS / "lesion_level_results.csv", index=False)

    point = all_stats(df)
    point.update(loco(df))
    point["n_lesions_analyzed"] = len(df)
    point["n_recordings_with_lesions"] = df.video.nunique()
    point["grid_maxdiff"] = float(max(
        (df[f"loss_r{r}_{gtag(C.GAP_PRIMARY_S)}"] - df[f"gridloss_r{r}"]).abs().max()
        for r in C.RATES))
    nomiss = df[(df.missing_xml_near_first == 0) & (df.histology == C.PRIMARY_CLASS)]
    point["ad_nomiss_n"] = len(nomiss)
    for r in C.RATES:
        point[f"ad_nomiss_loss_r{r}"] = float(nomiss[f"loss_r{r}_{gtag(C.GAP_PRIMARY_S)}"].mean()) \
            if len(nomiss) else np.nan

    # Exploratory subgroups (descriptive only)
    ad = df[df.histology == C.PRIMARY_CLASS]
    subs = {"small": ad[ad.size_mm <= C.SIZE_CUT_MM], "large": ad[ad.size_mm > C.SIZE_CUT_MM],
            "prox": ad[ad.region == "proximal"], "dist": ad[ad.region == "distal"]}
    for k, d in subs.items():
        point[f"sub_{k}_n"] = len(d)
        point[f"sub_{k}_span_med"] = q(d[f"first_span_s_{gtag(C.GAP_PRIMARY_S)}"], .5) if len(d) else np.nan
        for r in (1, 2):
            point[f"sub_{k}_loss_r{r}"] = float(d[f"loss_r{r}_{gtag(C.GAP_PRIMARY_S)}"].mean()) \
                if len(d) else np.nan

    rng = np.random.default_rng(C.SEED)
    boot = bootstrap(df, rng)
    boot.to_csv(C.RESULTS / "bootstrap_replicates.csv", index=False)
    point["boot_stratified"] = bool(boot.attrs["stratified"])
    point["boot_n"] = C.N_BOOT

    F = formatted(point, boot)
    agg = []
    for k, v in point.items():
        if isinstance(v, dict):
            continue
        row = dict(statistic=k, value=v, formatted=F.get(k))
        if k in boot.columns:
            row["ci_low"], row["ci_high"] = np.nanpercentile(boot[k].to_numpy(float), [2.5, 97.5])
        agg.append(row)
    pd.DataFrame(agg).to_csv(C.RESULTS / "aggregate_results.csv", index=False)
    json.dump(dict(raw={k: v for k, v in point.items()}, fmt=F,
                   settings=dict(rates=C.RATES, gap_primary=C.GAP_PRIMARY_S,
                                 gaps=C.ALL_GAPS_S, n_boot=C.N_BOOT, seed=C.SEED,
                                 n_phase_check=C.N_PHASE_CHECK,
                                 n_phase_delay=C.N_PHASE_DELAY)),
              open(C.RESULTS / "results.json", "w"), indent=1, default=float)
    print(f"Analyzed {len(df)} lesions ({point.get('ad_n', 0)} adenomas, "
          f"{point.get('hp_n', 0)} hyperplastic) in {time.time() - t0:.0f} s. "
          f"Exact-vs-grid max difference {point['grid_maxdiff']:.4f}.")


if __name__ == "__main__":
    main()
