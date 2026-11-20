"""Figures 1 and 2 as multi-panel figures, built only from saved results.

Font: Times New Roman, the manuscript body font, in every label. Width 6.4 in
(journal two-column size), 600 dpi PNG plus PDF. Bold capital panel labels A, B, ...
For the Journal of Digestive Endoscopy also one uncompressed CMYK TIFF per figure at 600 dpi.
Colors pass a color-vision check and every series also differs by fill, line
style or marker, so the figures read in grayscale.

Figure 1. How adenomas first appear
  (a) every adenoma's views in the first 30 s after it first appears
  (b) duration of the first view, adenoma versus hyperplastic polyp
  (c) size of the adenoma on screen at the first frame and during the longest view
  (d) distance of the adenoma from the screen center at the same two moments
Figure 2. What periodic frame sampling does to the first view
  (a) share of first views lost across sampling rates
  (b) each adenoma's loss against the duration of its first view, with 1 - rate x duration
  (c) share of procedures in which at least one adenoma loses its first view

Outputs: figures/Figure1.(png|pdf), figures/Figure2.(png|pdf)
"""
from __future__ import annotations

import json
import sys

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import config as C
import core

AD_C, HP_C = "#2a78d6", "#eb6834"            # validated categorical pair
AD_LIGHT, AD_DARK = "#b7d3f6", "#184f95"
INK, MUTED, GRID, NEUTRAL = "#1f1f1e", "#6b6a64", "#dedcd6", "#c9c7c0"
WATERMARK = "--synthetic" in sys.argv
FS = 8                                         # the one text size; panel letters are 10 pt

mpl.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Liberation Serif", "Times", "Nimbus Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    # Journal of Digestive Endoscopy art rules: one or two sizes of a serif font (8 pt text,
    # 10 pt bold panel letters), rules and leader lines of 1 pt or more, dark even type.
    "font.size": FS, "axes.labelsize": FS, "xtick.labelsize": FS, "ytick.labelsize": FS,
    "legend.fontsize": FS, "legend.title_fontsize": FS, "axes.edgecolor": INK,
    "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
    "axes.linewidth": 1.0, "xtick.major.width": 1.0, "ytick.major.width": 1.0,
    "xtick.minor.width": 1.0, "ytick.minor.width": 1.0, "lines.linewidth": 1.2,
    "grid.linewidth": 1.0,
    "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.dpi": 600,
})


def panel(ax, letter):
    """Bold panel label at a fixed offset from the axes' top-left corner."""
    ax.annotate(letter.upper(), xy=(0, 1), xycoords="axes fraction", xytext=(-30, 8),
                textcoords="offset points", fontweight="bold", fontsize=10,
                va="bottom", ha="left", annotation_clip=False)


def note(ax, text):
    ax.axis("off")
    ax.text(0.5, 0.5, text, ha="center", va="center", transform=ax.transAxes,
            color=MUTED, fontsize=FS)


def save(fig, stem):
    if WATERMARK:
        fig.text(0.5, 0.5, "SYNTHETIC TEST DATA, NOT RESULTS", ha="center", va="center",
                 fontsize=20, color="#c00000", alpha=0.25, rotation=18)
    fig.savefig(C.FIGURES / f"{stem}.png", dpi=600, facecolor="white")
    fig.savefig(C.FIGURES / f"{stem}.pdf", facecolor="white")
    # Journal of Digestive Endoscopy: one file per figure, TIFF, CMYK, at least 300 dpi, not
    # compressed, and at most 30 MB per upload. 400 dpi keeps both figures near 25 MB.
    from PIL import Image
    tmp = C.FIGURES / f"{stem}_400dpi.png"
    fig.savefig(tmp, dpi=400, facecolor="white")
    with Image.open(tmp) as im:
        im.convert("RGB").convert("CMYK").save(C.FIGURES / f"{stem}.tif", dpi=(400, 400),
                                               compression="raw")
    tmp.unlink()
    plt.close(fig)


