"""Step 4.1: audit facts for the report.

Reads the audit outputs and the raw metadata and prints annotation mode,
frame-index base, native fps values, missing XML files, exclusions, the
adenoma and hyperplastic counts, and extraction issues. Compares lesion and
box totals with the dataset paper (132 resected lesions, 55 adenomas,
351,264 boxes, 2,757,723 frames).

Run from the project root:  python results/checks/check1_audit_summary.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
R, D, RAW = ROOT / "results", ROOT / "data" / "derived", ROOT / "data" / "raw"


def main():
    vi = pd.read_csv(RAW / "video_info.csv")
    li = pd.read_csv(RAW / "lesion_info.csv")
    rec = pd.read_csv(R / "recordings.csv", dtype={"cohort": str})
    ex = pd.read_csv(R / "exclusion_log.csv") if (R / "exclusion_log.csv").stat().st_size > 2 else pd.DataFrame()
    xs = pd.read_csv(D / "extraction_summary.csv")
    les = json.loads((D / "lesions.json").read_text())
    L = pd.DataFrame([{k: v for k, v in x.items() if k != "runs"} for x in les])

    print("== Recordings")
    print("video_info rows:", len(vi), "| annotation archives extracted:", len(xs))
    print("total frames (video_info num_frames):", int(vi.num_frames.sum()))
    print("total XML files:", int(xs.n_xml.sum()), "| total boxes:", int(xs.n_boxes.sum()))
    print("annotation mode:", rec["mode"].value_counts().to_dict())
    print("index base:", rec.index_base.value_counts().to_dict())
    print("native fps:", rec.fps.value_counts().sort_index().to_dict())
    print("fps by cohort:", rec.groupby("cohort").fps.agg(lambda s: sorted(s.unique())).to_dict())
    print("recordings with missing XML:", int((rec.missing_xml > 0).sum()),
          "| total missing XML files:", int(rec.missing_xml.sum()))
    if (rec.missing_xml > 0).any():
        print(rec.loc[rec.missing_xml > 0, ["video", "num_frames", "n_xml", "missing_xml",
                                            "xml_min", "xml_max"]].to_string(index=False))
    print("XML out of range:", int(rec.xml_out_of_range.sum()), "| duplicate XML:", int(rec.dup_xml.sum()))
    print("n_xml vs num_frames (n_xml - num_frames):",
          (rec.n_xml - rec.num_frames).value_counts().to_dict())
    iss = xs.issues.map(json.loads)
    print("extraction issues:", {v: i for v, i in zip(xs.video, iss) if i})
    names = {}
    for o in xs.object_names.map(json.loads):
        for k, v in o.items():
            names[k] = names.get(k, 0) + v
    print("object <name> values:", names)
    print("recording duration, min: median", round(rec.duration_min.median(), 1),
          "range", round(rec.duration_min.min(), 1), "-", round(rec.duration_min.max(), 1))

    print("\n== Lesions")
    print("lesion_info rows:", len(li), "| histology:", li.histology_class.value_counts().to_dict())
    print("analysis-ready:", len(L), "| by histology:", L.histology.value_counts().to_dict())
    print("excluded:", len(ex), ex.reason.value_counts().to_dict() if len(ex) else {})
    if len(ex):
        print(ex[["uid", "histology", "reason"]].to_string(index=False))
    print("AD:", int((L.histology == "AD").sum()), "in", L[L.histology == "AD"].video.nunique(), "recordings",
          "| HP:", int((L.histology == "HP").sum()), "in", L[L.histology == "HP"].video.nunique(), "recordings")
    print("recordings with >=1 lesion in lesion_info:", li.unique_video_name.nunique(),
          "| with AD or HP:", L[L.histology.isin(["AD", "HP"])].video.nunique())
    print("lesions with duplicate lesion-frame boxes:", int((L.n_dup_lesion_frame > 0).sum()))
    print("lesions with boxes outside the frame range:", int((L.n_out_of_range > 0).sum()))
    print("lesions with missing XML near first appearance:", int((L.missing_xml_near_first > 0).sum()),
          L.loc[L.missing_xml_near_first > 0, ["uid", "histology", "missing_xml_near_first"]].to_dict("records"))
    print("region:", L.groupby("histology").region.value_counts().to_dict())
    print("site->region:", L.groupby("site").region.first().to_dict())
    print("size_mm missing:", int(L.size_mm.isna().sum()))
    print("AD + HP by cohort:", L[L.histology.isin(["AD", "HP"])].groupby(["cohort", "histology"]).size().to_dict())

    print("\n== Versus dataset paper")
    print(f"lesions {len(li)} (paper 132) | adenomas {int((li.histology_class == 'AD').sum())} (paper 55) | "
          f"boxes {int(xs.n_boxes.sum())} (paper 351,264) | frames {int(vi.num_frames.sum())} (paper 2,757,723)")


if __name__ == "__main__":
    main()
