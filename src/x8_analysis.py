"""X8 step 3: does periodic sampling delay the first detection of a real detector?

For every held-out lesion, checkpoint and operating point:
- a frame counts as detected when a box with score at or above the threshold
  overlaps the lesion's ground-truth box (IoU > 0, the TRUE-Colon rule);
- every frame: whether the first view holds a detected frame, the time from the
  lesion's first annotated frame to its first detected frame, and detection
  within 1, 3 and 5 s (one detected frame, and also the TRUE-Colon rule of at
  least 15 detected frames inside the window);
- periodic sampling at 1, 2, 5 and 10 frames/s: the same outcomes over 2,000
  evenly spaced sampling phases, plus the probability that the first view yields
  no kept detected frame. Probabilities over phases are exact (interval geometry,
  core.retain_prob); delays use the phase grid (core.first_capture_delay_grid).
The annotation itself acts as a perfect detector ("annotation" rows). It repeats
the main analysis on the same lesions and is the reference line in Figure 3.

Primary group: the adenomas of the test split. Secondary: every fetched lesion.
Uncertainty: range over the three training seeds and the nine checkpoints, and a
bootstrap over recordings (2,000 resamples) for the main contrasts. With about a
dozen adenomas the results are descriptive.

Outputs: results/x8_lesion_level.csv, results/x8_summary.csv, results/x8_results.json,
         results/x8_summary.md, figures/Figure3.(png|pdf|tif)
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

import config as C
import core
import x8_config as X

MODES = {"matched": lambda arch: X.MATCHED_THRESHOLD[arch],
         "fixed": lambda arch: X.FIXED_THRESHOLD}
SUSTAINED_FRAMES = 15            # TRUE-Colon "detected within N s" needs 15 detected frames


# ------------------------------------------------------------------ input ---
def load_inputs():
    plan = X.load_plan()
    gt, sizes, present = {}, {}, {}
    for v in plan["videos"]:
        gt[v] = json.loads((X.GT / f"{v}.json").read_text())
        mark = json.loads((X.MARKS / f"frames_{v}.json").read_text())
        sizes[v] = {**gt[v].get("xml_sizes", {}), **mark.get("frame_sizes", {})}
        present[v] = {int(p.stem.rsplit("_", 1)[1]) for p in (X.FRAMES / v).glob("*.jpg")}
    return plan, gt, sizes, present


def load_dets(name: str, videos) -> dict | None:
    out = {}
    for v in videos:
        p = X.DETS / name / f"{v}.npz"
        if not p.exists():
            return None
        d = np.load(p)
        fr, bx, sc = d["frame"], d["box"], d["score"]
        order = np.argsort(fr, kind="stable")
        fr, bx, sc = fr[order], bx[order], sc[order]
        uniq, start = np.unique(fr, return_index=True)
        end = np.append(start[1:], fr.size)
        out[v] = (bx, sc, {int(f): slice(s, e) for f, s, e in zip(uniq, start, end)})
    return out


def best_overlap_scores(plan, gt, sizes, present, dets):
    """Per lesion: window frames and the best score of a box overlapping the lesion.
    NaN marks a frame that cannot be judged (no box or no image); 0 means no overlap.
    dets=None gives the perfect detector (score 1 on every usable frame)."""
    out = {}
    for uid, Lp in plan["lesions"].items():
        v, base = Lp["video"], Lp["index_base"]
        w = core.from_runs(Lp["window_runs"])
        best = np.full(w.size, np.nan)
        for i, f0 in enumerate(w):
            raw = int(f0 + base)
            g = gt[v]["boxes"][uid].get(str(raw))
            if not g or raw not in present[v] or str(raw) not in sizes[v]:
                continue
            if dets is None:
                best[i] = 1.0
                continue
            bx, sc, idx = dets[v]
            sl = idx.get(raw)
            if sl is None:
                best[i] = 0.0
                continue
            W, H = sizes[v][str(raw)]
            glb = np.array([X.to_letterbox(b, W, H) for b in g])
            ov = X.overlaps(bx[sl], glb)
            best[i] = float(sc[sl][ov].max()) if ov.any() else 0.0
        out[uid] = (w, best)
    return out


# --------------------------------------------------------------- metrics ---
def lesion_metrics(D: np.ndarray, Lp: dict) -> dict:
    """D: 0-based detected frames inside the lesion's window."""
    fps, first = Lp["fps"], Lp["first"]
    e1 = core.from_runs(Lp["first_view_runs"])
    D = np.unique(D)
    Dfv = np.intersect1d(D, e1)
    lat = (D[0] - first) / fps if D.size else np.inf
    out = dict(native_fv_detected=float(Dfv.size > 0), native_latency_s=lat,
               native_never=float(D.size == 0))
    for k in X.DETECT_WINDOWS_S:
        out[f"native_within{k:g}"] = float(lat < k - 1e-9)
        end = first + int(k * fps) - 1
        out[f"native_sustained{k:g}"] = float(((D >= first) & (D <= end)).sum() >= SUSTAINED_FRAMES)
    for r in X.RATES:
        if D.size:
            d = core.first_capture_delay_grid(D, first, fps, r, C.N_PHASE_DELAY)
        else:
            d = np.full(C.N_PHASE_DELAY, np.nan)
        dd = np.where(np.isnan(d), np.inf, d)
        out[f"r{r}_fv_detected"] = core.retain_prob(Dfv, fps, r) if Dfv.size else 0.0
        out[f"r{r}_never"] = float(np.isnan(d).mean())
        for k in X.DETECT_WINDOWS_S:
            out[f"r{r}_within{k:g}"] = float((dd < k - 1e-9).mean())
        out[f"r{r}_median_delay_s"] = float(np.median(dd))
        out[f"r{r}_added_delay_s"] = float(np.nanmean(d - lat)) if D.size and np.isfinite(d).any() \
            else np.nan
    return out