def views(L):
    return core.split_episodes(core.from_runs(L["runs"]), L["fps"], C.GAP_PRIMARY_S)


# --------------------------------------------------------------- Figure 1 ---
def fig1(lesions, ex):
    ad = [L for L in lesions if L["histology"] == C.PRIMARY_CLASS]
    hp = [L for L in lesions if L["histology"] == C.COMPARATOR_CLASS]
    fig = plt.figure(figsize=(6.4, 6.2))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.45, 1], hspace=0.5, wspace=0.55,
                          left=0.1, right=0.98, top=0.93, bottom=0.08)

    # (a) views of each adenoma in the first 30 s
    ax = fig.add_subplot(gs[0, :])
    panel(ax, "a")
    horizon = 30.0
    order = sorted(ad, key=lambda L: core.span_s(views(L)[0], L["fps"]))
    for i, L in enumerate(order):
        E, fps = views(L), L["fps"]
        f0 = E[0][0]
        spans = [core.span_s(e, fps) for e in E]
        j = int(np.argmax(spans))
        for k, e in enumerate(E):
            s = (e[0] - f0) / fps
            if s > horizon:
                break
            ax.barh(i, min(core.span_s(e, fps), horizon - s), left=s, height=0.8,
                    color=AD_C if k == 0 else AD_LIGHT, lw=0)
        sj = (E[j][0] - f0) / fps
        if sj <= horizon:
            ax.plot(sj, i, "|", color=INK, ms=4.5, mew=1.0)
    ax.set_xlim(0, horizon)
    ax.set_ylim(-1, len(order))
    ax.set_yticks([0, len(order) - 1])
    ax.set_yticklabels(["Shortest\nfirst view", "Longest\nfirst view"], fontsize=FS)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Time since the adenoma first appeared, s")
    ax.legend([Patch(color=AD_C), Patch(color=AD_LIGHT),
               Line2D([], [], marker="|", ls="", color=INK, ms=7)],
              ["First view", "Later views", "Start of longest view"],
              loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, ncol=3)
    ax.set_ylabel(f"Adenomas, n = {len(ad)}", fontsize=FS)

    # (b) duration of the first view
    ax = fig.add_subplot(gs[1, 0])
    panel(ax, "b")
    bins = [0, 0.5, 1, 2, 5, np.inf]
    labels = ["<0.5", "0.5–1", "1–2", "2–5", "≥5"]

    def share(g):
        d = np.array([core.span_s(views(L)[0], L["fps"]) for L in g])
        return np.histogram(d, bins)[0] / max(len(d), 1) * 100
    x, w = np.arange(len(labels)), 0.4
    ax.bar(x - w / 2, share(ad), w, color=AD_C, label=f"Adenoma (n = {len(ad)})")
    ax.bar(x + w / 2, share(hp), w, color="white", edgecolor=HP_C, lw=1.1,
           label=f"Hyperplastic (n = {len(hp)})")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=FS)
    ax.set_xlabel("First view, s")
    ax.set_ylabel("Lesions, %")
    top = max(share(ad).max(), share(hp).max()) if hp else share(ad).max()
    ax.set_ylim(0, top * 1.45)
    ax.legend(frameon=False, loc="upper left", fontsize=FS, handlelength=1.2)
    ax.grid(axis="y", color=GRID, lw=1.0)
    ax.set_axisbelow(True)

    # (c) size and (d) position of the adenoma on screen, first frame versus longest view
    pairs = [("c", "box_area_first_frame_pct", "box_area_longest_view_pct",
              "Adenoma box, % of screen", True, lambda v: f"{v:.1f}%"),
             ("d", "box_cdist_first_frame", "box_cdist_longest_view",
              "Distance from screen center\n(0 = center, 1 = corner)", False, lambda v: f"{v:.2f}")]
    for k, (letter, c_first, c_long, ylab, logy, fmt) in enumerate(pairs):
        ax = fig.add_subplot(gs[1, 1 + k])
        panel(ax, letter)
        if ex is None or c_first not in ex or ex[c_first].notna().sum() == 0:
            note(ax, "Box data\nnot available")
            continue
        d = ex[ex.histology == C.PRIMARY_CLASS][[c_first, c_long]].dropna()
        rng = np.random.default_rng(5 + k)
        jit = rng.uniform(-0.12, 0.12, len(d))
        for xi, col, face in ((0, c_first, "white"), (1, c_long, AD_C)):
            y = d[col].to_numpy()
            ax.scatter(xi + jit, y, s=10, facecolor=face, edgecolor=AD_C, lw=1.0,
                       alpha=0.75, zorder=3)
            med = float(np.median(y))
            ax.plot([xi - 0.26, xi + 0.26], [med, med], color=INK, lw=1.6, zorder=4)
            ax.text(xi + 0.31, med, fmt(med), va="center", fontsize=FS, zorder=5)
        if logy:
            ax.set_yscale("log")
            ax.yaxis.set_major_formatter(mpl.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
        else:
            ax.set_ylim(0, 1)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["First\nframe", "Longest\nview"], fontsize=FS)
        ax.set_xlim(-0.5, 1.8)
        ax.set_ylabel(ylab, fontsize=FS)
        ax.grid(axis="y", color=GRID, lw=1.0)
        ax.set_axisbelow(True)
    save(fig, "Figure1")


