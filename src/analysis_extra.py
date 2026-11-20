"""Exploratory analyses added after the first results (docs/protocol_extra.md).

The primary analysis (analysis.py) is unchanged. This module adds:
X1 procedure phase at the first view (insertion or withdrawal) and the first
   view during withdrawal, from the public frame-level phase labels
X2 what happens after the first view: time until the adenoma is seen again,
   time until a view lasting at least 2 s, time until the last annotated frame
X3 how visible the first view is: box area as a share of the image and distance
   from the image centre, and a first view that starts only once the box reaches
   a minimum size (version 3 definition, see lesion_extra)
X4 loss across a range of sampling rates and the lowest rate that keeps 99%
X5 loss per procedure: chance that at least one adenoma in a recording loses its
   first view, with one sampling clock shared by all lesions of the recording
X6 adenoma versus hyperplastic polyp within the distal colon only

Inputs : data/derived/lesions.json, data/derived/boxes/*.json, data/raw/phase/*.csv,
         data/raw/video_info.csv
Outputs: results/extra_lesion_level.csv, results/extra_recording_level.csv,
         results/extra_results.json, results/extra_summary.md
"""
from __future__ import annotations

import json
import re
import time
from collections import defaultdict

import numpy as np
import pandas as pd

import config as C
import core

GAP = C.GAP_PRIMARY_S
SEG_CODES = {"outside": 0, "insertion": 1, "ceacum": 2, "cecum": 2, "caecum": 2, "ileum": 3,
             "ascending": 4, "transverse": 5, "descending": 6, "sigmoid": 7, "rectum": 8}
SEG_NAMES = {2: "cecum", 3: "ileum", 4: "ascending", 5: "transverse", 6: "descending",
             7: "sigmoid", 8: "rectum"}
FNUM_RE = re.compile(r"(\d+)(?:\.0+)?\.(jpg|jpeg|png)$", re.I)


# ------------------------------------------------------------------ inputs ---
def load_phase(video, nfr, base):
    """Per-frame code: 0 outside, 1 insertion, 2-8 withdrawal segments, -1 unknown."""
    path = C.PHASE_RAW / f"{video}.csv"
    if not path.exists():
        return None, {"phase_file": "missing"}
    df = pd.read_csv(path, low_memory=False)
    cols = {c.lower().strip(): c for c in df.columns}
    fcol = cols.get("frame_filename") or next(c for k, c in cols.items() if "frame" in k)
    lcol = cols.get("gt") or df.columns[-1]
    idx = df[fcol].astype(str).str.extract(FNUM_RE)[0]
    lab = df[lcol].astype(str).str.strip().str.lower()
    ok = idx.notna()
    idx = idx[ok].astype(int).to_numpy()
    # The phase CSVs number frames 1..num_frames ("001-001_1.jpg"), while the
    # annotation frames (lesions.json) are 0-based. Detect the phase file's own
    # base and map its frame k to 0-based frame k - phase_base. (Fix logged in
    # docs/protocol_changes.md; `base` is the annotation base, already removed
    # from lesions.json, so it is not used here.)
    phase_base = 1 if idx.size and idx.min() == 1 and idx.max() == nfr else 0
    idx = idx - phase_base
    codes = lab[ok].map(lambda s: SEG_CODES.get(s, -1)).to_numpy()
    arr = np.full(nfr, -1, dtype=np.int8)
    inside = (idx >= 0) & (idx < nfr)
    arr[idx[inside]] = codes[inside]
    info = {"phase_file": "ok", "phase_index_base": phase_base,
            "rows": int(len(df)), "rows_unparsed": int((~ok).sum()),
            "rows_out_of_range": int((~inside).sum()),
            "frames_unknown_share": float((arr == -1).mean()),
            "labels": lab.value_counts().to_dict()}
    return arr, info


def load_boxes(video):
    p = C.DERIVED / "boxes" / f"{video}.json"
    return json.loads(p.read_text()) if p.exists() else {}


