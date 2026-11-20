"""Tables 1 and 2 as editable Word tables (one per page) and as CSV.

Every number comes from the saved results. Decimals are consistent within a
row: seconds with 2 decimals below 10 s and 1 decimal above, percentages with
1 decimal, counts as integers.

Outputs: results/tables.docx, results/table1.csv, results/table2.csv
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

import config as C
from docx.oxml.ns import qn
from docx_utils import add_rich_text, new_document, page_break, three_line_table

EN, MINUS = "–", "−"


def num(x, dec):
    if x is None or not np.isfinite(x):
        return "NA"
    return f"{x:.{dec}f}".replace("-", MINUS)


def sec_dec(*xs):
    xs = [x for x in xs if x is not None and np.isfinite(x)]
    return 2 if xs and max(abs(x) for x in xs) < 10 else 1


def med_iqr(x, kind="s"):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return "NA"
    m, a, b = np.quantile(x, [.5, .25, .75])
    if kind == "count":
        f = lambda v: f"{v:g}" if float(v).is_integer() else f"{v:.1f}"
        return f"{f(m)} ({f(a)}{EN}{f(b)})"
    d = sec_dec(m, a, b) if kind == "s" else 1 if kind == "min" else 2
    return f"{num(m, d)} ({num(a, d)}{EN}{num(b, d)})"


def npct(k, n):
    return f"{k} ({100 * k / n:.1f})" if n else "NA"


def ci_text(lo, hi):
    """Journal style: "6.4–18.0", or "−8.4 to 6.9" when a bound is negative."""
    lo, hi = str(lo), str(hi)
    neg = lo.lstrip().startswith(("-", MINUS)) or hi.lstrip().startswith(("-", MINUS))
    return f"{lo} to {hi}" if neg else f"{lo}–{hi}"


def pct_ci(v, c, dec=1):
    if v is None or not np.isfinite(v):
        return "NA"
    s = num(100 * v, dec)
    if c and all(np.isfinite(c)):
        s += f" ({ci_text(num(100 * c[0], dec), num(100 * c[1], dec))})"
    return s


def q3(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return np.quantile(x, [.5, .25, .75]) if x.size else (np.nan,) * 3


def med_cells(x, kind="s"):
    """Median and IQR as two separate cells, no brackets."""
    m, a, b = q3(x)
    if not np.isfinite(m):
        return ["NA", ""]
    if kind == "count":
        f = lambda v: f"{v:g}" if float(v).is_integer() else f"{v:.1f}"
        return [f(m), f"{f(a)}{EN}{f(b)}"]
    d = sec_dec(m, a, b) if kind == "s" else 1 if kind == "min" else 2
    return [num(m, d), f"{num(a, d)}{EN}{num(b, d)}"]


def n_cells(k, n):
    return [str(k), f"{100 * k / n:.1f}" if n else "NA"]


def table1(lev, ex):
    """Rows: [label, ad_value, ad_second, hp_value, hp_second]; '##' rows are section rows
    whose remaining items are the sub-column labels."""
    groups = [("Adenoma", C.PRIMARY_CLASS), ("Hyperplastic polyp", C.COMPARATOR_CLASS)]
    L = {k: lev[lev.histology == k] for _, k in groups}
    X = {k: ex[ex.histology == k] if ex is not None else None for _, k in groups}
    top = [f"{name}, n = {len(L[k])}" for name, k in groups]

    def row(label, fn):
        out = [label]
        for _, k in groups:
            out += fn(L[k], X[k])
        return out
    rows = [["## Number of lesions", "n", "%", "n", "%"],
            row("Recordings with at least one lesion", lambda d, x: [str(d.video.nunique()), ""]),
            row("Size 5 mm or smaller", lambda d, x: n_cells(int((d.size_mm <= C.SIZE_CUT_MM).sum()), len(d))),
            row("Proximal colon", lambda d, x: n_cells(int((d.region == "proximal").sum()), len(d)))]
    for c in sorted(lev.cohort.astype(str).str.zfill(3).unique()):
        rows.append(row(f"From clinical study {c}",
                        lambda d, x, c=c: n_cells(int((d.cohort.astype(str).str.zfill(3) == c).sum()), len(d))))
    rows += [row("First view shorter than 1 s", lambda d, x: n_cells(int((d.first_span_s_g02 < 1).sum()), len(d))),
             row("First view shorter than 2 s", lambda d, x: n_cells(int((d.first_span_s_g02 < 2).sum()), len(d)))]
    if ex is not None and "phase_first_view" in ex and \
            ex.phase_first_view.isin(["insertion", "withdrawal"]).any():
        rows.append(row("First seen during insertion",
                        lambda d, x: n_cells(int((x.phase_first_view == "insertion").sum()), len(x))))
    rows += [["## Timing and size", "Median", "IQR", "Median", "IQR"],
             row("Duration of the first view, s", lambda d, x: med_cells(d.first_span_s_g02))]
    if ex is not None and "box_area_first_frame_pct" in ex and ex.box_area_first_frame_pct.notna().any():
        rows.append(row("Box at the first frame, % of screen",
                        lambda d, x: med_cells(x.box_area_first_frame_pct, "pct")))
        rows.append(row("Box during the longest view, % of screen",
                        lambda d, x: med_cells(x.box_area_longest_view_pct, "pct")))
    rows.append(row("Separate views, number", lambda d, x: med_cells(d.n_episodes_g02, "count")))
    if ex is not None:
        rows += [row("Time until seen again, s", lambda d, x: med_cells(x.return_gap_s)),
                 row(f"Time until a view of {C.SUSTAINED_VIEW_S:g} s or longer, s",
                     lambda d, x: med_cells(x.time_to_sustained_s))]
    rows.append(row("Time until the longest view, s", lambda d, x: med_cells(d.time_to_longest_s)))
    if ex is not None:
        rows.append(row("Time until the last annotated frame, min",
                        lambda d, x: med_cells(x.time_to_last_frame_min, "min")))
    foot = ("A view joins annotated frames across gaps of up to 0.2 s. The first view runs from the first to the "
            "last annotated frame of the first view. Proximal colon covers the cecum to the transverse colon. "
            "Times count from the first annotated frame, except time until seen again, which counts from the "
            "end of the first view. The last annotated frame marks removal, because annotation ran backward "
            "from resection. IQR, interquartile range; s, seconds; min, minutes.")
    return top, rows, foot


def table2(R, X, Dl=None):
    """Cells are (value, second line). The second line is the 95% CI, or empty."""
    F, raw = R["fmt"], R["raw"]
    xr, xc = X["raw"], X["ci"]
    rates = C.PROCEDURE_RATES

    def fmt_ci(lo, hi):
        return ci_text(lo, hi).replace("-", MINUS)

    def pci(key):
        lo, hi = F.get(key + "_lo"), F.get(key + "_hi")
        return (str(F.get(key, "NA")).replace("-", MINUS), fmt_ci(lo, hi) if lo is not None else "")

    def xci(key):
        v, c = xr.get(key), xc.get(key)
        if v is None or not np.isfinite(v):
            return ("NA", "")
        ci = fmt_ci(num(100 * c[0], 1), num(100 * c[1], 1)) if c and all(np.isfinite(c)) else ""
        return (num(100 * v, 1), ci)

    plain = lambda v: (str(v).replace("-", MINUS), "")
    n = int(raw.get("ad_n", 0))
    tag = f"a{C.BOX_AREA_MAIN * 1000:g}"
    rows = [["## Main analysis, adenomas"],
            ["First view lost, %"] + [pci(f"ad_loss_r{r}") for r in rates],
            ["Predicted by the duration rule, %"] + [plain(F.get(f"ad_fvis_r{r}")) for r in rates],
            ["Adenomas that can lose their first view, %"]
            + [plain(f"{100 * raw.get(f'ad_nany_r{r}', 0) / n:.1f}") for r in rates],
            ["Annotated frame kept within 3 s, %"] + [pci(f"ad_ret_w3_r{r}") for r in rates]]
    if Dl:
        def dci(key, r):
            v = Dl["ad"].get(f"{key}_r{r}")
            if v is None or not np.isfinite(v["value"]):
                return ("–", "")
            return (num(v["value"], 2), fmt_ci(num(v["ci"][0], 2), num(v["ci"][1], 2)))
        rows += [["Delay to the first kept frame, 95th percentile, s"] + [dci("p95", r) for r in rates],
                 ["Delay when the first view is lost, median, s"] + [dci("lostmed", r) for r in rates]]
    rows += [
            ["Procedures in which at least one adenoma loses its first view, %"]
            + [xci(f"proc_any_r{r}") for r in rates],
            ["## Other definitions and checks, first view lost, %"],
            ["First view during withdrawal"] + [xci(f"ad_wd_loss_r{r}") for r in rates],
            *[[f"First view starting once the box covers {t * 100:g}% of the screen"]
              + [xci(f"ad_a{t * 1000:g}_loss_r{r}") for r in rates] for t in C.BOX_AREA_THRESHOLDS],
            ["No gap allowed within a view"] + [plain(F.get(f"ad_g0_loss_r{r}")) for r in rates],
            ["Gaps up to 0.5 s joined"] + [plain(F.get(f"ad_g05_loss_r{r}")) for r in rates],
            ["Gaps up to 1 s joined"] + [plain(F.get(f"ad_g1_loss_r{r}")) for r in rates],
            ["Equal weight per recording"] + [pci(f"ad_recw_loss_r{r}") for r in rates],
            ["One clinical study left out, lowest to highest"]
            + [plain(f"{F.get(f'loco_loss_r{r}_min')}{EN}{F.get(f'loco_loss_r{r}_max')}") for r in rates],
            ["## Hyperplastic polyps"],
            ["First view lost, %"] + [pci(f"hp_loss_r{r}") for r in rates],
            ["Adenoma minus hyperplastic polyp, percentage points"] + [pci(f"cmp_loss_r{r}") for r in rates]]
    top = ["Sampling rate, frames per second"] + [str(r) for r in rates]
    foot = (f"Values are means over the {n} adenomas, over the {int(xr.get('ad_wd_n', 0))} adenomas with a view "
            f"during withdrawal, {int(xr.get('ad_first_withdrawal_n', 0))} of them first seen during withdrawal, over the "
            f"{int(xr.get('proc_n', 0))} procedures with at least one adenoma, or over the "
            f"{int(raw.get('hp_n', 0))} hyperplastic polyps. The small second line in a cell gives the 95% "
            "confidence interval. The duration rule predicts loss as 1 − rate × duration. Delays pool every "
            "adenoma and clock position, and a dash means that no first view is lost. All adenomas reach every "
            "box threshold. s, seconds.")
    return top, rows, foot


# ---------- Word rendering: real tables, readable font, no brackets ----------
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.shared import Inches, Pt, RGBColor
from docx_utils import set_cell_border

BODY_PT, SUB_PT, GREY = 10.5, 8.5, RGBColor(0x55, 0x55, 0x55)
LINE = {"val": "single", "sz": 8}


def _para(cell, text, size=BODY_PT, bold=False, italic=False, color=None, align=WD_ALIGN_PARAGRAPH.CENTER,
          first=True):
    p = cell.paragraphs[0] if first else cell.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.space_before = Pt(1.5 if first else 0)
    pf.space_after = Pt(1.5)
    r = p.add_run(text)
    r.font.size, r.bold, r.italic = Pt(size), bold, italic
    if color is not None:
        r.font.color.rgb = color
    return p


def _widths(t, widths):
    t.autofit = False
    for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[j] * 1440)))
    for row in t.rows:
        for j, c in enumerate(row.cells):
            c.width = Inches(widths[j])


def _keep_together(t):
    rows = t.rows
    for i, row in enumerate(rows):
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.keep_with_next = i < len(rows) - 1


def render_table1(doc, title, top, rows, foot):
    widths = [2.7, 0.95, 0.95, 0.95, 0.95]
    tp = doc.add_paragraph(); tp.paragraph_format.keep_with_next = True
    r = tp.add_run(title); r.bold = True; r.font.size = Pt(11)
    t = doc.add_table(rows=1, cols=5)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    h = t.rows[0].cells
    _para(h[0], "", bold=True)
    a = h[1].merge(h[2]); b = h[3].merge(h[4])
    _para(a, top[0], bold=True); _para(b, top[1], bold=True)
    for c in t.rows[0].cells:
        set_cell_border(c, top=LINE, bottom=LINE)
    for row in rows:
        cells = t.add_row().cells
        if str(row[0]).startswith("##"):
            _para(cells[0], row[0][2:].strip(), italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
            for j in range(1, 5):
                _para(cells[j], row[j], italic=True, color=GREY)
            continue
        _para(cells[0], row[0], align=WD_ALIGN_PARAGRAPH.LEFT)
        for j in range(1, 5):
            _para(cells[j], row[j])
    for c in t.rows[-1].cells:
        set_cell_border(c, bottom=LINE)
    _widths(t, widths); _keep_together(t)
    fp = doc.add_paragraph(); fr = fp.add_run(foot); fr.font.size = Pt(9)
    fp.paragraph_format.space_before = Pt(3)


def render_table2(doc, title, top, rows, foot):
    widths = [2.7, 0.95, 0.95, 0.95, 0.95]
    tp = doc.add_paragraph(); tp.paragraph_format.keep_with_next = True
    r = tp.add_run(title); r.bold = True; r.font.size = Pt(11)
    t = doc.add_table(rows=2, cols=5)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    h0, h1 = t.rows[0].cells, t.rows[1].cells
    _para(h0[0], "")
    m = h0[1].merge(h0[4]); _para(m, top[0], bold=True)
    _para(h1[0], "")
    for j in range(1, 5):
        _para(h1[j], top[j], bold=True)
    for c in h0:
        set_cell_border(c, top=LINE)
    for c in h1:
        set_cell_border(c, bottom=LINE)
    for row in rows:
        cells = t.add_row().cells
        if str(row[0]).startswith("##"):
            m = cells[0].merge(cells[-1])
            _para(m, row[0][2:].strip(), italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
            continue
        _para(cells[0], row[0], align=WD_ALIGN_PARAGRAPH.LEFT)
        for j in range(1, 5):
            v, sub = row[j]
            _para(cells[j], v)
            if sub:
                _para(cells[j], sub, size=SUB_PT, color=GREY, first=False)
    for c in t.rows[-1].cells:
        set_cell_border(c, bottom=LINE)
    _widths(t, widths); _keep_together(t)
    fp = doc.add_paragraph(); fr = fp.add_run(foot); fr.font.size = Pt(9)
    fp.paragraph_format.space_before = Pt(3)


def main():
    lev = pd.read_csv(C.RESULTS / "lesion_level_results.csv", dtype={"cohort": str})
    exp = C.RESULTS / "extra_lesion_level.csv"
    ex = pd.read_csv(exp, dtype={"cohort": str}) if exp.exists() else None
    R = json.load(open(C.RESULTS / "results.json"))
    xp = C.RESULTS / "extra_results.json"
    X = json.load(open(xp)) if xp.exists() else {"raw": {}, "ci": {}}
    top1, r1, f1 = table1(lev, ex)
    dp = C.RESULTS / "delay_results.json"
    top2, r2, f2 = table2(R, X, json.load(open(dp)) if dp.exists() else None)
    cols1 = ["Characteristic", f"{top1[0]}: n or median", f"{top1[0]}: % or IQR",
             f"{top1[1]}: n or median", f"{top1[1]}: % or IQR"]
    pd.DataFrame([x for x in r1 if not str(x[0]).startswith("##")], columns=cols1).to_csv(
        C.RESULTS / "table1.csv", index=False)
    flat = []
    for x in r2:
        if str(x[0]).startswith("##"):
            continue
        out = [x[0]]
        for v, sub in x[1:]:
            out += [v, sub]
        flat.append(out)
    cols2 = ["Outcome"] + [f"{r} fps {k}" for r in C.PROCEDURE_RATES for k in ("value", "95% CI")]
    pd.DataFrame(flat, columns=cols2).to_csv(C.RESULTS / "table2.csv", index=False)
    doc = new_document(double=False, landscape=False)
    render_table1(doc, "Table 1. Characteristics of adenomas and hyperplastic polyps and how they first appear",
                  top1, r1, f1)
    page_break(doc)
    render_table2(doc, "Table 2. Loss of the first view of adenomas under periodic frame sampling",
                  top2, r2, f2)
    doc.save(C.RESULTS / "tables.docx")
    print("Tables written to results/tables.docx")


if __name__ == "__main__":
    main()
