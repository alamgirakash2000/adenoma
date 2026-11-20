"""Download REAL-Colon files from Figshare+ and the public phase labels.

1. REAL-Colon v2 (article 22202866): the two CSV files, the dataset description
   and the 60 annotation archives (about 72 MB). No image frames (about 880 GB).
2. Temporal segmentation labels (article 26472913, v1, CC BY 4.0): one CSV per
   recording with a procedure-phase or colon-segment label for every frame
   (about 80 MB), saved in data/raw/phase/.

Existing files with a matching MD5 are reused.
Writes results/data_manifest.csv and results/phase_manifest.csv.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone

import pandas as pd
import requests

import config as C


def md5sum(path, chunk=1 << 20) -> str:
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def get_json(url, tries=5):
    for i in range(tries):
        try:
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            return r.json()
        except Exception as exc:  # network hiccup, retry with backoff
            if i == tries - 1:
                raise
            print(f"  retry {i + 1} for {url}: {exc}")
            time.sleep(2 ** i)


def download(url, dest, expected_md5, tries=5):
    tmp = dest.with_suffix(dest.suffix + ".part")
    for i in range(tries):
        try:
            with requests.get(url, stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(tmp, "wb") as fh:
                    for block in r.iter_content(1 << 20):
                        fh.write(block)
            got = md5sum(tmp)
            if expected_md5 and got != expected_md5:
                raise IOError(f"MD5 mismatch {got} != {expected_md5}")
            tmp.replace(dest)
            return "downloaded"
        except Exception as exc:
            if i == tries - 1:
                return f"failed: {exc}"
            print(f"  retry {i + 1} for {dest.name}: {exc}")
            time.sleep(2 ** i)


def fetch_article(article_id, version, dest_dir, suffixes, manifest_name):
    dest_dir.mkdir(parents=True, exist_ok=True)
    url = C.FIGSHARE_API.format(id=article_id, v=version)
    meta = get_json(url)
    (dest_dir / f"figshare_article_{article_id}.json").write_text(json.dumps(meta, indent=1))
    files = [f for f in meta["files"] if f["name"].endswith(suffixes)]
    print(f"Figshare {article_id} v{meta.get('version')}: {len(meta['files'])} files, "
          f"{len(files)} selected ({sum(f['size'] for f in files) / 1e6:.1f} MB)")
    rows = []
    for f in sorted(files, key=lambda x: x["name"]):
        dest = dest_dir / f["name"]
        expected = f.get("computed_md5") or f.get("supplied_md5")
        if dest.exists() and md5sum(dest) == expected:
            status = "reused (md5 ok)"
        else:
            status = download(f["download_url"], dest, expected)
        print(f"  {f['name']}: {status}")
        rows.append(dict(name=f["name"], figshare_article=article_id, figshare_file_id=f["id"],
                         size_bytes=f["size"], md5=expected, url=f["download_url"], status=status,
                         local_path=str(dest.relative_to(C.ROOT)), version=meta.get("version"),
                         checked_utc=datetime.now(timezone.utc).isoformat(timespec="seconds")))
    man = pd.DataFrame(rows)
    man.to_csv(C.RESULTS / manifest_name, index=False)
    return man


def main():
    a = fetch_article(C.FIGSHARE_ARTICLE_ID, C.FIGSHARE_VERSION, C.RAW,
                      ("_annotations.tar.gz", ".csv", ".md"), "data_manifest.csv")
    b = fetch_article(C.PHASE_ARTICLE_ID, C.PHASE_VERSION, C.PHASE_RAW, (".csv",),
                      "phase_manifest.csv")
    bad = pd.concat([a, b])
    bad = bad[~bad.status.str.startswith(("downloaded", "reused"))]
    if len(bad):
        print(f"ERROR: {len(bad)} files failed. See results/*_manifest.csv")
        sys.exit(1)
    print("All files present and verified.")


if __name__ == "__main__":
    main()
