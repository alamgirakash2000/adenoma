"""Synthetic checks for X8 (real-detector experiment). No network, no real data.

Builds a tiny recording with two lesions, streams its frame archive from a local
file:// URL through x8_fetch_frames.py, writes made-up detector output for three
checkpoints and runs x8_analysis.py. Every expected value is worked out by hand.
Run: python -m pytest tests -q
"""
import hashlib
import io
import json
import os
import random
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
ROOT = Path(tempfile.mkdtemp(prefix="x8_test_"))
os.environ["AFV_ROOT"] = str(ROOT)      # before config is imported
sys.path.insert(0, str(SRC))
import core  # noqa: E402
import x8_config as X  # noqa: E402

FPS = 25.0
VIDEO = "001-013"
W, H = 160, 128
BOX_A = [40, 30, 80, 70]
BOX_B = [10, 10, 30, 30]
A_FRAMES = list(range(50, 60)) + list(range(150, 200))
B_FRAMES = list(range(300, 350))


def test_letterbox_geometry():
    nw, nh, sw, sh, pl, pt = X.letterbox_params(1352, 1080)
    assert (nw, nh, pl, pt) == (640, 511, 0, 64)
    from PIL import Image
    im = Image.new("RGB", (W, H), (0, 0, 0))
    im.paste((255, 255, 255), (40, 30, 80, 70))
    lb = np.asarray(X.letterbox(im).convert("L"))
    assert lb.shape == (640, 640)
    x1, y1, x2, y2 = X.to_letterbox(BOX_A, W, H)
    ys, xs = np.where(lb > 200)
    assert abs(xs.min() - x1) <= 2 and abs(xs.max() + 1 - x2) <= 2
    assert abs(ys.min() - y1) <= 2 and abs(ys.max() + 1 - y2) <= 2
    assert lb[2, 320] == 114                      # gray padding on top


def test_overlap_rule():
    gt = np.array([[0, 0, 10, 10]])
    det = np.array([[9, 9, 20, 20], [10, 0, 20, 10], [20, 20, 30, 30], [2, 2, 3, 3]])
    assert X.overlaps(det, gt).tolist() == [True, False, False, True]
    assert X.overlaps(np.zeros((0, 4)), gt).size == 0


def _jpeg(color):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (W, H), color).save(b, "JPEG", quality=90)
    return b.getvalue()


def _add(tar, name, data):
    ti = tarfile.TarInfo(name)
    ti.size = len(data)
    tar.addfile(ti, io.BytesIO(data))


def _xml(i):
    objs = ""
    for uid, frames, box in (("001-013_1", A_FRAMES, BOX_A), ("001-013_2", B_FRAMES, BOX_B)):
        if i in frames:
            objs += (f"<object><name>lesion</name><unique_id>{uid}</unique_id><bndbox>"
                     f"<xmin>{box[0]}</xmin><xmax>{box[2]}</xmax><ymin>{box[1]}</ymin>"
                     f"<ymax>{box[3]}</ymax></bndbox></object>")
    return (f"<annotation><folder>{VIDEO}_frames</folder><filename>{VIDEO}_{i}.jpg</filename>"
            f"<size><width>{W}</width><height>{H}</height><depth>3</depth></size>{objs}"
            "</annotation>").encode()


def build_dataset():
    raw, der = ROOT / "data" / "raw", ROOT / "data" / "derived"
    raw.mkdir(parents=True, exist_ok=True)
    der.mkdir(parents=True, exist_ok=True)
    lesions = [
        dict(uid="001-013_1", video=VIDEO, cohort="001", fps=FPS, histology="AD", size_mm=4,
             site="sigmoid", region="distal", index_base=0, runs=core.to_runs(A_FRAMES).tolist()),
        dict(uid="001-013_2", video=VIDEO, cohort="001", fps=FPS, histology="HP", size_mm=3,
             site="rectum", region="distal", index_base=0, runs=core.to_runs(B_FRAMES).tolist()),
        dict(uid="001-002_1", video="001-002", cohort="001", fps=FPS, histology="AD", size_mm=4,
             site="rectum", region="distal", index_base=0, runs=[[10, 20]]),
    ]
    (der / "lesions.json").write_text(json.dumps(lesions))
    order = list(range(400))
    random.Random(1).shuffle(order)               # archives are not in frame order
    with tarfile.open(raw / f"{VIDEO}_annotations.tar.gz", "w:gz") as t:
        for i in order:
            _add(t, f"{VIDEO}_annotations/{VIDEO}_{i}.xml", _xml(i))
    fr = ROOT / "remote" / f"{VIDEO}_frames.tar.gz"
    fr.parent.mkdir(exist_ok=True)
    with tarfile.open(fr, "w:gz") as t:
        t.addfile(tarfile.TarInfo(f"{VIDEO}_frames"))
        for i in order:
            _add(t, f"{VIDEO}_frames/{VIDEO}_{i}.jpg", _jpeg((i % 255, 80, 80)))
    md5 = hashlib.md5(fr.read_bytes()).hexdigest()
    art = {"files": [{"name": f"{VIDEO}_frames.tar.gz", "download_url": f"file://{fr}",
                      "size": fr.stat().st_size, "computed_md5": md5}]}
    (raw / "figshare_article_22202866.json").write_text(json.dumps(art))


def run(script, *args):
    env = dict(os.environ, AFV_ROOT=str(ROOT), PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, script, *args], cwd=SRC, env=env,
                       capture_output=True, text=True)
    assert p.returncode == 0, p.stdout[-3000:] + p.stderr[-3000:]
    return p.stdout


