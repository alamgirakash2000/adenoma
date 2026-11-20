# Frozen analysis protocol

Frozen on 16 November 2026, before any REAL-Colon outcome was computed.
The code in `src/config.py` and `src/core.py` implements exactly this text.
Any later change goes to `docs/protocol_changes.md` with the date, the reason and
whether it was made before or after outcomes were seen. The original definitions
stay reported as primary.

## Question

1. Descriptive aim. How long, and how continuously, is a histologically confirmed
   adenoma visible when it first appears in a full-length colonoscopy recording,
   compared with a hyperplastic polyp?
2. Applied aim. How often does periodic frame sampling at 1, 2, 5 and 10 frames per
   second keep no annotated frame of that first appearance?

## Data

- REAL-Colon version 2, Figshare+ article 22202866 (doi 10.25452/figshare.plus.22202866.v2),
  CC BY 4.0. Only `video_info.csv`, `lesion_info.csv`, `dataset_description.md` and the
  60 `*_annotations.tar.gz` archives (about 72 MB). No image frames.
- Every download is checked against the Figshare MD5 and listed in `results/data_manifest.csv`.

## Population

- Primary: lesions with `histology_class` = AD (adenoma).
- Comparison: `histology_class` = HP (hyperplastic polyp).
- Other classes (SSL, TSA, OTHER, NO POLYP): counted and described only.
- Eligible: identifier links `lesion_info.csv` to at least one annotated frame inside
  the frame range of a recording with a finite, positive native frame rate.
- Every exclusion is listed with its reason in `results/exclusion_log.csv`.

## Annotation handling

- Frame index from the `<filename>` tag, else from the XML file name. Sorted numerically.
  Duplicate lesion-frame pairs removed.
- If XML files exist for (almost) all frames, a file without a box for a lesion is a
  negative frame, and a missing file is missing data. If XML files exist only for
  annotated frames, a frame without a file is negative.
- Index base (0 or 1) is detected per recording. Durations and losses do not depend on it.

## First appearance (episode) definition

- Starts at the earliest annotated frame of the lesion.
- Joins later annotated frames while each gap of unannotated frames lasts at most
  0.2 s (gap frames / fps). The first longer gap ends it.
- Bridged frames stay unannotated. Only annotated frames can be kept by sampling.
- Duration (span) = (last − first + 1) / fps. Visible time = annotated frames / fps.
- Sensitivity: strictly continuous runs (0 s), 0.5 s and 1.0 s gap rules.

## Sampling model

- Rates r = 1, 2, 5, 10 frames per second. Clock anchored to the recording start,
  phase uniform on [0, 1/r). Each sampling time t keeps native frame ceil(t·fps).
- Frame i is kept exactly when some sampling time lies in ((i − 1)/fps, i/fps].
- Retention probability of a frame set = |union of those intervals modulo 1/r| ÷ (1/r).
  Computed exactly. Checked against 10,000 evenly spaced phases.
- Duration-only formula: max(0, 1 − r·d). With d = visible time it is a lower bound on
  the exact loss. With d = span it is a weaker lower bound.

## Outcomes

- Primary: per adenoma and rate, probability that no annotated frame of the first
  appearance is kept. Summary: mean over adenomas, equal lesion weight.
- Secondary: probability of keeping at least one annotated frame within 1 s and 3 s of
  the first annotated frame (any annotated frame in the window). Delay from first
  appearance to the first kept annotated frame (mean over 2,000 phases per lesion,
  summarized by median and IQR over lesions). Difference in loss versus 1 frame/s.
- Descriptive: first-appearance duration and visible time (median, IQR), share shorter
  than 1 s and 2 s, episodes per lesion, time from first appearance to the start of the
  longest episode, total visible time.

## Statistics

- 2,000 bootstrap resamples of whole recordings, stratified by clinical study (cohort)
  when every cohort has at least 2 recordings with eligible lesions. Seed 20261116.
  Percentile 95% intervals. All statistics computed on the same resamples, so differences
  are paired.
- Sensitivity: alternative gap rules, equal weight per recording, leave one cohort out,
  excluding lesions with missing XML near the first appearance, exact versus grid.
- Exploratory, descriptive only: size ≤ 5 mm versus > 5 mm, proximal (cecum, ascending,
  hepatic flexure, transverse) versus distal (splenic flexure, descending, sigmoid, rectum).
- No p-values. No subgroup inference.

## Interpretation limits written into the paper

- Annotations mark retrospective visibility, traced backward from resection by annotators
  who knew the lesion existed. Not recognizability, not detection.
- 60 of 368 recordings selected by the dataset authors with a penalty score.
- No detector and no endoscopist. Real-time CADe systems process every frame. The result
  concerns offline analysis of sampled video.
