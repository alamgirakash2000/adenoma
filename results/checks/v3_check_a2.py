"""Version 3 (task v4, Part A), Step A2 checks 1 to 4.

1. results/extra_results.json versus results/checks/extra_results_v2.json: only keys about the
   box-size onset may differ. In the file these are the X3 keys ad_a5_*, ad_a10_*, ad_a20_*,
   hp_a5_* ... (the lesion-level columns are named conspic_*); everything else must be identical.
2. results/results.json and data/derived/lesions.json byte-identical to the pre-v3 copies
   (results/checks/results_v1.json and lesions_v1.json, which equal the v2 files).
3. Expected values (rounded as in the task) from extra_results.json and delay_results.json.
4. Figure files: TIFF is CMYK, 600 dpi, uncompressed (Pillow). PDF: text fonts and sizes, and the
   thinnest stroked line (pdfplumber).

Run from the project root:  python results/checks/v3_check_a2.py
"""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
R, CK = ROOT / "results", ROOT / "results" / "checks"
OK = []


def mark(name, cond, detail=""):
    OK.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}{'  ' + detail if detail else ''}")


def same(a, b):
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def pdf_operators(path):
    """Parse a matplotlib PDF: text runs with their Tf size and font, the line widths set with
    'w', and any stroke (S, s, B, B*, b, b*) painted while the current width is below 1 pt.
    Form XObjects (markers) are drawn with the width in force at the 'Do' that uses them."""
    import zlib
    raw = path.read_bytes()
    objs = {}
    for m in re.finditer(rb"(\d+) 0 obj\s*(<<.*?>>)\s*stream\r?\n(.*?)endstream", raw, re.S):
        try:
            objs[m.group(1)] = (m.group(2), zlib.decompress(m.group(3)))
        except zlib.error:
            pass
    fontmap = {}
    for fm in re.finditer(rb"/(F\d+) (\d+) 0 R", raw):
        o = re.search(rb"\b" + fm.group(2) + rb" 0 obj\s*<<(.*?)>>", raw, re.S)
        if o:
            b = re.search(rb"/BaseFont /([\w+-]+)", o.group(1))
            if b:
                fontmap[fm.group(1).decode()] = b.group(1).decode().split("+")[-1]
    txt, widths, thin = [], set(), []
    tok = re.compile(rb"/(F\d+) ([\d.]+) Tf|\[((?:\((?:\.|[^\)])*\)|[^\[\]()])*)\]\s*TJ|([\d.]+) w\b|(?<![\w/])(S|s|B\*?|b\*?|f\*?|Do)(?![\w*])", re.S)
    for d, s in objs.values():
        if b"/Subtype /Form" in d or b"/Subtype/Form" in d:
            continue                      # markers: checked at their Do in the page stream
        cur_f, cur_s, w = None, None, 1.0
        for m in tok.finditer(s):
            if m.group(1):
                cur_f, cur_s = fontmap.get(m.group(1).decode(), m.group(1).decode()), float(m.group(2))
            elif m.group(3) is not None:
                t = b"".join(re.findall(rb"\((.*?)(?<!\\)\)", m.group(3), re.S)).replace(b"\x00", b"")
                txt.append((cur_s, cur_f, t.decode("latin-1").replace("\\", "")))
            elif m.group(4):
                w = float(m.group(4))
                widths.add(w)
            elif m.group(5) in (b"S", b"s", b"B", b"B*", b"b", b"b*", b"Do") and w < 1.0 - 1e-9:
                thin.append((w, m.group(5).decode(), m.start()))
    return txt, widths, thin