def fake_dets(name, frames_scores):
    """frames_scores: list of (frame, box_native, score)."""
    out = ROOT / "data" / "derived" / "x8" / "detections" / name
    out.mkdir(parents=True, exist_ok=True)
    fr = np.array([f for f, _, _ in frames_scores], dtype=np.int64)
    bx = np.array([X.to_letterbox(b, W, H) for _, b, _ in frames_scores], dtype=np.float32)
    sc = np.array([s for _, _, s in frames_scores], dtype=np.float32)
    np.savez_compressed(out / f"{VIDEO}.npz", frame=fr, box=bx.reshape(-1, 4), score=sc,
                        n_frames=110)


@pytest.fixture(scope="module")
def results():
    build_dataset()
    run("x8_fetch_frames.py", "--jobs", "1")
    # yolov8_s0: perfect detector
    fake_dets("yolov8_s0", [(f, BOX_A, 0.9) for f in A_FRAMES] + [(f, BOX_B, 0.9) for f in B_FRAMES])
    # yolov8_s42: lesion A only from frame 160, a confident false box at frame 50, B never
    fake_dets("yolov8_s42", [(f, BOX_A, 0.5) for f in A_FRAMES if f >= 160]
              + [(50, [120, 100, 150, 120], 0.99)])
    # yolov11_s0: A below every threshold, B between the matched (0.05) and fixed (0.20) ones
    fake_dets("yolov11_s0", [(f, BOX_A, 0.04) for f in A_FRAMES] + [(f, BOX_B, 0.055) for f in B_FRAMES])
    out = run("x8_analysis.py", "--synthetic")
    lev = pd.read_csv(ROOT / "results" / "x8_lesion_level.csv")
    return dict(out=out, lev=lev, res=json.loads((ROOT / "results" / "x8_results.json").read_text()))


def row(lev, model, uid, mode="matched"):
    q = lev[(lev.model == model) & (lev.uid == uid) & (lev["mode"] == mode)]
    assert len(q) == 1
    return q.iloc[0]


def test_fetch(results):
    plan = json.loads((ROOT / "data" / "derived" / "x8" / "plan.json").read_text())
    assert sorted(plan["lesions"]) == ["001-013_1", "001-013_2"]       # training video left out
    assert plan["lesions"]["001-013_1"]["first_view_runs"] == [[50, 59]]
    mark = json.loads((ROOT / "data" / "derived" / "x8" / "done" / f"frames_{VIDEO}.json").read_text())
    assert mark["md5_ok"] is True and mark["n_found"] == 110 and mark["n_missing"] == 0
    from PIL import Image
    files = sorted((ROOT / "data" / "derived" / "x8" / "frames" / VIDEO).glob("*.jpg"))
    assert len(files) == 110
    with Image.open(files[0]) as im:
        assert im.size == (640, 640)


def test_annotation_reference(results):
    lev = results["lev"]
    a = row(lev, "annotation", "001-013_1")
    assert a.native_within1 == 1 and a.native_fv_detected == 1 and a.n_unusable == 0
    assert abs(a.r1_fv_detected - 10 / 25) < 1e-9            # 10 frames at 25 fps, 1 fps
    assert abs(a.r1_fv_detected - core.retain_prob(range(50, 60), FPS, 1)) < 1e-12
    # at 1 fps: 40% of phases keep the first view (delay < 0.4 s); the rest wait for frame 150
    assert abs(a.r1_within1 - 0.4) < 2e-3
    assert abs(a.r1_never) < 1e-12


def test_perfect_detector_equals_annotation(results):
    lev = results["lev"]
    cols = [c for c in lev.columns if c.startswith(("native_", "r1_", "r2_", "r5_", "r10_"))]
    for uid in ["001-013_1", "001-013_2"]:
        p, a = row(lev, "yolov8_s0", uid), row(lev, "annotation", uid)
        for c in cols:
            assert (pd.isna(p[c]) and pd.isna(a[c])) or abs(p[c] - a[c]) < 1e-12, c


def test_late_detector(results):
    lev = results["lev"]
    s = row(lev, "yolov8_s42", "001-013_1")
    assert abs(s.native_latency_s - (160 - 50) / FPS) < 1e-9
    assert s.native_fv_detected == 0 and s.native_within3 == 0 and s.native_within5 == 1
    assert s.r1_fv_detected == 0                              # false box at frame 50 not counted
    assert s.r1_within1 == 0 and s.r1_added_delay_s >= 0
    assert row(lev, "yolov8_s42", "001-013_2").native_never == 1


def test_thresholds(results):
    lev = results["lev"]
    assert row(lev, "yolov11_s0", "001-013_1").native_never == 1
    assert row(lev, "yolov11_s0", "001-013_2", "matched").native_within1 == 1
    assert row(lev, "yolov11_s0", "001-013_2", "fixed").native_never == 1


def test_outputs(results):
    res = results["res"]
    assert sorted(res["checkpoints_used"]) == ["yolov11_s0", "yolov8_s0", "yolov8_s42"]
    assert len(res["checkpoints_missing"]) == 6
    assert res["n_adenomas"] == 1 and res["n_lesions"] == 2
    assert (ROOT / "figures" / "Figure3.png").exists()
    assert (ROOT / "results" / "x8_summary.md").exists()
    run("x8_overlay_check.py", "--model", "yolov8_s0")
    assert (ROOT / "results" / "checks" / "x8_overlay_001-013_1.png").exists()