def lesion_rows(scores, plan, model, arch, seed, mode, thr):
    rows = []
    for uid, (w, best) in scores.items():
        Lp = plan["lesions"][uid]
        D = w[np.nan_to_num(best, nan=-1.0) >= thr]
        rows.append(dict(model=model, arch=arch, seed=seed, mode=mode, threshold=thr, uid=uid,
                         video=Lp["video"], histology=Lp["histology"], fps=Lp["fps"],
                         n_window=int(w.size), n_unusable=int(np.isnan(best).sum()),
                         n_detected=int(D.size),
                         first_view_beyond_window=Lp["first_view_beyond_window"],
                         **lesion_metrics(D, Lp)))
    return rows


# ------------------------------------------------------------- aggregate ---
def metric_cols(df):
    skip = {"model", "arch", "seed", "mode", "threshold", "uid", "video", "histology", "fps",
            "n_window", "n_unusable", "n_detected", "first_view_beyond_window"}
    return [c for c in df.columns if c not in skip]


def per_model(df: pd.DataFrame) -> pd.DataFrame:
    """Mean over lesions for shares; median over lesions for times."""
    cols = metric_cols(df)
    times = [c for c in cols if c.endswith("_s") and "added" not in c]
    agg = {c: ("median" if c in times else "mean") for c in cols}
    return df.groupby(["model", "arch", "seed", "mode"], dropna=False).agg(agg).reset_index()


def summarize(lev: pd.DataFrame) -> pd.DataFrame:
    rows = []
    groups = {"adenoma": lev[lev.histology == C.PRIMARY_CLASS], "all": lev}
    for g, d in groups.items():
        if d.empty:
            continue
        pm = per_model(d)
        n = d.uid.nunique()
        for mode in pm["mode"].unique():
            pmm = pm[pm["mode"] == mode]
            sets = {"annotation": pmm[pmm.arch == "annotation"],
                    "all9": pmm[pmm.arch != "annotation"]}
            for arch in X.ARCH_LABEL:
                sets[arch] = pmm[pmm.arch == arch]
            for sname, s in sets.items():
                if s.empty:
                    continue
                for c in metric_cols(pmm):
                    v = s[c].to_numpy(dtype=float)
                    rows.append(dict(group=g, n_lesions=n, mode=mode, set=sname,
                                     n_models=len(s), metric=c, mean=float(np.mean(v)),
                                     min=float(np.min(v)), max=float(np.max(v))))
    return pd.DataFrame(rows)


