"""X8 step 1: plan the test lesions, read their boxes and fetch only their frames.

Plan. Lesions in the TRUE-Colon test split (videos 13 to 15 of each study). By
default only videos holding an adenoma or a hyperplastic polyp are used (six
videos, about 126 GB of frame archives). --all-test adds the two other test
videos (about 191 GB in all). For each lesion we keep its annotated frames up to
60 s after its first frame. Annotated frames are the only frames where a
detection can be checked against a box.

Boxes. Read again from the local annotation archives in data/raw, since
data/derived/boxes keeps only box size and position.

Frames. Each REAL-Colon frame archive (SSS-VVV_frames.tar.gz on Figshare) is one
gzip stream, so it cannot be read at an offset. We stream it once from start to
end, never write the archive to disk, keep only the planned frames, letterbox them
to 640 x 640 exactly as the released detectors were trained, and check the MD5 of
the whole stream at the end. A failed or corrupt stream is retried up to 4 times.
Finished videos are recorded in data/derived/x8/done and skipped on a rerun.

Usage (from src/):
    python x8_fetch_frames.py [--all-test] [--jobs 2] [--plan-only]
Outputs: data/derived/x8/plan.json, gt/<video>.json, frames/<video>/*.jpg,
         done/frames_<video>.json, results/x8_fetch_report.md
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import tarfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

import config as C
import core
import x8_config as X
from extract_annotations import COORD_RE, FILE_NUM_RE, FILE_RE, H_RE, NUM_RE, OBJ_RE, UID_RE, W_RE

EST_MB_PER_FRAME = 0.15        # letterboxed 640 x 640 JPEG at quality 100
ATTEMPTS = 4


# ------------------------------------------------------------------- plan ---
def make_plan(all_test: bool) -> dict:
    lesions = json.loads((C.DERIVED / "lesions.json").read_text())
    test = X.test_lesions(lesions)
    if all_test:
        videos = sorted({L["video"] for L in test})
    else:
        videos = sorted({L["video"] for L in test
                         if L["histology"] in (C.PRIMARY_CLASS, C.COMPARATOR_CLASS)})
    plan = dict(window_s=X.WINDOW_S, all_test=all_test, gap_s=C.GAP_PRIMARY_S,
                videos={}, lesions={})
    for v in videos:
        Ls = [L for L in test if L["video"] == v]
        wanted = []
        for L in Ls:
            f = core.from_runs(L["runs"])
            w = X.lesion_window(L)
            e1 = core.split_episodes(f, L["fps"], C.GAP_PRIMARY_S)[0]
            plan["lesions"][L["uid"]] = dict(
                video=v, histology=L["histology"], size_mm=L["size_mm"], site=L["site"],
                fps=L["fps"], index_base=L["index_base"], first=int(f[0]),
                window_runs=core.to_runs(w).tolist(), n_window=int(w.size),
                first_view_runs=core.to_runs(e1).tolist(),
                first_view_beyond_window=bool(e1[-1] > w[-1]))
            wanted.append(w + L["index_base"])
        raw = np.unique(np.concatenate(wanted))
        plan["videos"][v] = dict(fps=Ls[0]["fps"], index_base=Ls[0]["index_base"],
                                 lesions=[L["uid"] for L in Ls],
                                 wanted_raw_runs=core.to_runs(raw).tolist(),
                                 n_wanted=int(raw.size))
    X.PLAN.write_text(json.dumps(plan, indent=1))
    return plan


# ----------------------------------------------------------------- boxes ---
def frame_index(member_name: str, data: bytes):
    """Frame number as extract_annotations.py reads it (filename field first)."""
    fnum = None
    fm = FILE_RE.search(data)
    if fm:
        fmm = FILE_NUM_RE.search(fm.group(1).decode(errors="replace"))
        fnum = int(fmm.group(1)) if fmm else None
    if fnum is not None:
        return fnum
    mnum = NUM_RE.search(member_name.rsplit("/", 1)[-1])
    return int(mnum.group(1)) if mnum else None


def read_gt(video: str, vplan: dict, lplan: dict) -> dict:
    out_path = X.GT / f"{video}.json"
    if out_path.exists():
        return json.loads(out_path.read_text())
    wanted = set(core.from_runs(vplan["wanted_raw_runs"]).tolist())
    uids = set(vplan["lesions"])
    boxes = {u: {} for u in uids}
    sizes = {}
    with tarfile.open(C.RAW / f"{video}_annotations.tar.gz", "r|gz") as tar:
        for m in tar:
            if not m.isfile() or not m.name.lower().endswith(".xml"):
                continue
            data = tar.extractfile(m).read()
            idx = frame_index(m.name, data)
            if idx is None or idx not in wanted:
                continue
            wm, hm = W_RE.search(data), H_RE.search(data)
            if wm and hm:
                sizes[str(idx)] = [float(wm.group(1)), float(hm.group(1))]
            for ob in OBJ_RE.findall(data):
                um = UID_RE.search(ob)
                if not um:
                    continue
                u = um.group(1).decode(errors="replace")
                if u not in uids:
                    continue
                try:
                    v = {k: float(rx.search(ob).group(1)) for k, rx in COORD_RE.items()}
                except AttributeError:
                    continue
                boxes[u].setdefault(str(idx), []).append(
                    [v[b"xmin"], v[b"ymin"], v[b"xmax"], v[b"ymax"]])
    missing = {}
    for u in uids:
        L = lplan[u]
        need = core.from_runs(L["window_runs"]) + L["index_base"]
        missing[u] = int(sum(str(i) not in boxes[u] for i in need))
    rec = dict(video=video, boxes=boxes, xml_sizes=sizes, frames_without_box=missing)
    out_path.write_text(json.dumps(rec))
    return rec


# ---------------------------------------------------------------- frames ---
class HashingReader:
    """File-like wrapper that hashes and counts every byte read."""

    def __init__(self, raw):
        self.raw = raw
        self.md5 = hashlib.md5()
        self.n = 0

    def read(self, n=-1):
        b = self.raw.read() if n is None or n < 0 else self.raw.read(n)
        self.md5.update(b)
        self.n += len(b)
        return b


def open_source(url: str):
    """Binary stream for an https:// URL (Figshare) or a file:// path (tests)."""
    if url.startswith("file://"):
        f = open(url[len("file://"):], "rb")
        return f, f.close
    import requests
    r = requests.get(url, stream=True, timeout=(30, 300), allow_redirects=True,
                     headers={"User-Agent": "adenoma-firstview-x8"})
    r.raise_for_status()
    r.raw.decode_content = False
    return r.raw, r.close


