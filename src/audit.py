"""Audit the extracted annotations and build the analysis-ready lesion file.

Checks
- join between lesion_info.csv, video_info.csv and annotation unique_ids
- native frame rate, frame count and frame-index convention per recording
- whether every frame has an XML file (then a file without a box is a
  negative frame and a missing file is missing data) or only annotated
  frames do (then a frame without a file is treated as negative)
- duplicates, out-of-range indices, missing files inside first appearances

Writes data/derived/lesions.json, results/audit_report.md,
results/exclusion_log.csv and results/recordings.csv.
"""
from __future__ import annotations

import json
import math
import re

import numpy as np
import pandas as pd

import config as C
from core import from_runs, split_episodes, to_runs

ANN = C.DERIVED / "annotations"


def norm_cols(df):
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    return df


def parse_size(v):
    if pd.isna(v):
        return np.nan
    m = re.search(r"\d+(\.\d+)?", str(v))
    return float(m.group(0)) if m else np.nan


def region_of(site):
    s = str(site).lower()
    if any(k in s for k in C.PROXIMAL_KEYS):
        return "proximal"
    if any(k in s for k in C.DISTAL_KEYS):
        return "distal"
    return "unknown"


def main():
    vi = norm_cols(pd.read_csv(C.RAW / "video_info.csv"))
    li = norm_cols(pd.read_csv(C.RAW / "lesion_info.csv"))
    size_col = next(c for c in li.columns if c.lower().startswith("size"))
    li["size_mm"] = li[size_col].map(parse_size)
    li["histology_class"] = li["histology_class"].astype(str).str.strip().str.upper()
    li["region"] = li["site"].map(region_of)
    li["cohort"] = li["unique_video_name"].astype(str).str[:3]
    vi["cohort"] = vi["unique_video_name"].astype(str).str[:3]

    report = ["# Annotation audit", ""]
    report += [f"- Recordings in video_info.csv: {len(vi)}",
               f"- Lesions in lesion_info.csv: {len(li)}",
               f"- Histology classes: {li.histology_class.value_counts().to_dict()}",
               f"- Sites: {li.site.value_counts().to_dict()}",
               f"- Region mapping: {li.groupby('site').region.first().to_dict()}",
               f"- Size values not parsed as numbers: {int(li.size_mm.isna().sum())}", ""]

    recs, excl, lesions = [], [], []
    ann_uids_all = set()
    for _, v in vi.iterrows():
        name = v["unique_video_name"]
        fps, nfr = float(v["fps"]), int(v["num_frames"])
        path = ANN / f"{name}.json"
        if not path.exists():
            recs.append(dict(video=name, status="no annotation file"))
            continue
        a = json.loads(path.read_text())
        ann_uids_all |= set(a["lesions"])
        xml = from_runs(a["xml_runs"])
        all_frames_mode = a["n_xml"] >= 0.99 * nfr
        if all_frames_mode:
            base = int(a["xml_min"])
        else:
            base = 1 if a["xml_max"] is not None and a["xml_max"] >= nfr else 0
        full = np.arange(base, base + nfr)
        missing = np.setdiff1d(full, xml) if all_frames_mode else np.zeros(0, int)
        out_of_range = int(((xml < base) | (xml >= base + nfr)).sum())
        recs.append(dict(video=name, cohort=name[:3], fps=fps, num_frames=nfr,
                         duration_min=nfr / fps / 60, n_xml=a["n_xml"],
                         mode="all frames" if all_frames_mode else "annotated frames only",
                         index_base=base, xml_min=a["xml_min"], xml_max=a["xml_max"],
                         missing_xml=int(missing.size), xml_out_of_range=out_of_range,
                         dup_xml=a["n_dup_xml"], issues=json.dumps(a["issues"]),
                         endoscope=v.get("endoscope_brand"), bbps=v.get("bbps"),
                         age=v.get("age"), sex=v.get("sex")))
        for _, L in li[li.unique_video_name == name].iterrows():
            uid = L["unique_object_id"]
            row = dict(uid=uid, video=name, cohort=name[:3], fps=fps,
                       histology=L["histology_class"],
                       histology_extended=L.get("histology_extended"),
                       size_mm=L["size_mm"], site=L["site"], region=L["region"])
            if not (np.isfinite(fps) and fps > 0):
                excl.append(dict(row, reason="invalid fps"))
                continue
            if uid not in a["lesions"]:
                excl.append(dict(row, reason="no annotation boxes for unique_id"))
                continue
            fr = from_runs(a["lesions"][uid]["runs"])
            in_rng = fr[(fr >= base) & (fr < base + nfr)]
            if in_rng.size == 0:
                excl.append(dict(row, reason="no positive frame inside recording range"))
                continue
            f0 = in_rng - base                              # 0-based frames
            ep = split_episodes(f0, fps, C.GAP_PRIMARY_S)[0]
            win_hi = ep[-1] + int(math.ceil(max(C.ALL_GAPS_S) * fps)) + 1
            miss0 = missing - base
            miss_in_first = int(((miss0 >= f0[0]) & (miss0 <= win_hi)).sum())
            lesions.append(dict(row, index_base=base, n_box=int(a["lesions"][uid]["n_box"]),
                                n_dup_lesion_frame=a["lesions"][uid]["n_dup_lesion_frame"],
                                n_out_of_range=int(fr.size - in_rng.size),
                                missing_xml_near_first=miss_in_first,
                                runs=to_runs(f0).tolist()))
    li_uids = set(li.unique_object_id)
    orphan = sorted(ann_uids_all - li_uids)
    rec_df = pd.DataFrame(recs)
    rec_df.to_csv(C.RESULTS / "recordings.csv", index=False)
    pd.DataFrame(excl).to_csv(C.RESULTS / "exclusion_log.csv", index=False)
    (C.DERIVED / "lesions.json").write_text(json.dumps(lesions))

    report += ["## Recordings", "",
               f"- Annotation mode counts: {rec_df['mode'].value_counts().to_dict() if 'mode' in rec_df else {}}",
               f"- Native fps values: {rec_df['fps'].value_counts().to_dict() if 'fps' in rec_df else {}}",
               f"- Index base counts: {rec_df['index_base'].value_counts().to_dict() if 'index_base' in rec_df else {}}",
               f"- Recordings with missing XML files: {int((rec_df.get('missing_xml', pd.Series([0])) > 0).sum())}",
               f"- Recordings with XML indices outside the frame range: {int((rec_df.get('xml_out_of_range', pd.Series([0])) > 0).sum())}",
               "", "## Lesions", "",
               f"- Analysis-ready lesions: {len(lesions)}",
               f"- Excluded lesions: {len(excl)}"
               + (f" ({pd.DataFrame(excl).reason.value_counts().to_dict()})" if excl else ""),
               f"- Annotation unique_ids not in lesion_info.csv: {len(orphan)} {orphan[:20]}",
               f"- Lesions with duplicate lesion-frame boxes: {sum(l['n_dup_lesion_frame'] > 0 for l in lesions)}",
               f"- Lesions with missing XML near the first appearance: {sum(l['missing_xml_near_first'] > 0 for l in lesions)}",
               "", "Duplicates were removed. Frame indices were sorted numerically.",
               "Durations and sampling losses do not depend on the index base,",
               "because shifting all frames by one does not change gaps or phase coverage."]
    (C.RESULTS / "audit_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