def cluster_boot(lev: pd.DataFrame, mode: str, contrasts: dict, rng) -> dict:
    """Bootstrap over recordings of adenoma-level values averaged over the nine checkpoints."""
    d = lev[(lev.histology == C.PRIMARY_CLASS) & (lev["mode"] == mode) & (lev.arch != "annotation")]
    if d.empty:
        return {}
    cols = sorted({c for pair in contrasts.values() for c in pair})
    per = d.groupby(["uid", "video"])[cols].mean().reset_index()
    vids = per.video.unique()
    by_v = {v: per[per.video == v] for v in vids}
    out = {}
    reps = {k: [] for k in contrasts}
    for _ in range(C.N_BOOT):
        pick = pd.concat([by_v[v] for v in rng.choice(vids, size=vids.size, replace=True)])
        for k, (a, b) in contrasts.items():
            reps[k].append(pick[a].mean() - pick[b].mean())
    for k, (a, b) in contrasts.items():
        r = np.asarray(reps[k])
        out[k] = dict(point=float(per[a].mean() - per[b].mean()),
                      lo=float(np.percentile(r, 2.5)), hi=float(np.percentile(r, 97.5)),
                      n_adenomas=int(len(per)), n_recordings=int(vids.size))
    return out


# ---------------------------------------------------------------- figure ---
def figure3(summ: pd.DataFrame):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    import make_figures as F           # same fonts, sizes and save routine as Figures 1 and 2

    colors = {"yolov8": "#2a78d6", "yolov11": "#eb6834", "rtdetr": "#1baf7a"}
    markers = {"yolov8": "o", "yolov11": "s", "rtdetr": "^"}
    xlab = ["Every\nframe", "10", "5", "2", "1"]
    keys = {"within": ["native_within1"] + [f"r{r}_within1" for r in (10, 5, 2, 1)],
            "fv": ["native_fv_detected"] + [f"r{r}_fv_detected" for r in (10, 5, 2, 1)]}
    s = summ[(summ.group == "adenoma") & (summ["mode"] == "matched")]
    if s.empty:
        return
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.1), layout="constrained")
    x = np.arange(len(xlab))
    for ax, (k, ylab), letter in zip(axes, [("within", "Adenomas detected within 1 s\nof first appearance, %"),
                                            ("fv", "Adenomas detected during\nthe first view, %")], "ab"):
        ref = s[s.set == "annotation"].set_index("metric")
        if not ref.empty:
            ax.plot(x, [100 * ref.loc[m, "mean"] for m in keys[k]], color=F.INK, ls="--", lw=1.1,
                    zorder=2)
        for j, arch in enumerate(X.ARCH_LABEL):
            a = s[s.set == arch].set_index("metric")
            if a.empty:
                continue
            mean = np.array([100 * a.loc[m, "mean"] for m in keys[k]])
            lo = np.array([100 * a.loc[m, "min"] for m in keys[k]])
            hi = np.array([100 * a.loc[m, "max"] for m in keys[k]])
            xo = x + (j - 1) * 0.08
            ax.errorbar(xo, mean, yerr=[mean - lo, hi - mean], color=colors[arch], lw=1.4,
                        marker=markers[arch], ms=4.5, mfc="white", mew=1.1, capsize=2, zorder=3)
        ax.set_xticks(x)
        ax.set_xticklabels(xlab, fontsize=F.FS)
        ax.set_xlabel("Frames kept per second")
        ax.set_ylabel(ylab, fontsize=F.FS)
        ax.set_ylim(0, 105)
        ax.grid(axis="y", color=F.GRID, lw=1.0)
        ax.set_axisbelow(True)
        F.panel(ax, letter)
    handles = [Line2D([], [], color=colors[a], marker=markers[a], mfc="white", ms=4.5, lw=1.4,
                      label=X.ARCH_LABEL[a]) for a in X.ARCH_LABEL]
    handles.append(Line2D([], [], color=F.INK, ls="--", lw=1.1, label="Annotation (every frame)"))
    fig.legend(handles=handles, loc="outside lower center", ncol=4, frameon=False, fontsize=F.FS)
    F.save(fig, "Figure3")