def stream_once(video: str, wanted: set, finfo: dict) -> dict:
    from PIL import Image
    out_dir = X.FRAMES / video
    out_dir.mkdir(parents=True, exist_ok=True)
    src, close = open_source(finfo["download_url"])
    reader = HashingReader(src)
    sizes, found = {}, set()
    t0, last = time.time(), 0
    bad = 0
    try:
        with tarfile.open(fileobj=reader, mode="r|gz", bufsize=1 << 20) as tar:
            for m in tar:
                if reader.n - last > 2e9:
                    last = reader.n
                    rate = reader.n / 1e6 / max(time.time() - t0, 1e-6)
                    print(f"  {video}: {reader.n / 1e9:.1f} of {finfo['size'] / 1e9:.1f} GB, "
                          f"{rate:.0f} MB/s, frames {len(found)} of {len(wanted)}", flush=True)
                if not m.isfile():
                    continue
                mm = FILE_NUM_RE.search(m.name.rsplit("/", 1)[-1])
                if not mm or int(mm.group(1)) not in wanted:
                    continue
                idx = int(mm.group(1))
                data = tar.extractfile(m).read()
                try:
                    with Image.open(io.BytesIO(data)) as im:
                        sizes[str(idx)] = list(im.size)
                        dest = out_dir / f"{video}_{idx:06d}.jpg"
                        if not dest.exists():
                            im.load()
                            lb = X.letterbox(im.convert("RGB"))
                            tmp = dest.with_suffix(".part")
                            lb.save(tmp, "JPEG", quality=X.JPEG_QUALITY, subsampling=0)
                            os.replace(tmp, dest)
                    found.add(idx)
                except (OSError, ValueError, SyntaxError):
                    bad += 1
        while reader.read(1 << 20):      # hash the rest of the stream (tar padding)
            pass
    finally:
        close()
    md5 = reader.md5.hexdigest()
    expect = finfo.get("md5")
    return dict(video=video, bytes=reader.n, md5=md5, md5_expected=expect,
                md5_ok=(md5 == expect) if expect else None,
                size_ok=(reader.n == finfo["size"]) if finfo.get("size") else None,
                n_wanted=len(wanted), n_found=len(found), n_bad_images=bad,
                missing=sorted(wanted - found)[:200], n_missing=len(wanted - found),
                frame_sizes=sizes, seconds=round(time.time() - t0, 1))


