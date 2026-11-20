"""Extract compact per-lesion frame lists from the annotation archives.

Each archive holds one Pascal VOC style XML file per annotated frame. For
every recording we keep:
- the frame indices that have an XML file (stored as runs), and
- for every lesion unique_id, the frame indices with a box (stored as runs).

Output: data/derived/annotations/<video>.json and
        data/derived/extraction_summary.csv
        data/derived/boxes/<video>.json (added 16 Nov 2026 for the exploratory
        analyses: per lesion and frame, box area as a share of the image and the
        distance of the box centre from the image centre)
Re-running skips archives whose outputs are newer, unless --force is given.
The frame lists in annotations/<video>.json do not change when boxes are added.
"""
from __future__ import annotations

import json
import re
import sys
import tarfile
import xml.etree.ElementTree as ET
from collections import defaultdict

import numpy as np
import pandas as pd

import config as C
from core import to_runs

OUT = C.DERIVED / "annotations"
OUT.mkdir(parents=True, exist_ok=True)
BOX_OUT = C.DERIVED / "boxes"
BOX_OUT.mkdir(parents=True, exist_ok=True)
# Recording 001-012 writes frame numbers as floats ("001-012_40104.0.xml",
# "001-012_40104.0.jpg"); the optional "(?:\.0+)?" keeps the integer part.
NUM_RE = re.compile(r"(\d+)(?:\.0+)?\.xml$", re.I)
UID_RE = re.compile(rb"<unique_id>\s*([^<]+?)\s*</unique_id>")
NAME_RE = re.compile(rb"<name>\s*([^<]+?)\s*</name>")
FILE_RE = re.compile(rb"<filename>\s*([^<]+?)\s*</filename>")
FILE_NUM_RE = re.compile(r"(\d+)(?:\.0+)?\.(jpg|jpeg|png)$", re.I)
OBJ_RE = re.compile(rb"<object>(.*?)</object>", re.S)
W_RE = re.compile(rb"<width>\s*([\d.]+)\s*</width>")
H_RE = re.compile(rb"<height>\s*([\d.]+)\s*</height>")
COORD_RE = {k: re.compile(rb"<" + k + rb">\s*(-?[\d.]+)\s*</" + k + rb">")
            for k in (b"xmin", b"xmax", b"ymin", b"ymax")}


def box_geometry(obj: bytes, W: float, H: float):
    """Box area as a share of the image and centre distance from the image
    centre (0 = centre, 1 = corner). None if a coordinate is missing."""
    try:
        v = {k: float(rx.search(obj).group(1)) for k, rx in COORD_RE.items()}
    except AttributeError:
        return None
    w = max(0.0, v[b"xmax"] - v[b"xmin"])
    h = max(0.0, v[b"ymax"] - v[b"ymin"])
    cx = (v[b"xmax"] + v[b"xmin"]) / 2 - W / 2
    cy = (v[b"ymax"] + v[b"ymin"]) / 2 - H / 2
    return w * h / (W * H), float(np.hypot(cx, cy) / np.hypot(W / 2, H / 2))


