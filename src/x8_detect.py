"""X8 step 2: run the nine released REAL-Colon detectors on the fetched frames.

Runs in its own conda environment (environment_x8.yml: Ultralytics 8.3.232, the
version behind the published runs, plus PyTorch). The checkpoints come from the
TRUE-Colon HuggingFace collection (owner sdoerrich97). They are AGPL-3.0 because
they were trained with Ultralytics. We only run them, we do not redistribute them.

Settings follow the published evaluation: input 640 x 640 (frames are already
letterboxed the same way as the training frames), NMS IoU 0.5, at most 100 boxes,
full precision. Boxes are stored from score 0.01 (see x8_config.py).

Usage (from src/):  python x8_detect.py [--batch 16] [--device 0|cpu] [--only yolov8_s0 ...]
Outputs: data/derived/x8/detections/<arch>_s<seed>/<video>.npz with arrays
         frame (raw frame number), box (x1, y1, x2, y2 in the 640 letterbox), score;
         data/derived/x8/done/det_<arch>_s<seed>_<video>.json; results/x8_detect_report.md
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import time

import numpy as np

import config as C
import x8_config as X


def frames_of(video: str):
    return sorted((X.FRAMES / video).glob("*.jpg"))


def raw_index(path) -> int:
    return int(path.stem.rsplit("_", 1)[1])


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_model(arch: str, seed: int):
    from huggingface_hub import hf_hub_download
    from ultralytics import RTDETR, YOLO
    repo = f"{X.HF_OWNER}/{X.CHECKPOINTS[(arch, seed)]}"
    path = hf_hub_download(repo_id=repo, filename="model.pt", cache_dir=str(X.WEIGHTS))
    model = RTDETR(path) if arch == "rtdetr" else YOLO(path)
    return model, path, repo


def run_checkpoint(arch: str, seed: int, videos: list, device: str, batch: int) -> list:
    import torch
    import ultralytics
    name = X.ckpt_name(arch, seed)
    out_dir = X.DETS / name
    out_dir.mkdir(parents=True, exist_ok=True)
    model, wpath, repo = load_model(arch, seed)
    wsha = sha256(wpath)
    recs = []
    for video in videos:
        frames = frames_of(video)
        out = out_dir / f"{video}.npz"
        mark = X.MARKS / f"det_{name}_{video}.json"
        if out.exists() and mark.exists():
            old = json.loads(mark.read_text())
            if old.get("n_frames") == len(frames) and old.get("weights_sha256") == wsha:
                recs.append(dict(old, skipped=True))
                continue
        t0 = time.time()
        fr, bx, sc = [], [], []
        for i in range(0, len(frames), batch):
            chunk = frames[i:i + batch]
            res = model.predict(source=[str(p) for p in chunk], imgsz=X.IMGSZ, conf=X.SCORE_FLOOR,
                                iou=X.NMS_IOU, max_det=X.MAX_DET, half=False, device=device,
                                batch=len(chunk), verbose=False)
            for p, r in zip(chunk, res):
                if tuple(r.orig_shape) != (X.IMGSZ, X.IMGSZ):
                    raise RuntimeError(f"{p.name}: frame is {r.orig_shape}, expected 640 x 640")
                if r.boxes is None or len(r.boxes) == 0:
                    continue
                b = r.boxes.xyxy.cpu().numpy().astype(np.float32)
                s = r.boxes.conf.cpu().numpy().astype(np.float32)
                fr.append(np.full(len(s), raw_index(p), dtype=np.int64))
                bx.append(b)
                sc.append(s)
        frame = np.concatenate(fr) if fr else np.zeros(0, np.int64)
        box = np.concatenate(bx) if bx else np.zeros((0, 4), np.float32)
        score = np.concatenate(sc) if sc else np.zeros(0, np.float32)
        np.savez_compressed(out, frame=frame, box=box, score=score,
                            n_frames=len(frames))
        rec = dict(checkpoint=name, video=video, repo=repo, weights_sha256=wsha,
                   n_frames=len(frames), n_boxes=int(score.size),
                   frames_with_box=int(np.unique(frame).size), seconds=round(time.time() - t0, 1),
                   device=device, gpu=(torch.cuda.get_device_name(0) if device != "cpu" else "cpu"),
                   ultralytics=ultralytics.__version__, torch=torch.__version__,
                   python=platform.python_version())
        mark.write_text(json.dumps(rec))
        print(f"{name} {video}: {len(frames)} frames, {score.size} boxes, "
              f"{rec['seconds']:.0f} s", flush=True)
        recs.append(rec)
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default=None, help="0 for the first GPU, or cpu")
    ap.add_argument("--only", nargs="*", default=None, help="checkpoint names, e.g. rtdetr_s0")
    a = ap.parse_args()

    import torch
    import ultralytics
    device = a.device or ("0" if torch.cuda.is_available() else "cpu")
    if ultralytics.__version__ != X.ULTRALYTICS_VERSION:
        print(f"Note: Ultralytics {ultralytics.__version__}, published runs used "
              f"{X.ULTRALYTICS_VERSION}")
    plan = X.load_plan()
    videos = sorted(plan["videos"])
    missing = [v for v in videos if not json.loads(
        (X.MARKS / f"frames_{v}.json").read_text() if (X.MARKS / f"frames_{v}.json").exists()
        else "{}").get("complete")]
    if missing:
        raise SystemExit(f"Frames not fetched for {missing}. Run x8_fetch_frames.py first.")

    recs = []
    for (arch, seed) in X.CHECKPOINTS:
        name = X.ckpt_name(arch, seed)
        if a.only and name not in a.only:
            continue
        print(f"== {name} on {device}", flush=True)
        recs += run_checkpoint(arch, seed, videos, device, a.batch)

    lines = ["# X8 detector run", "",
             f"- Device: {device}, Ultralytics {ultralytics.__version__}, torch {torch.__version__}",
             "", "| Checkpoint | Video | Frames | Boxes (score >= 0.01) | Seconds |",
             "|---|---|---|---|---|"]
    for r in recs:
        lines.append(f"| {r['checkpoint']} | {r['video']} | {r['n_frames']} | {r['n_boxes']} | "
                     f"{r['seconds']:.0f}{' (earlier run)' if r.get('skipped') else ''} |")
    (C.RESULTS / "x8_detect_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