def main():
    print("== A2.1 extra_results.json versus v2")
    v3 = json.loads((R / "extra_results.json").read_text())
    v2 = json.loads((CK / "extra_results_v2.json").read_text())
    onset = re.compile(r"^(ad|hp)_a(5|10|20)_")
    for part in ("raw", "ci"):
        k2, k3 = set(v2[part]), set(v3[part])
        diff = sorted(k for k in k2 & k3 if not same(v2[part][k], v3[part][k]))
        bad = [k for k in diff if not (onset.match(k) or k.startswith("conspic_"))]
        added, removed = sorted(k3 - k2), sorted(k2 - k3)
        mark(f"{part}: differing keys are all box-onset keys", not bad and not added and not removed,
             f"{len(diff)} differ ({sorted(set(k.split('_')[1] for k in diff))}); other {bad[:5]}; "
             f"added {added[:5]}; removed {removed[:5]}")
    for part in ("phase_files", "settings", "boot_stratified"):
        mark(f"{part} unchanged", same(v2.get(part), v3.get(part)))

    print("\n== A2.2 primary files byte-identical")
    for cur, ref in ((R / "results.json", CK / "results_v1.json"),
                     (ROOT / "data" / "derived" / "lesions.json", CK / "lesions_v1.json")):
        mark(f"{cur.name} == {ref.name}", cur.read_bytes() == ref.read_bytes())

    print("\n== A2.3 expected values")
    x, c = v3["raw"], v3["ci"]
    D = json.loads((R / "delay_results.json").read_text())["ad"]

    def pct(k):
        return round(100 * x[k], 1)

    def pci(k):
        return (pct(k), round(100 * c[k][0], 1), round(100 * c[k][1], 1))

    def dv(k):
        return round(D[k]["value"], 2)

    def dci(k):
        return (dv(k), round(D[k]["ci"][0], 2), round(D[k]["ci"][1], 2))
    checks = [
        ("1% onset lost at 1 fps = 15.6 (9.0 to 22.4)", pci("ad_a10_loss_r1"), (15.6, 9.0, 22.4)),
        ("1% onset lost at 2 fps = 7.0 (2.8 to 11.3)", pci("ad_a10_loss_r2"), (7.0, 2.8, 11.3)),
        ("1% onset lost at 5 fps = 1.2 (0.0 to 3.2)", pci("ad_a10_loss_r5"), (1.2, 0.0, 3.2)),
        ("1% onset lost at 10 fps = 0.0", pct("ad_a10_loss_r10"), 0.0),
        ("0.5% onset lost at 1 fps = 12.8", pct("ad_a5_loss_r1"), 12.8),
        ("0.5% onset lost at 2 fps = 4.7", pct("ad_a5_loss_r2"), 4.7),
        ("2% onset lost at 1 fps = 9.4", pct("ad_a20_loss_r1"), 9.4),
        ("2% onset lost at 2 fps = 4.8", pct("ad_a20_loss_r2"), 4.8),
        ("delay to 1% onset median 0.10 (IQR 0.04 to 0.65)",
         tuple(round(x[f"ad_a10_delay_{s}"], 2) for s in ("med", "q1", "q3")), (0.10, 0.04, 0.65)),
        ("first view under 1% onset median 2.44 s", round(x["ad_a10_span_med"], 2), 2.44),
        ("X7 1 fps p95 2.64 (1.48 to 3.92)", dci("p95_r1"), (2.64, 1.48, 3.92)),
        ("X7 1 fps median when lost 2.27 (1.70 to 3.24)", dci("lostmed_r1"), (2.27, 1.70, 3.24)),
        ("X7 1 fps maximum 14.80", dv("max_r1"), 14.80),
        ("X7 1 fps share > 1 s 11.1%", round(100 * D["gt1_r1"]["value"], 1), 11.1),
        ("X7 1 fps share > 3 s 3.6%", round(100 * D["gt3_r1"]["value"], 1), 3.6),
        ("X7 2 fps p95 0.48", dv("p95_r2"), 0.48),
        ("X7 2 fps median when lost 1.43", dv("lostmed_r2"), 1.43),
        ("X7 5 fps median when lost 1.30", dv("lostmed_r5"), 1.30),
    ]
    for name, got, want in checks:
        mark(name, got == want, f"got {got}")

    print("\n== A2.4 figure files")
    from PIL import Image
    import pdfplumber
    for n in (1, 2):
        tif = ROOT / "figures" / f"Figure{n}.tif"
        im = Image.open(tif)
        dpi = tuple(round(float(v)) for v in im.info.get("dpi", (0, 0)))
        mark(f"Figure{n}.tif CMYK, 600 dpi, raw", im.mode == "CMYK" and im.info.get("compression") == "raw"
             and dpi == (600, 600),
             f"mode {im.mode}, compression {im.info.get('compression')}, dpi {dpi}, "
             f"size {im.size} = {im.size[0] / 600:.2f} x {im.size[1] / 600:.2f} in")
        with pdfplumber.open(ROOT / "figures" / f"Figure{n}.pdf") as pdf:
            p = pdf.pages[0]
            fonts = Counter((ch["fontname"].split("+")[-1], round(ch["size"], 1)) for ch in p.chars)
            print(f"  Figure{n}.pdf page {p.width / 72:.2f} x {p.height / 72:.2f} in; fonts/sizes: {dict(fonts)}")
            big = [ch for ch in p.chars if round(ch["size"], 1) != 8.0]
            letters = "".join(ch["text"] for ch in big)
            big_ok = all(round(ch["size"], 1) == 10.0 and "Bold" in ch["fontname"] for ch in big) \
                and re.fullmatch(r"[A-Z]+", letters or "X") is not None
            small_fonts = {ch["fontname"].split("+")[-1] for ch in p.chars if round(ch["size"], 1) == 8.0}
            serif = all("Times" in f for f in small_fonts | {ch["fontname"].split("+")[-1] for ch in big})
            mark(f"Figure{n}.pdf one serif font family (Times New Roman, regular and bold)",
                 serif and len(small_fonts) == 1, f"8-pt fonts {small_fonts}")
            print(f"  pdfplumber char sizes (unreliable for rotated text): non-8-pt text '{letters}' "
                  f"-> all 10-pt bold capitals: {big_ok}")
            strokes = []
            for kind in ("lines", "rects", "curves"):
                for o in getattr(p, kind):
                    if o.get("stroke") and o.get("linewidth") is not None:
                        strokes.append((round(float(o["linewidth"]), 3), kind,
                                        tuple(round(v) for v in (o["x0"], o["top"]))))
            thin = sorted(s for s in strokes if s[0] < 1.0 - 1e-6)
            print(f"  stroked objects {len(strokes)}; widths {sorted(Counter(s[0] for s in strokes).items())}")
            fills = [o for o in p.rects if o.get("fill") and not o.get("stroke")]
            print(f"  filled rects without outline (e.g. timeline bars): {len(fills)}")
            print(f"  pdfplumber view: {len(thin)} stroked objects reported below 1 pt "
                  f"(sizes {sorted(Counter((round(t[0], 2)) for t in thin).items())})")
        # pdfplumber reports a per-character size from the glyph box, which is wrong for rotated
        # text, and it does not carry the graphics state (line width) into Form XObjects such as
        # scatter markers. So the decisive check reads the PDF content streams directly.
        txt, widths, thin_stroked = pdf_operators(ROOT / "figures" / f"Figure{n}.pdf")
        sizes = Counter(s for s, _, _ in txt)
        ten = [(f, t) for s, f, t in txt if s == 10.0]
        other = [(s, t) for s, _, t in txt if s not in (8.0, 10.0)]
        mark(f"Figure{n}.pdf text (Tf operators): only 8 pt, plus 10 pt bold single capital letters",
             not other and all("Bold" in f and re.fullmatch(r"[A-Z]", t) for f, t in ten),
             f"Tf sizes {dict(sizes)}; 10-pt runs {[t for _, t in ten]}; other {other[:5]}")
        mark(f"Figure{n}.pdf line widths (w operators): nothing stroked below 1 pt",
             not thin_stroked,
             f"widths set {sorted(widths)}; strokes painted under a width < 1 pt: {thin_stroked[:5]}")
    print("\nOVERALL:", "PASS" if all(OK) else f"FAIL ({OK.count(False)} failed)")
    sys.exit(0 if all(OK) else 1)


if __name__ == "__main__":
    main()
