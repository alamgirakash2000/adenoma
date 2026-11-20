"""Step 4.4: independent recomputation for three adenomas.

Reads data/derived/lesions.json directly. Does NOT import src/core.py (or any
project module); only the Python standard library is used.

For the adenomas with the shortest, median and longest first appearance
(0.2 s gap rule), it recomputes
  - first-appearance duration (span, first to last annotated frame, inclusive)
  - visible time (annotated frames only)
  - exact loss probability at 1 frame/s
and compares them with results/lesion_level_results.csv.

Independent loss algorithm (different from core.py's interval-union method):
the phase circle [0, 1/r) is cut at every frame boundary (i-1)/fps and i/fps
(mod 1/r). Between cuts, the set of sampled frames does not change, so the
script takes the midpoint phase of every piece, actually generates the
sampling times phi + k/r, maps each to native frame ceil(t*fps), and checks
whether any of them is an annotated frame of the first appearance. Loss is the
total length of the pieces with no kept frame, divided by 1/r.

Run from the project root:  python results/checks/check4_independent_adenomas.py
"""
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GAP_S = 0.2
RATE = 1.0
TOL = 1e-9


def expand(runs):
    out = []
    for a, b in runs:
        out.extend(range(a, b + 1))
    return sorted(set(out))


def first_episode(frames, fps, gap_s):
    ep = [frames[0]]
    for prev, cur in zip(frames, frames[1:]):
        negatives = cur - prev - 1
        if negatives / fps > gap_s + 1e-9:
            break
        ep.append(cur)
    return ep


def loss_by_pieces(ep, fps, rate):
    T = 1.0 / rate
    epset = set(ep)
    cuts = {0.0, T}
    for i in ep:
        for x in ((i - 1) / fps, i / fps):
            cuts.add(x % T)
    cuts = sorted(cuts)
    lo_t, hi_t = (ep[0] - 1) / fps, ep[-1] / fps
    lost = 0.0
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-15:
            continue
        phi = 0.5 * (a + b)
        k = math.floor((lo_t - phi) / T)
        kept = False
        while True:
            t = phi + k * T
            if t > hi_t + 1e-12:
                break
            if t > lo_t:
                frame = math.ceil(t * fps - 1e-9)
                if frame in epset:
                    kept = True
                    break
            k += 1
        if not kept:
            lost += b - a
    return lost / T


def main():
    lesions = json.loads((ROOT / "data" / "derived" / "lesions.json").read_text())
    ads = []
    for L in lesions:
        if L["histology"] != "AD":
            continue
        f = expand(L["runs"])
        ep = first_episode(f, L["fps"], GAP_S)
        span = (ep[-1] - ep[0] + 1) / L["fps"]
        ads.append(dict(uid=L["uid"], fps=L["fps"], ep=ep, span=span,
                        visible=len(ep) / L["fps"]))
    ads.sort(key=lambda d: (d["span"], d["uid"]))
    n = len(ads)
    picks = {"shortest": ads[0], "median": ads[(n - 1) // 2], "longest": ads[-1]}
    # Extra, not required by the task: the adenoma whose first appearance has
    # the largest unannotated share (span - visible), which exercises the
    # bridged-gap logic that the three picks above may not.
    frag = max(ads, key=lambda d: (d["span"] - d["visible"], d["uid"]))
    if frag["span"] - frag["visible"] > 1e-9:
        picks["most fragmented (extra)"] = frag

    pipe = {}
    with open(ROOT / "results" / "lesion_level_results.csv", newline="") as fh:
        for row in csv.DictReader(fh):
            pipe[row["uid"]] = row

    print(f"Adenomas in lesions.json: {n}. Median taken as sorted position {(n - 1) // 2 + 1} of {n}.")
    all_ok = True
    for label, d in picks.items():
        loss = loss_by_pieces(d["ep"], d["fps"], RATE)
        P = pipe[d["uid"]]
        p_span, p_vis, p_loss = (float(P["first_span_s_g02"]), float(P["first_visible_s_g02"]),
                                 float(P["loss_r1_g02"]))
        ok = (abs(p_span - d["span"]) < TOL and abs(p_vis - d["visible"]) < TOL
              and abs(p_loss - loss) < 1e-6)
        all_ok &= ok
        print(f"\n[{label}] {d['uid']}  fps={d['fps']}  first-appearance frames={len(d['ep'])} "
              f"(frames {d['ep'][0]}..{d['ep'][-1]})")
        print(f"  span s     independent={d['span']:.6f}  pipeline={p_span:.6f}")
        print(f"  visible s  independent={d['visible']:.6f}  pipeline={p_vis:.6f}")
        print(f"  loss@1/s   independent={loss:.9f}  pipeline={p_loss:.9f}  "
              f"abs diff={abs(loss - p_loss):.2e}")
        for r in (2, 5, 10):   # extra rates, same independent method
            lr = loss_by_pieces(d["ep"], d["fps"], float(r))
            pr = float(P[f"loss_r{r}_g02"])
            ok_r = abs(lr - pr) < 1e-6
            ok &= ok_r
            print(f"  loss@{r}/s{' ' if r < 10 else ''}  independent={lr:.9f}  pipeline={pr:.9f}  "
                  f"abs diff={abs(lr - pr):.2e}  duration-only={max(0.0, 1 - r * d['visible']):.9f}")
        all_ok &= ok
        print(f"  -> {'MATCH' if ok else 'MISMATCH'}")
    print("\nOVERALL:", "PASS" if all_ok else "FAIL")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