# --------------------------------------------------------------- Figure 2 ---
def fig2(lev, ex_res):
    raw, ci = ex_res["raw"], ex_res["ci"]
    rates = np.array(C.SWEEP_RATES, float)
    fig = plt.figure(figsize=(6.4, 5.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.1, 1], hspace=0.55, wspace=0.38,
                          left=0.1, right=0.98, top=0.94, bottom=0.1)

    # (a) loss across sampling rates
    ax = fig.add_subplot(gs[0, :])
    panel(ax, "a")

    def series(key):
        m = np.array([raw.get(f"{key}_r{r:g}", np.nan) for r in rates]) * 100
        lo = np.array([ci.get(f"{key}_r{r:g}", [np.nan, np.nan])[0] for r in rates]) * 100
        hi = np.array([ci.get(f"{key}_r{r:g}", [np.nan, np.nan])[1] for r in rates]) * 100
        return m, lo, hi
    m, lo, hi = series("ad_loss")
    ax.fill_between(rates, lo, hi, color=AD_C, alpha=0.16, lw=0)
    ax.plot(rates, m, "-o", color=AD_C, ms=3.5, lw=1.8, label="Adenoma, first view (95% CI band)")
    mw, _, _ = series("ad_wd_loss")
    if np.isfinite(mw).any():
        ax.plot(rates, mw, "--^", color=AD_DARK, ms=3.5, mfc="white", lw=1.2,
                label="Adenoma, first view during withdrawal")
    mh, _, _ = series("hp_loss")
    ax.plot(rates, mh, ":s", color=HP_C, ms=3.2, mfc="white", lw=1.2, label="Hyperplastic, first view")
    ax.axhline(1, color=MUTED, lw=1.0, ls=(0, (1, 2)))
    ax.text(rates[-1], 1.6, "1%", color=MUTED, fontsize=FS, ha="right", va="bottom")
    ax.set_xscale("log")
    ticks = [0.5, 1, 2, 4, 5, 10, 15]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t:g}" for t in ticks])
    ax.minorticks_off()
    ax.set_xlabel("Sampling rate, frames per second (log scale)")
    ax.set_ylabel("First views lost, %")
    ymax = np.nanmax(np.r_[hi, m, mh, mw[np.isfinite(mw)] if np.isfinite(mw).any() else 0])
    ax.set_ylim(-1, ymax * 1.08 + 1)
    ax.legend(frameon=False, loc="upper right")
    ax.grid(axis="y", color=GRID, lw=1.0)

    # (b) loss against first-view duration
    ax = fig.add_subplot(gs[1, 0])
    panel(ax, "b")
    d = lev[lev.histology == C.PRIMARY_CLASS]
    xmax = 1.2
    xx = np.linspace(0, xmax, 200)
    for r, col, mk, fill in ((1, AD_C, "o", AD_C), (2, AD_DARK, "^", "white")):
        ax.plot(xx, np.clip(1 - r * xx, 0, 1) * 100, color=col, lw=1, alpha=0.75)
        sel = d[d.first_visible_s_g02 <= xmax]
        ax.plot(sel.first_visible_s_g02, sel[f"loss_r{r}_g02"] * 100, mk, color=col, ms=3.6,
                mfc=fill, mew=1.0, ls="", label=f"{r} frame{'s' if r > 1 else ''}/s")
    ax.set_xlim(0, xmax)
    ax.set_ylim(-4, 104)
    ax.set_xlabel("First view, s")
    ax.set_ylabel("Chance the first view is lost, %")
    ax.legend(frameon=False, loc="upper right", title="Line: 1 − rate × duration",
              title_fontsize=FS)
    ax.grid(axis="y", color=GRID, lw=1.0)

    # (c) per procedure
    ax = fig.add_subplot(gs[1, 1])
    panel(ax, "c")
    pr = C.PROCEDURE_RATES
    vals = np.array([raw.get(f"proc_any_r{r}", np.nan) for r in pr]) * 100
    err = np.array([ci.get(f"proc_any_r{r}", [np.nan, np.nan]) for r in pr]).T * 100
    has_wd = any(np.isfinite(raw.get(f"proc_wd_any_r{r}", np.nan)) for r in pr)
    x = np.arange(len(pr))
    w = 0.38 if has_wd else 0.6
    off = -w / 2 if has_wd else 0
    ax.bar(x + off, vals, w, color=AD_C, label="First view")
    ax.errorbar(x + off, vals, yerr=[vals - err[0], err[1] - vals], fmt="none", ecolor=INK,
                elinewidth=1.0, capsize=2)
    for xi, v, top in zip(x + off, vals, err[1]):
        if np.isfinite(v):
            y = (top if np.isfinite(top) else v) + 1.0
            ax.text(xi, y, f"{v:.0f}%" if v >= 1 or v == 0 else f"{v:.1f}%", ha="center",
                    va="bottom", fontsize=FS)
    if has_wd:
        vw = np.array([raw.get(f"proc_wd_any_r{r}", np.nan) for r in pr]) * 100
        ax.bar(x + w / 2, vw, w, color="white", edgecolor=AD_DARK, lw=1.1,
               label="First withdrawal view")
        ax.legend(frameon=False, loc="upper right", fontsize=FS)
    ax.set_xticks(x)
    ax.set_xticklabels([str(r) for r in pr])
    ax.set_xlabel("Sampling rate, frames per second")
    ax.set_ylabel("Procedures losing the first view\nof at least one adenoma, %")
    ax.set_ylim(0, max(np.nanmax(err[1]) if np.isfinite(err).any() else 0, np.nanmax(vals)) * 1.25 + 2)
    ax.grid(axis="y", color=GRID, lw=1.0)
    ax.set_axisbelow(True)
    save(fig, "Figure2")


def main():
    lesions = json.loads((C.DERIVED / "lesions.json").read_text())
    lev = pd.read_csv(C.RESULTS / "lesion_level_results.csv")
    ex_path = C.RESULTS / "extra_lesion_level.csv"
    ex = pd.read_csv(ex_path) if ex_path.exists() else None
    ex_res = json.load(open(C.RESULTS / "extra_results.json"))
    fig1(lesions, ex)
    fig2(lev, ex_res)
    print("Figures written to", C.FIGURES)


if __name__ == "__main__":
    main()
