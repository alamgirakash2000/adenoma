"""Build a small SYNTHETIC dataset with the REAL-Colon file layout.

Used only to dry-run the pipeline end to end. Nothing produced from these
files is a finding. Usage: python tests/make_synthetic_dataset.py <root>
"""
import io
import sys
import tarfile
from pathlib import Path

import numpy as np
import pandas as pd

XML = """<annotation>
    <version_fmt>1.0</version_fmt>
    <folder>{v}</folder>
    <filename>{v}_{t}.jpg</filename>
    <source><database>cosmoimd</database><release>synthetic</release></source>
    <size><width>1240</width><height>1080</height><depth>3</depth></size>
{objs}</annotation>
"""
OBJ = """    <object>
        <name>lesion</name>
        <unique_id>{uid}</unique_id>
        <box_id>{b}</box_id>
        <bndbox><xmin>{x0}</xmin><xmax>{x1}</xmax><ymin>{y0}</ymin><ymax>{y1}</ymax></bndbox>
    </object>
"""
SEGS = ["ceacum", "ascending", "transverse", "descending", "sigmoid", "rectum"]
SITES = ["caecum", "ascending", "hepatic flexure", "transverse", "splenic flexure",
         "descending", "sigmoid", "rectum"]


def lesion_frames(rng, fps, start, n_frames, hist):
    """First a short, broken first view, then a long view later."""
    frames = []
    t = start
    scale = 0.6 if hist == "AD" else 0.9
    for _ in range(int(rng.integers(1, 4))):
        n = max(1, int(rng.lognormal(np.log(scale * fps), 1.0)))
        frames += list(range(t, min(t + n, n_frames)))
        t += n + int(rng.integers(1, int(1.5 * fps)))
    t += int(rng.integers(int(2 * fps), int(30 * fps)))
    n = int(rng.integers(int(5 * fps), int(40 * fps)))
    frames += list(range(t, min(t + n, n_frames)))
    return sorted(set(frames))


def main(root):
    rng = np.random.default_rng(7)
    raw = Path(root) / "data" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    videos, lesions = [], []
    fps_by_cohort = {"001": 29.97, "002": 25.0, "003": 50.0, "004": 30.0}
    for c, fps in fps_by_cohort.items():
        for vv in range(1, 4):
            v = f"{c}-{vv:03d}"
            n_frames = int(fps * 60 * 4)
            n_les = int(rng.integers(1, 5))
            videos.append(dict(unique_video_name=v, age=int(rng.integers(45, 80)),
                               sex=rng.choice(["M", "F"]), endoscope_brand="Olympus",
                               fps=fps, num_frames=n_frames, num_lesions=n_les,
                               bbps=int(rng.integers(6, 10))))
            pos = {}
            for k in range(1, n_les + 1):
                hist = rng.choice(["AD", "HP", "NO POLYP", "SSL"], p=[.45, .4, .1, .05])
                uid = f"{v}_{k}"
                start = int(rng.integers(0, n_frames // 2))
                pos[uid] = lesion_frames(rng, fps, start, n_frames, hist)
                lesions.append(dict(unique_object_id=uid, unique_video_name=v,
                                    **{"size [mm]": int(rng.choice([2, 3, 4, 5, 6, 8, 12]))},
                                    site=rng.choice(SITES), histology_extended=hist,
                                    histology_class=hist))
            by_frame = {}
            for uid, fr in pos.items():
                for k, t in enumerate(fr):
                    side = int(40 + min(400, 3 * k))       # box grows as the lesion is approached
                    by_frame.setdefault(t, []).append((uid, side))
            # phase labels: outside, insertion, then withdrawal segments
            ph = (["outside"] * int(0.03 * n_frames) + ["insertion"] * int(0.35 * n_frames))
            rest = n_frames - len(ph)
            for i, sname in enumerate(SEGS):
                ph += [sname] * (rest // len(SEGS) + (1 if i < rest % len(SEGS) else 0))
            ph = ph[:n_frames]
            for t in rng.integers(0, n_frames, size=50):
                ph[t] = "uncertain"
            (raw / "phase").mkdir(exist_ok=True)
            pd.DataFrame({"frame_filename": [f"{v}_{t}.jpg" for t in range(n_frames)], "GT": ph}).to_csv(
                raw / "phase" / f"{v}.csv", index=False)
            skip = set(rng.integers(0, n_frames, size=3)) if v == "002-002" else set()
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w:gz") as tar:
                for t in range(n_frames):
                    if t in skip:
                        continue
                    objs = "".join(OBJ.format(uid=u, b=i + 1, x0=600 - sd // 2, x1=600 + sd // 2,
                                              y0=500 - sd // 2, y1=500 + sd // 2)
                                   for i, (u, sd) in enumerate(by_frame.get(t, [])))
                    data = XML.format(v=v, t=t, objs=objs).encode()
                    info = tarfile.TarInfo(f"{v}_annotations/{v}_{t}.xml")
                    info.size = len(data)
                    tar.addfile(info, io.BytesIO(data))
            (raw / f"{v}_annotations.tar.gz").write_bytes(buf.getvalue())
    pd.DataFrame(videos).to_csv(raw / "video_info.csv", index=False)
    pd.DataFrame(lesions).to_csv(raw / "lesion_info.csv", index=False)
    print(f"SYNTHETIC data written to {raw}: {len(videos)} videos, {len(lesions)} lesions")


if __name__ == "__main__":
    main(sys.argv[1])