# ----------------------------------------------------------- lesion level ---
def phase_of(frames, ph):
    """Phase label of a view: the label at its first frame, else the most common
    known label among its frames."""
    if ph is None:
        return "no labels"
    c = ph[frames[0]]
    if c < 0:
        known = ph[frames][ph[frames] >= 0]
        if known.size == 0:
            return "unknown"
        c = np.bincount(known).argmax()
    return "outside" if c == 0 else "insertion" if c == 1 else "withdrawal"


def lesion_extra(L, ph, box):
    fps, base = L["fps"], L.get("index_base", 0)
    f = core.from_runs(L["runs"])
    first = int(f[0])
    eps = core.split_episodes(f, fps, GAP)
    e1 = eps[0]
    spans = [core.span_s(e, fps) for e in eps]
    j = int(np.argmax(spans))
    out = dict(uid=L["uid"], video=L["video"], cohort=L["cohort"], histology=L["histology"],
               size_mm=L["size_mm"], region=L["region"], fps=fps,
               first_span_s=spans[0], first_visible_s=core.visible_s(e1, fps),
               n_views=len(eps))
    # X2 what happens after the first view
    out["return_gap_s"] = (eps[1][0] - e1[-1] - 1) / fps if len(eps) > 1 else np.nan
    sus = [k for k, s in enumerate(spans) if s >= C.SUSTAINED_VIEW_S]
    out["time_to_sustained_s"] = (eps[sus[0]][0] - first) / fps if sus else np.nan
    out["time_to_last_frame_min"] = (f[-1] - first + 1) / fps / 60
    # X1 procedure phase
    out["phase_first_view"] = phase_of(e1, ph)
    if ph is not None:
        out["segment_first_frame"] = SEG_NAMES.get(int(ph[first]), "")
        fw = f[ph[f] >= 2]
        if fw.size:
            ew = core.split_episodes(fw, fps, GAP)[0]
            out["wd_first_span_s"] = core.span_s(ew, fps)
            out["wd_time_from_first_view_min"] = (ew[0] - first) / fps / 60
            out["wd_is_first_view"] = bool(ew[0] == e1[0])
            for r in C.SWEEP_RATES:
                out[f"wd_loss_r{r:g}"] = core.loss_prob(ew, fps, r)
            out["_wd_runs"] = core.to_runs(ew).tolist()
    # X4 sweep for the first view
    for r in C.SWEEP_RATES:
        out[f"loss_r{r:g}"] = core.loss_prob(e1, fps, r)
    out["_first_runs"] = core.to_runs(e1).tolist()
    # X3 box size and position
    b = box.get(L["uid"])
    if b:
        bf = np.asarray(b["frames"], dtype=np.int64) - base
        area = dict(zip(bf.tolist(), b["area"]))
        cd = dict(zip(bf.tolist(), b["cdist"]))
        get = lambda fr, d: np.array([d[x] for x in fr if x in d], float)
        a1, al = get(e1, area), get(eps[j], area)
        out["box_area_first_frame_pct"] = 100 * area.get(first, np.nan)
        out["box_area_first_view_pct"] = 100 * np.median(a1) if a1.size else np.nan
        out["box_area_longest_view_pct"] = 100 * np.median(al) if al.size else np.nan
        out["box_cdist_first_frame"] = cd.get(first, np.nan)
        c_l = get(eps[j], cd)
        out["box_cdist_longest_view"] = float(np.median(c_l)) if c_l.size else np.nan
        for t in C.BOX_AREA_THRESHOLDS:
            tag = f"a{t * 1000:g}"          # a5 = 0.5%, a10 = 1%, a20 = 2%
            # Version 3: the first view starts at the first annotated frame whose
            # box covers at least t of the image and then keeps every annotated
            # frame, joined by the primary gap rule. Version 2 kept only frames
            # above t, which split views wherever the box size dipped below t.
            onset = next((x for x in f if area.get(int(x), 0) >= t), None)
            if onset is None:
                out[f"conspic_{tag}_reached"] = False
                continue
            ec = core.split_episodes(f[f >= onset], fps, GAP)[0]
            out[f"conspic_{tag}_reached"] = True
            out[f"conspic_{tag}_delay_s"] = (ec[0] - first) / fps
            out[f"conspic_{tag}_span_s"] = core.span_s(ec, fps)
            for r in C.PROCEDURE_RATES:
                out[f"conspic_{tag}_loss_r{r}"] = core.loss_prob(ec, fps, r)
    return out


