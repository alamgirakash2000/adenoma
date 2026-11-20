"""Steps 4.2 and 4.3.

4.2  grid_maxdiff in results/results.json must be at most 0.002
     (exact loss versus 10,000 evenly spaced phases, all lesions, all rates).
4.3  in results/lesion_level_results.csv, every loss_r{r}_g02 must be at
     least fvis_r{r} (duration-only lower bound), tolerance 1e-9.
     Also reported, not required: the same for fspan_r{r}.

Run from the project root:  python results/checks/check2_3_grid_and_bound.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RATES = [1, 2, 5, 10]


def main():
    ok = True
    R = json.loads((ROOT / "results" / "results.json").read_text())
    g = float(R["raw"]["grid_maxdiff"])
    print(f"4.2 grid_maxdiff = {g:.6f}  (limit 0.002) -> {'PASS' if g <= 0.002 else 'FAIL'}")
    ok &= g <= 0.002

    rows = list(csv.DictReader(open(ROOT / "results" / "lesion_level_results.csv", newline="")))
    print(f"\n4.3 lesions checked: {len(rows)}")
    for r in RATES:
        bad = [x["uid"] for x in rows if float(x[f"loss_r{r}_g02"]) < float(x[f"fvis_r{r}"]) - 1e-9]
        bad_span = [x["uid"] for x in rows if float(x[f"loss_r{r}_g02"]) < float(x[f"fspan_r{r}"]) - 1e-9]
        gap = max(float(x[f"loss_r{r}_g02"]) - float(x[f"fvis_r{r}"]) for x in rows)
        print(f"  r={r:>2}: loss < fvis in {len(bad)} lesions {bad[:5]} -> {'PASS' if not bad else 'FAIL'};"
              f" loss < fspan in {len(bad_span)}; largest loss - fvis = {gap:.4f}")
        ok &= not bad
        # per-lesion exact vs grid, for the record
        d = max(abs(float(x[f"loss_r{r}_g02"]) - float(x[f"gridloss_r{r}"])) for x in rows)
        print(f"         max |exact - grid| at this rate = {d:.6f}")
    print("\nOVERALL:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
