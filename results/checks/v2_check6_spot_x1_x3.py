"""Version 2, Step 3.6: independent spot check of X1 to X3.

For the three adenomas with the shortest first views (0.2 s gap rule; ties
broken by uid), recompute without importing any project module:
- X1 phase at the first view: label of its first frame in data/raw/phase/<video>.csv
  (phase CSV frame k = 0-based frame k - 1, see docs/protocol_changes.md), else the
  most common known label among the view's frames; mapped to insertion / withdrawal / outside
- X2 time until seen again: unannotated time between the end of the first view and
  the start of the second view
- X3 box area at the first frame (% of image) and centre distance, parsed with
  ElementTree from the raw XML file of that frame inside the annotation archive
and compare with results/extra_lesion_level.csv.

Run from the project root:  python results/checks/v2_check6_spot_x1_x3.py
"""
import csv
import json
import math
import re
import sys
import tarfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GAP = 0.2
WD = {"ceacum", "cecum", "caecum", "ileum", "ascending", "transverse", "descending", "sigmoid", "rectum"}
NUM = re.compile(r"_(\d+)(?:\.0+)?\.(?:jpg|jpeg|png)$", re.I)


def views(frames, fps):
    out, cur = [], [frames[0]]
    for p, c in zip(frames, frames[1:]):
        if (c - p - 1) / fps > GAP + 1e-9:
            out.append(cur)
            cur = []
        cur.append(c)
    out.append(cur)
    return out


def phase_name(label):
    if label == "insertion":
        return "insertion"
    if label == "outside":
        return "outside"
    if label in WD:
        return "withdrawal"
    return None


def main():
    lesions = json.loads((ROOT / "data" / "derived" / "lesions.json").read_text())
    ads = []
    for L in lesions:
        if L["histology"] != "AD":
            continue
        f = sorted({i for a, b in L["runs"] for i in range(a, b + 1)})
        V = views(f, L["fps"])
        span = (V[0][-1] - V[0][0] + 1) / L["fps"]
        ads.append((span, L["uid"], L, V))
    ads.sort(key=lambda t: (t[0], t[1]))
    ex = {r["uid"]: r for r in csv.DictReader(open(ROOT / "results" / "extra_lesion_level.csv", newline=""))}
    all_ok = True
    for span, uid, L, V in ads[:3]:
        v, fps = L["video"], L["fps"]
        first = V[0][0]
        # X1
        lab = {}
        with open(ROOT / "data" / "raw" / "phase" / f"{v}.csv", newline="") as fh:
            for row in csv.DictReader(fh):
                m = NUM.search(row["frame_filename"])
                if m:
                    lab[int(m.group(1)) - 1] = row["GT"].strip().lower()
        ph = phase_name(lab.get(first, ""))
        if ph is None:
            known = [phase_name(lab.get(i, "")) for i in V[0]]
            known = [k for k in known if k]
            ph = Counter(known).most_common(1)[0][0] if known else "unknown"
        label_1based = lab.get(first, "")
        label_if_0based = lab.get(first - 1, "")   # what a 0-based reading of the CSV would give
        # X2
        ret = (V[1][0] - V[0][-1] - 1) / fps if len(V) > 1 else float("nan")
        # X3 from the raw XML
        area = cdist = None
        target = f"{v}_{first}"
        with tarfile.open(ROOT / "data" / "raw" / f"{v}_annotations.tar.gz", "r|gz") as tar:
            for m in tar:
                base = m.name.rsplit("/", 1)[-1]
                if re.fullmatch(re.escape(target) + r"(?:\.0+)?\.xml", base):
                    root = ET.fromstring(tar.extractfile(m).read())
                    W = float(root.find("size/width").text)
                    H = float(root.find("size/height").text)
                    for ob in root.findall("object"):
                        if ob.findtext("unique_id").strip() != uid:
                            continue
                        bb = ob.find("bndbox")
                        x0, x1 = float(bb.findtext("xmin")), float(bb.findtext("xmax"))
                        y0, y1 = float(bb.findtext("ymin")), float(bb.findtext("ymax"))
                        a = (x1 - x0) * (y1 - y0) / (W * H)
                        c = math.hypot((x0 + x1) / 2 - W / 2, (y0 + y1) / 2 - H / 2) / math.hypot(W / 2, H / 2)
                        if area is None or a > area:
                            area, cdist = a, c
                    break
        P = ex[uid]
        p_area = float(P["box_area_first_frame_pct"])
        p_ret = float(P["return_gap_s"]) if P["return_gap_s"] else float("nan")
        p_cd = float(P["box_cdist_first_frame"])
        ok = (ph == P["phase_first_view"] and abs(ret - p_ret) < 1e-9
              and abs(100 * area - p_area) < 1e-3 and abs(cdist - p_cd) < 1e-3)
        all_ok &= ok
        print(f"\n{uid} ({v}, fps {fps}): first view {span:.3f} s, frames {V[0][0]}..{V[0][-1]}, views {len(V)}")
        print(f"  X1 phase      independent={ph:<10} pipeline={P['phase_first_view']:<10} "
              f"(label at first frame: '{label_1based}'; one frame earlier: '{label_if_0based}')")
        print(f"  X2 return s   independent={ret:.4f}    pipeline={p_ret:.4f}")
        print(f"  X3 box area % independent={100 * area:.4f}    pipeline={p_area:.4f}; "
              f"centre distance independent={cdist:.4f} pipeline={p_cd:.4f}")
        print(f"  -> {'MATCH' if ok else 'MISMATCH'}")
    print("\nOVERALL:", "PASS" if all_ok else "FAIL")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
