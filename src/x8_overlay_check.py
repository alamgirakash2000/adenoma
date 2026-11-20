"""X8 check: draw ground-truth and detector boxes on letterboxed frames.

For every planned adenoma: its first annotated frame and its first detected frame
for one checkpoint (default rtdetr_s0, matched threshold). Green = ground truth
mapped into the 640 x 640 letterbox, orange = detector boxes at or above the
threshold. The green box must sit on the polyp. If it is shifted or scaled, the
coordinate mapping is wrong and every X8 number is wrong.

Usage (from src/): python x8_overlay_check.py [--model rtdetr_s0]
Output: results/checks/x8_overlay_<uid>.png
"""
from __future__ import annotations

import argparse
import json

import numpy as np
from PIL import Image, ImageDraw

import config as C
import x8_analysis as A
import x8_config as X


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="rtdetr_s0")
    a = ap.parse_args()
    arch = a.model.split("_s")[0]
    thr = X.MATCHED_THRESHOLD[arch]
    plan, gt, sizes, present = A.load_inputs()
    dets = A.load_dets(a.model, sorted(plan["videos"]))
    if dets is None:
        raise SystemExit(f"No detections for {a.model}")
    scores = A.best_overlap_scores(plan, gt, sizes, present, dets)
    out_dir = C.RESULTS / "checks"
    out_dir.mkdir(parents=True, exist_ok=True)
    notes = {}
    for uid, Lp in plan["lesions"].items():
        if Lp["histology"] != C.PRIMARY_CLASS:
            continue
        v, base = Lp["video"], Lp["index_base"]
        w, best = scores[uid]
        hit = w[np.nan_to_num(best, nan=-1) >= thr]
        picks = [("first annotated frame", int(w[0]))]
        if hit.size:
            picks.append(("first detected frame", int(hit[0])))
        panels = []
        for label, f0 in picks:
            raw = f0 + base
            path = X.FRAMES / v / f"{v}_{raw:06d}.jpg"
            if not path.exists():
                continue
            im = Image.open(path).convert("RGB")
            dr = ImageDraw.Draw(im)
            W, H = sizes[v][str(raw)]
            for b in gt[v]["boxes"][uid].get(str(raw), []):
                dr.rectangle(X.to_letterbox(b, W, H), outline=(0, 200, 0), width=3)
            bx, sc, idx = dets[v]
            sl = idx.get(raw)
            if sl is not None:
                for b, s in zip(bx[sl], sc[sl]):
                    if s >= thr:
                        dr.rectangle(list(map(float, b)), outline=(255, 140, 0), width=2)
                        dr.text((float(b[0]) + 3, float(b[1]) + 3), f"{s:.2f}", fill=(255, 140, 0))
            dr.text((8, 8), f"{uid} {label} (frame {raw}, {(f0 - Lp['first']) / Lp['fps']:.2f} s)",
                    fill=(255, 255, 255))
            panels.append(im)
        if not panels:
            continue
        canvas = Image.new("RGB", (640 * len(panels), 640), (0, 0, 0))
        for i, p in enumerate(panels):
            canvas.paste(p, (640 * i, 0))
        canvas.save(out_dir / f"x8_overlay_{uid}.png")
        notes[uid] = dict(first_detected_s=(float((hit[0] - Lp["first"]) / Lp["fps"]) if hit.size else None))
    (out_dir / "x8_overlay_index.json").write_text(json.dumps(dict(model=a.model, threshold=thr,
                                                                    lesions=notes), indent=1))
    print(f"Wrote {len(notes)} overlay images to {out_dir}")


if __name__ == "__main__":
    main()
