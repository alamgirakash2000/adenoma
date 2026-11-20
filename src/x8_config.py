"""Settings and shared helpers for X8, the real-detector experiment.

X8 asks whether periodic frame sampling also delays the first detection made by a
trained polyp detector, not only the first annotated frame. It uses the nine
REAL-Colon detectors released with TRUE-Colon (YOLOv8-M, YOLOv11-M and RT-DETR,
three training seeds each). They were trained on videos 1 to 10 of each study and
tuned on videos 11 and 12, so videos 13 to 15 are held out and X8 uses only those.

Kept apart from config.py, which stays frozen. Protocol: docs/protocol_extra.md, X8.
"""
from __future__ import annotations

import json
import re

import numpy as np

import config as C
import core

# ------------------------------------------------------------------ paths ---
X8 = C.DERIVED / "x8"
FRAMES = X8 / "frames"          # letterboxed 640 x 640 JPEG frames, one folder per video
GT = X8 / "gt"                  # ground-truth boxes of the planned lesions
DETS = X8 / "detections"        # detector output, one folder per checkpoint
MARKS = X8 / "done"             # per-video and per-checkpoint completion records
WEIGHTS = C.ROOT / "data" / "x8_weights"   # HuggingFace download cache
PLAN = X8 / "plan.json"

# ------------------------------------------------------------------ split ---
FIRST_TEST_VIDEO = 13           # TRUE-Colon: videos 13-15 of each study are the test split
WINDOW_S = 60.0                 # frames used per lesion: annotated frames up to 60 s after onset

# ---------------------------------------------------------- preprocessing ---
# Same as the TRUE-Colon "letterbox" route that produced the released models:
# aspect-preserving bilinear resize to 640, gray (114) padding centred, JPEG
# quality 100 without chroma subsampling.
IMGSZ = 640
PAD_COLOR = (114, 114, 114)
JPEG_QUALITY = 100

# -------------------------------------------------------------- detectors ---
HF_OWNER = "sdoerrich97"
CHECKPOINTS = {
    ("yolov8", 0): "true_colon_yolov8m_realcolon_s0",
    ("yolov8", 42): "true_colon_yolov8m_realcolon_s42",
    ("yolov8", 123): "true_colon_yolov8m_realcolon_s123",
    ("yolov11", 0): "true_colon_yolov11m_realcolon_s0",
    ("yolov11", 42): "true_colon_yolov11m_realcolon_s42",
    ("yolov11", 123): "true_colon_yolov11m_realcolon_s123",
    ("rtdetr", 0): "true_colon_rtdetr_realcolon_s0",
    ("rtdetr", 42): "true_colon_rtdetr_realcolon_s42",
    ("rtdetr", 123): "true_colon_rtdetr_realcolon_s123",
}
ARCH_LABEL = {"yolov8": "YOLOv8-M", "yolov11": "YOLOv11-M", "rtdetr": "RT-DETR"}
# Operating points published with the models: thresholds matched to one false
# alert burden, and one fixed threshold for all detectors.
MATCHED_THRESHOLD = {"yolov8": 0.06, "yolov11": 0.05, "rtdetr": 0.30}
FIXED_THRESHOLD = 0.20
# Inference settings of the published evaluation (Ultralytics val): NMS IoU 0.5,
# at most 100 boxes. Boxes are stored from score 0.01. For every threshold of
# 0.01 or more this gives the same boxes as the published 0.001 pre-filter.
SCORE_FLOOR = 0.01
NMS_IOU = 0.5
MAX_DET = 100
ULTRALYTICS_VERSION = "8.3.232"
# Lesions TRUE-Colon leaves out of its mean latency. Reported, not excluded here.
TRUE_COLON_LATENCY_EXCLUSIONS = {"003-014_1", "004-014_1"}

# --------------------------------------------------------------- analysis ---
RATES = [1, 2, 5, 10]
DETECT_WINDOWS_S = [1.0, 3.0, 5.0]
MIN_FREE_GB = 20

FILE_NUM_RE = re.compile(r"(\d+)(?:\.0+)?\.(jpg|jpeg|png)$", re.I)


def ckpt_name(arch: str, seed: int) -> str:
    return f"{arch}_s{seed}"


def video_number(video: str) -> int:
    return int(video.split("-")[1])


def test_lesions(lesions: list[dict]) -> list[dict]:
    return [L for L in lesions if video_number(L["video"]) >= FIRST_TEST_VIDEO]


def lesion_window(L: dict) -> np.ndarray:
    """0-based annotated frames of a lesion up to WINDOW_S after its first frame."""
    f = core.from_runs(L["runs"])
    return f[(f - f[0]) / L["fps"] <= WINDOW_S + 1e-9]


def letterbox_params(width: int, height: int, size: int = IMGSZ):
    """Scale and padding of the TRUE-Colon letterbox for one frame size."""
    ratio = min(size / width, size / height)
    new_w = max(int(round(width * ratio)), 1)
    new_h = max(int(round(height * ratio)), 1)
    pad_left = (size - new_w) // 2
    pad_top = (size - new_h) // 2
    return new_w, new_h, new_w / width, new_h / height, pad_left, pad_top


def letterbox(image, size: int = IMGSZ):
    """PIL image -> letterboxed PIL image (TRUE-Colon preprocessing)."""
    from PIL import Image, ImageOps
    new_w, new_h, _, _, pad_left, pad_top = letterbox_params(*image.size, size)
    image = image.resize((new_w, new_h), Image.Resampling.BILINEAR)
    return ImageOps.expand(image, border=(pad_left, pad_top, size - new_w - pad_left,
                                          size - new_h - pad_top), fill=PAD_COLOR)


def to_letterbox(box, width: int, height: int):
    """Native-pixel box [x1, y1, x2, y2] -> letterbox coordinates."""
    _, _, sw, sh, pl, pt = letterbox_params(width, height)
    x1, y1, x2, y2 = box
    return [x1 * sw + pl, y1 * sh + pt, x2 * sw + pl, y2 * sh + pt]


def overlaps(det: np.ndarray, gt: np.ndarray) -> np.ndarray:
    """IoU > 0 test: True for each detection box overlapping any ground-truth box.

    det: (n, 4) and gt: (m, 4) arrays of [x1, y1, x2, y2] in the same coordinates.
    IoU > 0 holds exactly when the intersection has positive width and height.
    """
    det = np.asarray(det, dtype=float).reshape(-1, 4)
    gt = np.asarray(gt, dtype=float).reshape(-1, 4)
    if det.size == 0 or gt.size == 0:
        return np.zeros(len(det), dtype=bool)
    iw = np.minimum(det[:, None, 2], gt[None, :, 2]) - np.maximum(det[:, None, 0], gt[None, :, 0])
    ih = np.minimum(det[:, None, 3], gt[None, :, 3]) - np.maximum(det[:, None, 1], gt[None, :, 1])
    return ((iw > 0) & (ih > 0)).any(axis=1)


def load_plan() -> dict:
    if not PLAN.exists():
        raise SystemExit("No X8 plan. Run x8_fetch_frames.py first.")
    return json.loads(PLAN.read_text())


for _d in (X8, FRAMES, GT, DETS, MARKS):
    _d.mkdir(parents=True, exist_ok=True)