def extract_one(archive, force=False):
    video = archive.name.split("_annotations")[0]
    out = OUT / f"{video}.json"
    box_out = BOX_OUT / f"{video}.json"
    fresh = all(p.exists() and p.stat().st_mtime > archive.stat().st_mtime for p in (out, box_out))
    if fresh and not force:
        return json.loads(out.read_text())
    boxes = defaultdict(dict)   # uid -> frame -> (area share, centre distance)
    xml_frames = []
    pos = defaultdict(list)
    issues = defaultdict(int)
    checked_names = 0
    names_seen = defaultdict(int)
    with tarfile.open(archive, "r|gz") as tar:
        for m in tar:
            if not m.isfile() or not m.name.lower().endswith(".xml"):
                if m.isfile():
                    issues["non_xml_member"] += 1
                continue
            base = m.name.rsplit("/", 1)[-1]
            mnum = NUM_RE.search(base)
            data = tar.extractfile(m).read()
            fnum = None
            fm = FILE_RE.search(data)
            if fm:
                fmm = FILE_NUM_RE.search(fm.group(1).decode(errors="replace"))
                fnum = int(fmm.group(1)) if fmm else None
            if mnum is None and fnum is None:
                issues["unparsable_frame_index"] += 1
                continue
            idx = fnum if fnum is not None else int(mnum.group(1))
            if mnum is not None and fnum is not None and int(mnum.group(1)) != fnum:
                issues["member_vs_filename_index_mismatch"] += 1
            if checked_names < 200:  # full XML parse on a sample
                try:
                    ET.fromstring(data)
                except ET.ParseError:
                    issues["xml_parse_error_in_sample"] += 1
                checked_names += 1
            xml_frames.append(idx)
            for nm in NAME_RE.findall(data):
                names_seen[nm.decode(errors="replace")] += 1
            uids = [u.decode(errors="replace") for u in UID_RE.findall(data)]
            n_obj = data.count(b"<object>")
            if n_obj > len(uids):
                issues["object_without_unique_id"] += n_obj - len(uids)
            for u in uids:
                pos[u].append(idx)
            if uids:
                wm, hm = W_RE.search(data), H_RE.search(data)
                if wm and hm and float(wm.group(1)) > 0 and float(hm.group(1)) > 0:
                    W, H = float(wm.group(1)), float(hm.group(1))
                    for ob in OBJ_RE.findall(data):
                        um = UID_RE.search(ob)
                        g = box_geometry(ob, W, H) if um else None
                        if g is None:
                            issues["box_without_coordinates"] += 1
                            continue
                        u = um.group(1).decode(errors="replace")
                        old = boxes[u].get(idx)
                        if old is None or g[0] > old[0]:   # duplicate box: keep the larger
                            boxes[u][idx] = g
                else:
                    issues["frame_without_image_size"] += 1
    xml_frames = np.asarray(xml_frames, dtype=np.int64)
    n_dup_xml = int(xml_frames.size - np.unique(xml_frames).size)
    rec = dict(
        video=video,
        n_xml=int(np.unique(xml_frames).size),
        n_dup_xml=n_dup_xml,
        xml_min=int(xml_frames.min()) if xml_frames.size else None,
        xml_max=int(xml_frames.max()) if xml_frames.size else None,
        xml_runs=to_runs(xml_frames).tolist(),
        object_names=dict(names_seen),
        issues=dict(issues),
        lesions={},
    )
    for u, fr in pos.items():
        fr = np.asarray(fr, dtype=np.int64)
        rec["lesions"][u] = dict(n_box=int(fr.size),
                                 n_dup_lesion_frame=int(fr.size - np.unique(fr).size),
                                 runs=to_runs(fr).tolist())
    out.write_text(json.dumps(rec))
    box_rec = {}
    for u, d in boxes.items():
        fr = sorted(d)
        box_rec[u] = dict(frames=fr, area=[round(d[f][0], 6) for f in fr],
                          cdist=[round(d[f][1], 4) for f in fr])
    box_out.write_text(json.dumps(box_rec))
    return rec


def main():
    force = "--force" in sys.argv
    archives = sorted(C.RAW.glob("*_annotations.tar.gz"))
    if not archives:
        sys.exit("No annotation archives in data/raw. Run download_data.py first.")
    rows = []
    for i, a in enumerate(archives, 1):
        rec = extract_one(a, force=force)
        rows.append(dict(video=rec["video"], n_xml=rec["n_xml"], n_dup_xml=rec["n_dup_xml"],
                         xml_min=rec["xml_min"], xml_max=rec["xml_max"],
                         n_xml_runs=len(rec["xml_runs"]), n_lesion_ids=len(rec["lesions"]),
                         n_boxes=sum(v["n_box"] for v in rec["lesions"].values()),
                         issues=json.dumps(rec["issues"]),
                         object_names=json.dumps(rec["object_names"])))
        print(f"[{i}/{len(archives)}] {rec['video']}: {rec['n_xml']} XML, "
              f"{len(rec['lesions'])} lesion ids, issues={rec['issues']}")
    pd.DataFrame(rows).to_csv(C.DERIVED / "extraction_summary.csv", index=False)


if __name__ == "__main__":
    main()
