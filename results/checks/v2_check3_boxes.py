"""Version 2, Step 3.3: boxes.

- each lesion's number of box frames (data/derived/boxes/<video>.json) equals its
  number of unique annotated frames in data/derived/lesions.json (duplicates removed)
- every box area share lies in (0, 1]; centre distance in [0, 1]
- image sizes found: every XML file in every archive is read (header only, by
  regular expression; independent of extract_annotations.py) and (width, height)
  pairs are counted per recording

Run from the project root:  python results/checks/v2_check3_boxes.py
"""
import json
import re
import sys
import tarfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W_RE = re.compile(rb"<width>\s*([\d.]+)\s*</width>")
H_RE = re.compile(rb"<height>\s*([\d.]+)\s*</height>")


def main():
    ok = True
    lesions = json.loads((ROOT / "data" / "derived" / "lesions.json").read_text())
    box_cache = {}
    n_ok, bad, areas, cds = 0, [], [], []
    for L in lesions:
        v = L["video"]
        if v not in box_cache:
            box_cache[v] = json.loads((ROOT / "data" / "derived" / "boxes" / f"{v}.json").read_text())
        b = box_cache[v].get(L["uid"])
        n_ann = sum(e - s + 1 for s, e in L["runs"])
        n_box = len(b["frames"]) if b else 0
        frames_ann = {i for s, e in L["runs"] for i in range(s, e + 1)}
        same_frames = b is not None and set(f - L.get("index_base", 0) for f in b["frames"]) == frames_ann
        if n_box == n_ann and same_frames:
            n_ok += 1
        else:
            bad.append((L["uid"], n_ann, n_box, same_frames))
        if b:
            areas += b["area"]
            cds += b["cdist"]
    r = not bad
    ok &= r
    print(f"Lesions whose box frames equal their annotated frames (same count and same set): "
          f"{n_ok} of {len(lesions)} {bad[:5]} -> {'PASS' if r else 'FAIL'}")
    dup = [(L["uid"], L["n_dup_lesion_frame"], L["n_box"], sum(e - s + 1 for s, e in L["runs"]))
           for L in lesions if L["n_dup_lesion_frame"]]
    print(f"Lesions with duplicate boxes (uid, duplicates, raw boxes, unique frames): {dup}")
    amin, amax = min(areas), max(areas)
    r = 0 < amin and amax <= 1
    ok &= r
    print(f"Box area share over {len(areas)} lesion-frames: min {amin:.6f}, max {amax:.4f}, "
          f"zero-area boxes {sum(a == 0 for a in areas)} -> {'PASS' if r else 'FAIL'}")
    r = 0 <= min(cds) and max(cds) <= 1
    ok &= r
    print(f"Centre distance: min {min(cds):.4f}, max {max(cds):.4f} -> {'PASS' if r else 'FAIL'}")

    print("\nImage sizes (width x height) per recording, from every XML file:")
    total = Counter()
    for a in sorted((ROOT / "data" / "raw").glob("*_annotations.tar.gz")):
        c = Counter()
        with tarfile.open(a, "r|gz") as tar:
            for m in tar:
                if m.isfile() and m.name.lower().endswith(".xml"):
                    d = tar.extractfile(m).read(600)
                    w, h = W_RE.search(d), H_RE.search(d)
                    c[(w.group(1).decode() if w else "?", h.group(1).decode() if h else "?")] += 1
        total.update(c)
        print(f"  {a.name.split('_')[0]}: {dict(c)}")
    print("All recordings:", dict(total))
    print("Recordings with more than one image size:",
          "see lines above with more than one entry")
    print("OVERALL:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