# ------------------------------------------------------------------ main ---
def main():
    plan, gt, sizes, present = load_inputs()
    videos = sorted(plan["videos"])
    rows, used, skipped = [], [], []
    ann = best_overlap_scores(plan, gt, sizes, present, None)
    for mode in MODES:
        rows += lesion_rows(ann, plan, "annotation", "annotation", -1, mode, 0.5)
    for (arch, seed) in X.CHECKPOINTS:
        name = X.ckpt_name(arch, seed)
        dets = load_dets(name, videos)
        if dets is None:
            skipped.append(name)
            continue
        used.append(name)
        sc = best_overlap_scores(plan, gt, sizes, present, dets)
        for mode, thr_of in MODES.items():
            rows += lesion_rows(sc, plan, name, arch, seed, mode, thr_of(arch))
    if not used and "--allow-empty" not in sys.argv:
        sys.exit("No detector output found. Run x8_detect.py first.")
    lev = pd.DataFrame(rows)
    lev.to_csv(C.RESULTS / "x8_lesion_level.csv", index=False)
    summ = summarize(lev)
    summ.to_csv(C.RESULTS / "x8_summary.csv", index=False)

    rng = np.random.default_rng(C.SEED)
    contrasts = {f"within{k:g}_r{r}_minus_native": (f"r{r}_within{k:g}", f"native_within{k:g}")
                 for k in X.DETECT_WINDOWS_S for r in X.RATES}
    contrasts.update({f"fv_r{r}_minus_native": (f"r{r}_fv_detected", "native_fv_detected")
                      for r in X.RATES})
    boot = {mode: cluster_boot(lev, mode, contrasts, rng) for mode in MODES}

    def get(group, mode, sname, metric):
        q = summ[(summ.group == group) & (summ["mode"] == mode) & (summ.set == sname)
                 & (summ.metric == metric)]
        return None if q.empty else q.iloc[0][["mean", "min", "max"]].astype(float).round(4).to_dict()

    res = dict(checkpoints_used=used, checkpoints_missing=skipped,
               n_adenomas=int(lev[lev.histology == C.PRIMARY_CLASS].uid.nunique()),
               n_lesions=int(lev.uid.nunique()), videos=videos,
               unusable_frames=int(lev[lev.model == "annotation"].n_unusable.sum()),
               first_view_beyond_window=sorted(lev[lev.first_view_beyond_window].uid.unique().tolist()),
               bootstrap=boot, key={})
    for mode in MODES:
        for sname in ["annotation", "all9", *X.ARCH_LABEL]:
            for m in metric_cols(lev):
                res["key"][f"{mode}|{sname}|{m}"] = get("adenoma", mode, sname, m)
    (C.RESULTS / "x8_results.json").write_text(json.dumps(res, indent=1, default=float))

    def pc(d):
        return "n/a" if d is None else f"{100 * d['mean']:.1f}% ({100 * d['min']:.1f} to {100 * d['max']:.1f})"

    def sec(d):
        if d is None:
            return "n/a"
        f = lambda v: "over 60 s" if not np.isfinite(v) else f"{v:.2f} s"   # noqa: E731
        return f"{f(d['mean'])} ({f(d['min'])} to {f(d['max'])})"

    md = ["# X8: real detectors under periodic sampling", "",
          f"Adenomas: {res['n_adenomas']}, all lesions: {res['n_lesions']}, recordings: {len(videos)}. "
          f"Checkpoints: {len(used)} of 9 ({', '.join(skipped) or 'none missing'}). "
          f"Unusable window frames (no box or image): {res['unusable_frames']}.", "",
          "Values: mean over the checkpoints (range over checkpoints), adenomas, matched thresholds "
          "unless stated. Times are the median over adenomas. Over 60 s means not detected in the window.", "",
          "| Outcome | Every frame | 10 fps | 5 fps | 2 fps | 1 fps |", "|---|---|---|---|---|---|"]
    for lab, nat, rk in [("Detected within 1 s", "native_within1", "within1"),
                         ("Detected within 3 s", "native_within3", "within3"),
                         ("Detected within 5 s", "native_within5", "within5"),
                         ("First view holds a kept detection", "native_fv_detected", "fv_detected"),
                         ("Never detected in 60 s", "native_never", "never")]:
        cells = [pc(get("adenoma", "matched", "all9", nat))]
        cells += [pc(get("adenoma", "matched", "all9", f"r{r}_{rk}")) for r in (10, 5, 2, 1)]
        md.append(f"| {lab} | " + " | ".join(cells) + " |")
    md.append("| Median time to first detection | "
              + sec(get("adenoma", "matched", "all9", "native_latency_s")) + " | "
              + " | ".join(sec(get("adenoma", "matched", "all9", f"r{r}_median_delay_s"))
                           for r in (10, 5, 2, 1)) + " |")
    md += ["", "Annotation as a perfect detector, same adenomas:", "",
           "| Outcome | Every frame | 10 fps | 5 fps | 2 fps | 1 fps |", "|---|---|---|---|---|---|"]
    for lab, nat, rk in [("Kept within 1 s", "native_within1", "within1"),
                         ("First view kept", "native_fv_detected", "fv_detected")]:
        cells = [pc(get("adenoma", "matched", "annotation", nat))]
        cells += [pc(get("adenoma", "matched", "annotation", f"r{r}_{rk}")) for r in (10, 5, 2, 1)]
        md.append(f"| {lab} | " + " | ".join(cells) + " |")
    md += ["", "Contrasts, 1 fps minus every frame, adenomas, bootstrap over recordings:", ""]
    for mode in MODES:
        for k in ["within1_r1_minus_native", "within3_r1_minus_native", "fv_r1_minus_native"]:
            b = boot[mode].get(k)
            if b:
                md.append(f"- {mode} threshold, {k}: {100 * b['point']:.1f} points "
                          f"({100 * b['lo']:.1f} to {100 * b['hi']:.1f})")
    md += ["", "By architecture, matched threshold, mean of three seeds (range):", "",
           "| Detector | Within 1 s, every frame | Within 1 s, 1 fps | First view, every frame | "
           "First view, 1 fps | Added delay at 1 fps |", "|---|---|---|---|---|---|"]
    for arch, lab in X.ARCH_LABEL.items():
        md.append(f"| {lab} | {pc(get('adenoma', 'matched', arch, 'native_within1'))} | "
                  f"{pc(get('adenoma', 'matched', arch, 'r1_within1'))} | "
                  f"{pc(get('adenoma', 'matched', arch, 'native_fv_detected'))} | "
                  f"{pc(get('adenoma', 'matched', arch, 'r1_fv_detected'))} | "
                  f"{sec(get('adenoma', 'matched', arch, 'r1_added_delay_s'))} |")
    md += ["", "Fixed threshold 0.20, all nine checkpoints:", ""]
    for lab, nat, r1 in [("Within 1 s", "native_within1", "r1_within1"),
                         ("First view", "native_fv_detected", "r1_fv_detected")]:
        md.append(f"- {lab}: every frame {pc(get('adenoma', 'fixed', 'all9', nat))}, "
                  f"1 fps {pc(get('adenoma', 'fixed', 'all9', r1))}")
    md += ["", "TRUE-Colon rule (15 detected frames inside the window), every frame, matched threshold:",
           "", *[f"- within {k:g} s: {pc(get('adenoma', 'matched', 'all9', f'native_sustained{k:g}'))}"
                 for k in X.DETECT_WINDOWS_S]]
    (C.RESULTS / "x8_summary.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    figure3(summ)


if __name__ == "__main__":
    main()
