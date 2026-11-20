"""Version 2, Step 3.2: phase labels.

Reads data/raw/phase/<video>.csv directly (does not import analysis_extra.py).
For each recording: CSV rows versus num_frames, frame-number range, frames left
unknown (n.a., uncertain, missing or unrecognized label), label counts, and the
order of insertion and withdrawal: last insertion frame versus first withdrawal
frame, and the number of insertion frames after the first withdrawal frame.
Lists recordings with more than 5% unknown frames.

Run from the project root:  python results/checks/v2_check2_phase_labels.py
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
WITHDRAWAL = {"ceacum", "cecum", "caecum", "ileum", "ascending", "transverse",
              "descending", "sigmoid", "rectum"}
KNOWN = WITHDRAWAL | {"outside", "insertion"}
NUM = re.compile(r"_(\d+)(?:\.0+)?\.(?:jpg|jpeg|png)$", re.I)


def main():
    vi = pd.read_csv(ROOT / "data" / "raw" / "video_info.csv")
    les = pd.read_csv(ROOT / "results" / "lesion_level_results.csv")
    with_ad = set(les[les.histology == "AD"].video)
    rows, all_labels = [], {}
    for _, v in vi.iterrows():
        name, nfr = v.unique_video_name, int(v.num_frames)
        p = ROOT / "data" / "raw" / "phase" / f"{name}.csv"
        if not p.exists():
            rows.append(dict(video=name, file="missing"))
            continue
        d = pd.read_csv(p, low_memory=False)
        num = d.frame_filename.astype(str).str.extract(NUM)[0].astype(float)
        lab = d.GT.astype(str).str.strip().str.lower()
        for k, c in lab.value_counts().items():
            all_labels[k] = all_labels.get(k, 0) + int(c)
        order = np.argsort(num.to_numpy())
        lab_sorted = lab.to_numpy()[order]
        num_sorted = num.to_numpy()[order]
        ins = np.where(lab_sorted == "insertion")[0]
        wd = np.where(np.isin(lab_sorted, list(WITHDRAWAL)))[0]
        unknown = int((~np.isin(lab_sorted, list(KNOWN))).sum()) + max(0, nfr - len(d))
        rows.append(dict(
            video=name, has_adenoma=name in with_ad, rows=len(d), num_frames=nfr,
            rows_minus_frames=len(d) - nfr, frame_min=int(num.min()), frame_max=int(num.max()),
            unparsed=int(num.isna().sum()), duplicates=int(num.duplicated().sum()),
            unknown_frames=unknown, unknown_pct=100 * unknown / nfr,
            n_outside=int((lab == "outside").sum()), n_insertion=len(ins), n_withdrawal=len(wd),
            last_insertion_frame=int(num_sorted[ins[-1]]) if len(ins) else None,
            first_withdrawal_frame=int(num_sorted[wd[0]]) if len(wd) else None,
            insertion_after_first_withdrawal=int((ins > wd[0]).sum()) if len(ins) and len(wd) else 0,
            withdrawal_before_last_insertion=int((wd < ins[-1]).sum()) if len(ins) and len(wd) else 0,
            labels="; ".join(f"{k}={c}" for k, c in lab.value_counts().items())))
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "results" / "checks" / "v2_check2_phase_per_recording.csv", index=False)
    pd.set_option("display.width", 250)
    print("Per recording (full table in v2_check2_phase_per_recording.csv):")
    print(df.drop(columns=["labels"]).to_string(index=False))
    print("\nAll labels over 60 files:", dict(sorted(all_labels.items(), key=lambda x: -x[1])))
    print("Files missing:", int((df.get("file") == "missing").sum()) if "file" in df else 0)
    print("Rows equal num_frames in", int((df.rows_minus_frames == 0).sum()), "of", len(df))
    print("Frame range 1..num_frames in", int(((df.frame_min == 1) & (df.frame_max == df.num_frames)).sum()),
          "of", len(df), "| range 0..num_frames-1 in",
          int(((df.frame_min == 0) & (df.frame_max == df.num_frames - 1)).sum()))
    print("Unparsed frame names:", int(df.unparsed.sum()), "| duplicate frame numbers:", int(df.duplicates.sum()))
    print("Unknown frames overall: %.2f%%; median per recording %.2f%%" %
          (100 * df.unknown_frames.sum() / df.num_frames.sum(), df.unknown_pct.median()))
    clean = (df.insertion_after_first_withdrawal == 0)
    print(f"Insertion entirely before withdrawal (no insertion frame after the first withdrawal frame): "
          f"{int(clean.sum())} of {len(df)}")
    if (~clean).any():
        print(df.loc[~clean, ["video", "has_adenoma", "last_insertion_frame", "first_withdrawal_frame",
                              "insertion_after_first_withdrawal", "withdrawal_before_last_insertion"]]
              .to_string(index=False))
    # Which withdrawal-segment labels occur before the last insertion frame?
    early = {}
    for _, v in vi.iterrows():
        d = pd.read_csv(ROOT / "data" / "raw" / "phase" / f"{v.unique_video_name}.csv", low_memory=False)
        lab = d.GT.astype(str).str.strip().str.lower().to_numpy()
        ins = np.where(lab == "insertion")[0]
        if not len(ins):
            continue
        pre = lab[:ins[-1]]
        for k in WITHDRAWAL:
            early[k] = early.get(k, 0) + int((pre == k).sum())
    tot_wd = int(df.n_withdrawal.sum())
    n_early = sum(early.values())
    print(f"\nWithdrawal-segment frames that come before the last insertion frame: {n_early} of {tot_wd} "
          f"({100 * n_early / tot_wd:.1f}%); by label: "
          f"{ {k: v for k, v in sorted(early.items(), key=lambda x: -x[1]) if v} }")
    print("Insertion frames after the first withdrawal frame: "
          f"{int(df.insertion_after_first_withdrawal.sum())} of {int(df.n_insertion.sum())} "
          f"({100 * df.insertion_after_first_withdrawal.sum() / df.n_insertion.sum():.1f}%), "
          f"of which 003-015 alone {int(df.set_index('video').loc['003-015', 'insertion_after_first_withdrawal'])}")

    hi = df[df.unknown_pct > 5]
    print(f"\nRecordings with more than 5% unknown frames: {len(hi)}")
    if len(hi):
        print(hi[["video", "has_adenoma", "unknown_frames", "unknown_pct"]].round(1).to_string(index=False))


if __name__ == "__main__":
    main()
