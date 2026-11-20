"""Version 2, Step 3.1: primary results unchanged.

- data/derived/lesions.json is byte-identical to results/checks/lesions_v1.json
- every raw and formatted value in results/results.json equals results_v1.json
- every data/derived/annotations/<video>.json (frame lists) has the same SHA-256
  as in version 1 (results/checks/annotations_v1_sha256.txt, made from a copy of
  the version 1 files taken before the version 2 run)

Run from the project root:  python results/checks/v2_check1_primary_unchanged.py
"""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CK = ROOT / "results" / "checks"


def same(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    return a == b


def main():
    ok = True
    a = (ROOT / "data" / "derived" / "lesions.json").read_bytes()
    b = (CK / "lesions_v1.json").read_bytes()
    r = a == b
    ok &= r
    print(f"lesions.json byte-identical to v1: {r} ({len(a)} vs {len(b)} bytes)")

    R2 = json.loads((ROOT / "results" / "results.json").read_text())
    R1 = json.loads((CK / "results_v1.json").read_text())
    for part in ("raw", "fmt", "settings"):
        k1, k2 = set(R1[part]), set(R2[part])
        diff = [k for k in k1 & k2 if not same(R1[part][k], R2[part][k])]
        r = not diff and k1 == k2
        ok &= r
        print(f"results.json[{part}]: {len(k1)} v1 keys, {len(k2)} v2 keys, "
              f"only v1 {sorted(k1 - k2)[:5]}, only v2 {sorted(k2 - k1)[:5]}, "
              f"differing values {len(diff)} {diff[:5]} -> {'PASS' if r else 'FAIL'}")

    want = {}
    for line in (CK / "annotations_v1_sha256.txt").read_text().splitlines():
        h, name = line.split(maxsplit=1)
        want[name.lstrip("*")] = h
    bad = []
    for name, h in want.items():
        got = hashlib.sha256((ROOT / "data" / "derived" / "annotations" / name).read_bytes()).hexdigest()
        if got != h:
            bad.append(name)
    r = not bad
    ok &= r
    print(f"annotation frame-list files identical to v1: {len(want) - len(bad)} of {len(want)} "
          f"{bad[:5]} -> {'PASS' if r else 'FAIL'}")
    print("OVERALL:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