def fetch_video(video: str, wanted_runs: list, finfo: dict) -> dict:
    mark = X.MARKS / f"frames_{video}.json"
    if mark.exists():
        rec = json.loads(mark.read_text())
        on_disk = len(list((X.FRAMES / video).glob("*.jpg")))
        if rec.get("complete") and rec.get("md5_ok") is not False and on_disk == rec["n_found"]:
            rec["skipped"] = True
            return rec
    wanted = set(core.from_runs(wanted_runs).tolist())
    errors = []
    for attempt in range(1, ATTEMPTS + 1):
        print(f"{video}: attempt {attempt}, {finfo['size'] / 1e9:.1f} GB to stream", flush=True)
        try:
            rec = stream_once(video, wanted, finfo)
        except Exception as e:   # network, gzip, tar or disk error: retry the whole stream
            errors.append(f"attempt {attempt}: {type(e).__name__}: {e}")
            print(f"{video}: {errors[-1]}", flush=True)
            time.sleep(min(30 * attempt, 120))
            continue
        if rec["md5_ok"] is False or rec["size_ok"] is False:
            errors.append(f"attempt {attempt}: checksum or size mismatch")
            shutil.rmtree(X.FRAMES / video, ignore_errors=True)
            continue
        rec.update(complete=True, attempts=attempt, errors=errors)
        mark.write_text(json.dumps(rec))
        print(f"{video}: done, {rec['n_found']} of {rec['n_wanted']} frames, "
              f"MD5 {'ok' if rec['md5_ok'] else rec['md5_ok']}, {rec['seconds'] / 60:.0f} min", flush=True)
        return rec
    rec = dict(video=video, complete=False, errors=errors)
    mark.write_text(json.dumps(rec))
    return rec


def figshare_files() -> dict:
    local = C.RAW / f"figshare_article_{C.FIGSHARE_ARTICLE_ID}.json"
    if local.exists():
        art = json.loads(local.read_text())
    else:
        from download_data import get_json
        art = get_json(C.FIGSHARE_API.format(id=C.FIGSHARE_ARTICLE_ID, v=C.FIGSHARE_VERSION))
    out = {}
    for f in art["files"]:
        out[f["name"]] = dict(download_url=f["download_url"], size=f.get("size"),
                              md5=f.get("computed_md5") or f.get("supplied_md5"))
    return out


# ------------------------------------------------------------------ main ---
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all-test", action="store_true", help="all eight test videos with lesions")
    ap.add_argument("--jobs", type=int, default=2, help="videos streamed at the same time")
    ap.add_argument("--plan-only", action="store_true")
    a = ap.parse_args()

    plan = make_plan(a.all_test)
    print(f"Plan: {len(plan['lesions'])} lesions in {len(plan['videos'])} videos, "
          f"{sum(v['n_wanted'] for v in plan['videos'].values())} frames")
    gt = {v: read_gt(v, vp, plan["lesions"]) for v, vp in plan["videos"].items()}
    nobox = {u: n for g in gt.values() for u, n in g["frames_without_box"].items() if n}
    if nobox:
        print("Planned frames without a box (should be none):", nobox)
    if a.plan_only:
        return

    files = figshare_files()
    jobs = []
    for v, vp in plan["videos"].items():
        name = f"{v}_frames.tar.gz"
        if name not in files:
            sys.exit(f"{name} is not in the Figshare file list")
        jobs.append((v, vp["wanted_raw_runs"], files[name]))
    need_gb = sum(vp["n_wanted"] for vp in plan["videos"].values()) * EST_MB_PER_FRAME / 1e3
    free_gb = shutil.disk_usage(X.X8).free / 1e9
    stream_gb = sum(j[2]["size"] or 0 for j in jobs) / 1e9
    print(f"Streaming {stream_gb:.0f} GB (not stored). Frames need about {need_gb:.1f} GB, "
          f"{free_gb:.0f} GB free.")
    if free_gb < need_gb + X.MIN_FREE_GB:
        sys.exit(f"Not enough free disk: need {need_gb + X.MIN_FREE_GB:.0f} GB, have {free_gb:.0f} GB")

    recs = []
    with ProcessPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        futs = [ex.submit(fetch_video, *j) for j in jobs]
        for fu in as_completed(futs):
            recs.append(fu.result())
    recs.sort(key=lambda r: r["video"])

    lines = ["# X8 frame fetch", "",
             f"- Lesions planned: {len(plan['lesions'])} in {len(plan['videos'])} videos "
             f"({'all test videos' if a.all_test else 'videos with an adenoma or hyperplastic polyp'})",
             f"- Window: annotated frames up to {X.WINDOW_S:.0f} s after each lesion's first frame",
             f"- Planned frames without a box: {nobox or 'none'}", "",
             "| Video | Archive GB | Frames planned | Found | Missing | Bad images | MD5 | Minutes |",
             "|---|---|---|---|---|---|---|---|"]
    for r in recs:
        if not r.get("complete"):
            lines.append(f"| {r['video']} | failed: {'; '.join(r.get('errors', []))} |||||||")
            continue
        lines.append(f"| {r['video']} | {r['bytes'] / 1e9:.1f} | {r['n_wanted']} | {r['n_found']} | "
                     f"{r['n_missing']} | {r['n_bad_images']} | "
                     f"{'ok' if r['md5_ok'] else ('not given' if r['md5_ok'] is None else 'FAIL')} | "
                     f"{r['seconds'] / 60:.0f} |")
    (C.RESULTS / "x8_fetch_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if any(not r.get("complete") for r in recs):
        sys.exit("Some videos failed. Rerun x8_fetch_frames.py: finished videos are skipped.")


if __name__ == "__main__":
    main()