# -------------------------------------------------------- recording level ---
def any_lost_shared_clock(run_lists, fps_list, rate, n):
    """Probability that at least one of several views in one recording keeps
    no frame, with one sampling clock for the whole recording."""
    T = 1.0 / rate
    ph = core.phases(rate, n)
    lost_any = np.zeros(n, dtype=bool)
    for runs, fps in zip(run_lists, fps_list):
        lost = np.ones(n, dtype=bool)
        for a, b in runs:
            lo, hi = (a - 1) / fps, b / fps
            k = np.floor((lo - ph) / T) + 1
            lost &= ~(ph + k * T <= hi + 1e-12)
        lost_any |= lost
    return float(lost_any.mean())


# ------------------------------------------------------------- statistics ---
def q3(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return [float(np.quantile(x, p)) for p in (.5, .25, .75)] if x.size else [np.nan] * 3


def group_stats(d, rec, g):
    s = {}
    if len(d) == 0:
        return s
    s[f"{g}_n"] = len(d)
    known = d[d.phase_first_view.isin(["insertion", "withdrawal", "outside"])]
    s[f"{g}_n_phase_known"] = len(known)
    for k in ("insertion", "withdrawal", "outside", "unknown", "no labels"):
        s[f"{g}_first_{k.replace(' ', '_')}_n"] = int((d.phase_first_view == k).sum())
    s[f"{g}_first_insertion_share"] = float((known.phase_first_view == "insertion").mean()) \
        if len(known) else np.nan
    ins = d[d.phase_first_view == "insertion"]
    if "wd_time_from_first_view_min" in d:
        s[f"{g}_ins_to_wd_min_med"], s[f"{g}_ins_to_wd_min_q1"], s[f"{g}_ins_to_wd_min_q3"] = \
            q3(ins.get("wd_time_from_first_view_min", pd.Series(dtype=float)))
        wd = d[d.get("wd_first_span_s", pd.Series(np.nan, index=d.index)).notna()]
        s[f"{g}_wd_n"] = len(wd)
        s[f"{g}_wd_span_med"], s[f"{g}_wd_span_q1"], s[f"{g}_wd_span_q3"] = q3(wd.wd_first_span_s)
        s[f"{g}_wd_lt1"] = float((wd.wd_first_span_s < 1).mean()) if len(wd) else np.nan
        for r in C.SWEEP_RATES:
            s[f"{g}_wd_loss_r{r:g}"] = float(wd[f"wd_loss_r{r:g}"].mean()) if len(wd) else np.nan
    for r in C.SWEEP_RATES:
        s[f"{g}_loss_r{r:g}"] = float(d[f"loss_r{r:g}"].mean())
    for k, col in (("return", "return_gap_s"), ("sustained", "time_to_sustained_s"),
                   ("lastframe_min", "time_to_last_frame_min"), ("views", "n_views"),
                   ("box_first", "box_area_first_frame_pct"),
                   ("box_firstview", "box_area_first_view_pct"),
                   ("box_longest", "box_area_longest_view_pct"),
                   ("cdist_first", "box_cdist_first_frame"),
                   ("cdist_longest", "box_cdist_longest_view")):
        if col in d:
            s[f"{g}_{k}_med"], s[f"{g}_{k}_q1"], s[f"{g}_{k}_q3"] = q3(d[col])
    if "box_area_first_frame_pct" in d:
        both = d[["box_area_first_frame_pct", "box_area_longest_view_pct"]].dropna()
        s[f"{g}_box_first_smaller_share"] = float(
            (both.box_area_first_frame_pct < both.box_area_longest_view_pct).mean()) if len(both) else np.nan
    for t in C.BOX_AREA_THRESHOLDS:
        tag = f"a{t * 1000:g}"
        col = f"conspic_{tag}_reached"
        if col in d:
            reached = d[d[col] == True]  # noqa: E712
            s[f"{g}_{tag}_reached_n"] = len(reached)
            if len(reached):
                s[f"{g}_{tag}_delay_med"], s[f"{g}_{tag}_delay_q1"], s[f"{g}_{tag}_delay_q3"] = \
                    q3(reached[f"conspic_{tag}_delay_s"])
                s[f"{g}_{tag}_span_med"] = q3(reached[f"conspic_{tag}_span_s"])[0]
                s[f"{g}_{tag}_lt1"] = float((reached[f"conspic_{tag}_span_s"] < 1).mean())
                for r in C.PROCEDURE_RATES:
                    s[f"{g}_{tag}_loss_r{r}"] = float(reached[f"conspic_{tag}_loss_r{r}"].mean())
    if g == "ad" and rec is not None and len(rec):
        for r in C.PROCEDURE_RATES:
            s[f"proc_any_r{r}"] = float(rec[f"any_lost_r{r}"].mean())
            if f"wd_any_lost_r{r}" in rec:
                s[f"proc_wd_any_r{r}"] = float(rec[f"wd_any_lost_r{r}"].mean())
        s["proc_n"] = len(rec)
    return s


def all_stats(df, rec):
    ad, hp = df[df.histology == C.PRIMARY_CLASS], df[df.histology == C.COMPARATOR_CLASS]
    s = {}
    s.update(group_stats(ad, rec, "ad"))
    s.update(group_stats(hp, None, "hp"))
    dad, dhp = ad[ad.region == "distal"], hp[hp.region == "distal"]
    s["distal_ad_n"], s["distal_hp_n"] = len(dad), len(dhp)
    if len(dad) and len(dhp):
        s["distal_ad_lt1"] = float((dad.first_span_s < 1).mean())
        s["distal_hp_lt1"] = float((dhp.first_span_s < 1).mean())
        s["distal_diff_lt1"] = s["distal_ad_lt1"] - s["distal_hp_lt1"]
        s["distal_diff_loss_r1"] = float(dad.loss_r1.mean() - dhp.loss_r1.mean())
        s["distal_diff_span_med"] = float(dad.first_span_s.median() - dhp.first_span_s.median())
    return s


def min_rate(means, target):
    for r in C.SWEEP_RATES:
        if means.get(r, np.inf) <= target + 1e-12:
            return r
    return np.nan


def main():
    t0 = time.time()
    lesions = json.loads((C.DERIVED / "lesions.json").read_text())
    vi = pd.read_csv(C.RAW / "video_info.csv")
    nfr = dict(zip(vi.unique_video_name, vi.num_frames))
    phase_info, rows = {}, []
    cache = {}
    for L in lesions:
        v = L["video"]
        if v not in cache:
            ph, info = load_phase(v, int(nfr[v]), L.get("index_base", 0))
            cache[v] = (ph, load_boxes(v))
            phase_info[v] = info
        rows.append(lesion_extra(L, *cache[v]))
    df = pd.DataFrame(rows)

    # per-procedure, shared clock, adenomas only
    recs = []
    for v, d in df[df.histology == C.PRIMARY_CLASS].groupby("video"):
        r_ = dict(video=v, cohort=d.cohort.iloc[0], n_adenomas=len(d))
        for r in C.PROCEDURE_RATES:
            r_[f"any_lost_r{r}"] = any_lost_shared_clock(d._first_runs.tolist(), d.fps.tolist(),
                                                         r, C.N_PHASE_PROCEDURE)
            if "_wd_runs" in d and d._wd_runs.notna().any():
                w = d[d._wd_runs.notna()]
                r_[f"wd_any_lost_r{r}"] = any_lost_shared_clock(w._wd_runs.tolist(), w.fps.tolist(),
                                                                r, C.N_PHASE_PROCEDURE)
        recs.append(r_)
    rec = pd.DataFrame(recs)

    point = all_stats(df, rec)
    for g in ("ad", "hp"):
        means = {r: point.get(f"{g}_loss_r{r:g}", np.nan) for r in C.SWEEP_RATES}
        point[f"{g}_minrate_1pct"] = min_rate(means, 0.01)
        point[f"{g}_minrate_5pct"] = min_rate(means, 0.05)

    # bootstrap: whole recordings, stratified by clinical study, as in analysis.py
    rng = np.random.default_rng(C.SEED)
    pool = df[df.histology.isin([C.PRIMARY_CLASS, C.COMPARATOR_CLASS])]
    recmap = pool.groupby("video").cohort.first()
    strata = recmap.groupby(recmap).groups
    stratified = all(len(v) >= C.MIN_RECORDINGS_PER_COHORT_FOR_STRATA for v in strata.values())
    rows_of = {v: np.where(df.video.to_numpy() == v)[0] for v in recmap.index}
    rec_of = {v: np.where(rec.video.to_numpy() == v)[0] for v in recmap.index} if len(rec) else {}
    reps = []
    for _ in range(C.N_BOOT):
        if stratified:
            vids = np.concatenate([rng.choice(list(v), size=len(v), replace=True) for v in strata.values()])
        else:
            vids = rng.choice(recmap.index.to_numpy(), size=len(recmap), replace=True)
        li = np.concatenate([rows_of[v] for v in vids])
        ri = np.concatenate([rec_of.get(v, np.zeros(0, int)) for v in vids]) if len(rec) else None
        reps.append(all_stats(df.iloc[li], rec.iloc[ri] if ri is not None else None))
    boot = pd.DataFrame(reps)
    ci = {k: [float(np.nanpercentile(boot[k], 2.5)), float(np.nanpercentile(boot[k], 97.5))]
          for k in boot.columns if boot[k].notna().any()}

    df.drop(columns=[c for c in df.columns if c.startswith("_")]).to_csv(
        C.RESULTS / "extra_lesion_level.csv", index=False)
    rec.to_csv(C.RESULTS / "extra_recording_level.csv", index=False)
    json.dump(dict(raw=point, ci=ci, phase_files=phase_info, boot_stratified=stratified,
                   settings=dict(sweep_rates=C.SWEEP_RATES, procedure_rates=C.PROCEDURE_RATES,
                                 n_phase_procedure=C.N_PHASE_PROCEDURE,
                                 sustained_view_s=C.SUSTAINED_VIEW_S,
                                 box_area_thresholds=C.BOX_AREA_THRESHOLDS, n_boot=C.N_BOOT,
                                 seed=C.SEED)),
              open(C.RESULTS / "extra_results.json", "w"), indent=1, default=float)

    def p(k, pct=True, dec=1):
        v = point.get(k, np.nan)
        if v is None or not np.isfinite(v):
            return "NA"
        f = 100 if pct else 1
        c = ci.get(k)
        txt = f"{v * f:.{dec}f}"
        return txt + (f" ({c[0] * f:.{dec}f} to {c[1] * f:.{dec}f})" if c else "")

    def m(k, dec=2):
        return " / ".join("NA" if not np.isfinite(point.get(f"{k}_{s}", np.nan))
                          else f"{point[f'{k}_{s}']:.{dec}f}" for s in ("med", "q1", "q3"))

    missing_phase = [v for v, i in phase_info.items() if i.get("phase_file") != "ok"]
    lines = ["# Exploratory results (median / Q1 / Q3, or mean % with 95% CI)", "",
             f"Phase files missing for: {missing_phase or 'none'}", "",
             "## X1 Procedure phase at first view (adenoma)",
             f"- insertion {point.get('ad_first_insertion_n')}, withdrawal {point.get('ad_first_withdrawal_n')}, "
             f"outside {point.get('ad_first_outside_n')}, unknown {point.get('ad_first_unknown_n')}, "
             f"no labels {point.get('ad_first_no_labels_n')}",
             f"- share first seen during insertion: {p('ad_first_insertion_share')}",
             f"- insertion-first: minutes until first withdrawal view {m('ad_ins_to_wd_min')}",
             f"- first withdrawal view duration, s: {m('ad_wd_span')}; under 1 s {p('ad_wd_lt1')}",
             f"- first withdrawal view lost at 1/2/5/10 fps: {p('ad_wd_loss_r1')} / {p('ad_wd_loss_r2')} / "
             f"{p('ad_wd_loss_r5')} / {p('ad_wd_loss_r10')}",
             f"- hyperplastic share first seen during insertion: {p('hp_first_insertion_share')}", "",
             "## X2 After the first view (adenoma)",
             f"- time until seen again, s: {m('ad_return')}",
             f"- time until a view of at least {C.SUSTAINED_VIEW_S:g} s, s: {m('ad_sustained')}",
             f"- time until last annotated frame, min: {m('ad_lastframe_min')}",
             f"- separate views: {m('ad_views', 0)}", "",
             "## X3 Box size and position (adenoma)",
             f"- box area at first frame, % of image: {m('ad_box_first')}",
             f"- box area during longest view, %: {m('ad_box_longest')}",
             f"- first frame smaller than longest view: {p('ad_box_first_smaller_share')}",
             f"- centre distance first frame / longest view: {m('ad_cdist_first')} | {m('ad_cdist_longest')}",
             *[f"- box >= {t * 100:g}%: reached {point.get(f'ad_a{t * 1000:g}_reached_n')}, delay s "
               f"{m(f'ad_a{t * 1000:g}_delay')}, first view s {point.get(f'ad_a{t * 1000:g}_span_med', np.nan):.2f}, "
               f"lost 1 fps {p(f'ad_a{t * 1000:g}_loss_r1')}, 2 fps {p(f'ad_a{t * 1000:g}_loss_r2')}"
               for t in C.BOX_AREA_THRESHOLDS], "",
             "## X4 Loss across rates (adenoma first view)",
             *[f"- {r:g} fps: {p(f'ad_loss_r{r:g}')}   hyperplastic {p(f'hp_loss_r{r:g}')}" for r in C.SWEEP_RATES],
             f"- lowest rate with mean loss <= 1%: {point.get('ad_minrate_1pct')} fps; <= 5%: "
             f"{point.get('ad_minrate_5pct')} fps", "",
             "## X5 Per procedure (recordings with adenomas, shared clock)",
             f"- recordings: {point.get('proc_n')}",
             *[f"- {r} fps: first view of >= 1 adenoma lost {p(f'proc_any_r{r}')}; "
               f"withdrawal view {p(f'proc_wd_any_r{r}')}" for r in C.PROCEDURE_RATES], "",
             "## X6 Distal colon only, adenoma minus hyperplastic",
             f"- n {point.get('distal_ad_n')} vs {point.get('distal_hp_n')}; share under 1 s difference "
             f"{p('distal_diff_lt1')}; loss at 1 fps difference {p('distal_diff_loss_r1')}; "
             f"median duration difference s {p('distal_diff_span_med', pct=False, dec=2)}",
             "", f"Bootstrap stratified by study: {stratified}. Run time {time.time() - t0:.0f} s."]
    (C.RESULTS / "extra_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
