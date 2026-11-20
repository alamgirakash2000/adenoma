# REPORT v2: exploratory analyses X1 to X6, new figures and tables

Run on 16 November 2026 on REAL-Colon v2 plus the public phase labels (Figshare 26472913 v1).
Primary results (`results/REPORT.md`) are unchanged. Every number below comes from
`results/extra_results.json` / `extra_summary.md`, except those marked [c7], which come from
`results/checks/v2_check7_phase_fix_and_details_output.txt`. Means are over lesions with 95% CIs from 2,000
stratified recording bootstraps (seed 20261116). The view rule is the primary one (0.2 s gaps joined).
Adenomas n = 55, hyperplastic polyps n = 54. pp = percentage points. All analyses are exploratory.

## X1 Procedure phase at the first view

- Phase labels exist for all 60 recordings. 0.15% of frames are unknown. Every lesion's first view has a known phase.
- **First seen during insertion: 7 of 55 adenomas (12.7%, CI 3.9 to 22.4).** The other 48 were first seen during
  withdrawal. Hyperplastic polyps: 11 of 54 (20.4%, CI 7.1 to 35.4).
- 3 adenomas (001-003_1, 001-009_1 and 004-015_1, all distal) and 10 hyperplastic polyps have **no annotated
  frame during withdrawal**. All were first seen during insertion and apparently removed before withdrawal. [c7]
- The other 4 insertion-first adenomas reach their first withdrawal view after 0.51, 0.93, 11.73 and 25.91 min
  (median 6.3) [c7]. The hyperplastic equivalent rests on 1 lesion (25.3 min), so it is not usable.
- For all 48 withdrawal-first adenomas, the first withdrawal view is the first view [c7].
- First withdrawal view, adenomas (n = 52): duration median 1.99 s (IQR 1.04–4.81). Under 1 s in 21.2%
  (CI 11.5 to 32.2).

  | | 1 frame/s | 2 frames/s | 5 frames/s | 10 frames/s |
  |---|---|---|---|---|
  | First withdrawal view lost, % (CI) | 9.9 (5.1–15.4) | 3.4 (0.8–6.5) | 0.0 | 0.0 |

- Box at first frame: insertion-first adenomas median 2.31%, withdrawal-first 0.40% of screen. Loss at
  1 frame/s: 24.8% versus 10.0% [c7]. With n = 7 this is descriptive only.

## X2 After the first view (adenomas)

- Seen again after **1.23 s** (median; IQR 0.60–2.15; CI of the median 0.83 to 1.55). Hyperplastic: 0.67 s (0.37–1.35).
- First view of ≥ 2 s starts **1.43 s** after the first appearance (IQR 0.00–4.06). Hyperplastic: 0.00 (0.00–2.36).
- Last annotated frame (removal) comes **2.1 min** after the first appearance (IQR 1.3–3.6). Hyperplastic: 1.7 min (1.0–2.4).
- Separate views: 12 (IQR 8–23.5), as in version 1.

## X3 Visibility on screen

- **Adenoma box at the first frame: 0.40% of the screen** (median; IQR 0.21–0.86; CI 0.32 to 0.59).
  During the first view as a whole it is 1.21% (0.76–2.68). **During the longest view it is 3.35%** (2.14–8.24).
- The first frame is smaller than the longest view in 53 of 55 adenomas (96.4%, CI 91.1 to 100). The median
  ratio is 8.0 [c7]. 42 of 55 first-frame boxes cover under 1% of the screen [c7].
- **Position: the first frame sits near the edge.** Centre distance (0 = centre, 1 = corner) is 0.74 (IQR 0.61–0.78) at the
  first frame against 0.32 (0.23–0.41) during the longest view.
- Hyperplastic polyps look the same: first frame 0.58% (0.29–0.82), longest view 3.19%, centre distance 0.66 versus 0.36.
- **First view counted only once the box reaches a minimum size** (all 55 adenomas reach each threshold):

  | Box threshold | Delay to start, s, median (IQR) | First view, s, median | Lost 1 /s | Lost 2 /s | Lost 5 /s | Lost 10 /s |
  |---|---|---|---|---|---|---|
  | none (primary) | 0 | 1.87 | 11.8 | 4.4 | 0.3 | 0.0 |
  | ≥ 0.5% | 0.03 (0.00–0.11) | 1.50 | 19.4 (12.4–27.0) | 8.6 (4.2–13.8) | 2.4 | 1.1 |
  | **≥ 1% (main)** | 0.10 (0.04–0.65) | 0.80 | **37.6 (28.9–47.3)** | **25.9 (17.9–34.9)** | 12.5 (6.3–19.9) | 5.5 (1.2–10.6) |
  | ≥ 2% | 1.70 (0.11–6.06) | 0.88 | 38.5 (29.3–48.1) | 26.9 (18.9–34.9) | 11.8 | 5.6 |

  Under the 1% rule the first view is shorter than the primary one in 44 of 55 adenomas, and under 1 s in 30 of 55 (primary: 13).
  The box size hovers around the threshold, so the rule splits views. 9 adenomas get a "first view" under 0.2 s,
  and 3 get a single frame [c7]. Part of the higher loss therefore comes from the threshold cutting a continuous view,
  not from the lesion leaving the screen.

## X4 Rate sweep (first view lost, mean %, 95% CI)

| frames/s | 0.5 | 0.75 | 1 | 1.5 | 2 | 3 | 4 | 5 | 6 | 8 | 10 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Adenoma | 26.0 (19.2–34.1) | 17.0 | 11.8 | 6.9 (2.9–11.6) | 4.4 | 2.2 (0.3–4.6) | **1.0 (0.0–2.4)** | **0.3 (0.0–1.0)** | 0.4 | 0.4 | 0.0 | 0.0 |
| Hyperplastic | 26.1 | 18.2 | 13.1 | 7.9 | 5.7 | 4.0 | 3.5 | 3.0 (0.0–5.8) | 2.4 | 1.4 | 0.7 | 0.0 |

- **Lowest rate with mean adenoma loss ≤ 1%: 4 frames/s** (0.97%). The upper CI first falls to 1% at 5 frames/s.
  Mean loss ≤ 5% from 2 frames/s. For hyperplastic polyps, ≤ 1% needs 10 frames/s and ≤ 5% needs 3 frames/s.
- The adenoma mean rises from 0.30% at 5 frames/s to 0.36% at 6 and 8. This comes from one fragmented first view
  (001-009_1: 0.167 at 5, 0.200 at 6) and is real sampling geometry [c7].

## X5 Per procedure (36 recordings with ≥ 1 adenoma, one shared sampling clock)

| | 1 frame/s | 2 frames/s | 5 frames/s | 10 frames/s |
|---|---|---|---|---|
| ≥ 1 adenoma loses its first view, % (CI) | **17.9 (10.0–26.5)** | **6.7 (1.9–12.5)** | 0.5 (0.0–1.5) | 0.0 |
| ≥ 1 adenoma loses its first withdrawal view | 14.7 (7.7–22.7) | 5.0 (1.1–9.8) | 0.0 | 0.0 |

## X6 Distal colon only (19 adenomas versus 50 hyperplastic polyps), adenoma minus hyperplastic

| Outcome | Difference (95% CI) |
|---|---|
| First view under 1 s (31.6% versus 28.0%) | +3.6 pp (−22.0 to 31.1) |
| Loss at 1 frame/s | +1.2 pp (−9.9 to 14.8) |
| Median first-view duration | −0.97 s (−2.92 to 1.23) |

There is no difference, as in the full sample, but the intervals are wide.

## Story check (EXPERIMENT_PLAN.md, "The story for the paper")

1. **"An adenoma's first view is brief, and the adenoma then comes and goes many times." Confirmed, and
   strengthened.** The first view lasts a median 1.87 s, with 13 of 55 (23.6%) under 1 s. Each adenoma has a median of 12 views. It is seen again
   a median 1.23 s after the first view ends, and the first view of 2 s or longer starts 1.43 s after first appearance. New in this version:
   the first view is also **small and peripheral**. The box covers 0.40% of the screen at the first frame against 3.35% during the
   longest view, and is smaller in 96.4% of adenomas. The centre distance is 0.74 against 0.32.
2. **"Sampling at 1 to 2 frames/s removes that first view for a real share of adenomas and procedures, but
   never the adenoma itself." Confirmed.**
   - Adenomas: 11.8% (6.4–18.0) at 1 frame/s and 4.4% (1.3–8.1) at 2.
   - Procedures: 17.9% (10.0–26.5) at 1 frame/s and 6.7% (1.9–12.5) at 2.
   - Restricted to withdrawal: 9.9% and 3.4% of adenomas, 14.7% and 5.0% of procedures.
   - No adenoma is lost from the whole recording at any rate. Because the adenoma returns after about 1.2 s, the usual cost is a delay of about 1 s
     (an annotated frame is kept within 3 s in 96.4% at 1 frame/s, version 1).
3. **"About 4 to 5 frames/s keeps about 99%." Confirmed for adenomas under the primary definition, weakened
   by the sensitivity analyses.** Adenoma loss is 1.0% (CI 0.0 to 2.4) at 4 frames/s and 0.3% (0.0 to 1.0) at 5. Per procedure it is 0.5% at 5.
   It does not hold for hyperplastic polyps (3.0% at 5 frames/s; 1% is reached only at 10). It also does not hold when the first view
   is counted from a 1% box: 12.5% is lost at 5 frames/s and 5.5% at 10. The paper should give the 99% rule for the annotated
   first view only, and show the box-size sensitivity next to it.
4. **"First-view duration alone predicts the loss, which gives a simple rule for choosing a rate." Confirmed.**
   The prediction max(0, 1 − rate × duration) gives 11.7% versus 11.8% exact at 1 frame/s and is equal at 2, 5 and 10 (version 1).
   In Figure 2(b) every adenoma lies on its line except 2 at 1 frame/s, the largest gap being 4 pp. The rule is only as good as the duration
   distribution put into it. Under the 1% box rule, first views are shorter (median 0.80 s), so the rule gives a higher rate.

**What changes the story.**
- Insertion is a small part of the picture: 12.7% of adenomas were first seen during insertion, not a large share.
  3 of those 7 were never seen during withdrawal, apparently removed during insertion.
- The new strong finding is that first views are tiny and at the edge of the screen. Together with the box-size
  sensitivity, this means "visible" in the annotations often means a small, peripheral object. If the first view
  is defined by a box of at least 1% of the screen, loss rises from 11.8% to 37.6% at 1 frame/s. So the primary estimate is
  not inflated by backward tracing of tiny boxes; it is the lower of the two. Part of that rise is threshold
  flicker, though, so state it as a sensitivity range, not a corrected estimate.
- Do not claim adenoma-specific behavior: there is no adenoma–hyperplastic difference overall or within the distal colon.

## Verification (Step 3; scripts and outputs in `results/checks/v2_*`)

1. **Primary results unchanged: PASS.** `lesions.json` is byte-identical to `lesions_v1.json`. All 225 raw, 782 formatted
   and 7 settings values in `results.json` equal `results_v1.json`. All 60 frame-list files in `data/derived/annotations/`
   have the same SHA-256 as version 1.
2. **Phase labels:**
   - All 60 CSVs are present (MD5 checked, `phase_manifest.csv`), with columns `frame_filename` and `GT`.
   - Rows equal `num_frames` in 60 of 60. Frames are numbered 1..num_frames in all 60, with no unparsed names and no duplicates.
   - Labels: insertion 968,062; transverse 576,841; sigmoid 282,874; descending 242,760; ascending 232,285; ceacum 217,503;
     rectum 166,985; outside 50,021; ileum 16,243; uncertain 4,149. Unknown frames: 0.15% overall.
     Only **001-012 (no lesions) exceeds 5% unknown (9.3%)**.
   - Insertion comes strictly before withdrawal in 32 of 60 recordings. In the other 28, the only withdrawal labels
     before the last insertion frame are cecum (55,475) and ileum (730), which is 3.2% of withdrawal frames. That is back-and-forth at the turning
     point; no colon-segment label appears during insertion.
   - In 003-015, 28,049 insertion frames (19 min) follow a first 37-s cecum label (see Anything odd).
3. **Boxes: PASS.** Box frames equal annotated frames, both count and set, for 132 of 132 lesions. The duplicate boxes in
   003-001_1 (3) and 003-005_1 (1) are collapsed to the larger box. Areas lie in (0, 1] (min 0.000028, max 0.998) and centre
   distance in [0, 0.87].
   - Image sizes: one per recording, 11 across the dataset: 1352×1080, 1350×1080, 1248×959, 1246×1080,
     1244×1080, 1164×1034, 1164×1010, 1162×1007, 1160×1052, 1158×1024, 1158×1008. Areas are shares of each recording's own image.
4. **Shared clock: PASS.** In the 22 recordings with exactly one adenoma, the per-procedure loss equals the lesion-level loss within
   0.00017 (limit 0.002). In all 36 recordings, the per-procedure loss lies between the largest single loss and the sum of losses.
5. **Sweep: PASS.** The sweep at 1, 2, 5 and 10 frames/s equals the primary values exactly, per lesion and as means, for both groups.
6. **Spot check X1 to X3: PASS.** Recomputed from the raw phase CSV and the raw XML of the first frame
   (ElementTree), for the three shortest first views:

   | Adenoma | Phase | Seen again | Box at first frame |
   |---|---|---|---|
   | 003-005_2 | withdrawal (transverse) | 1.080 s | 0.183% |
   | 001-009_1 | insertion | 0.968 s | 38.30% |
   | 001-004_2 | withdrawal (transverse) | 1.468 s | 1.512% |

   All values match the pipeline.
7. **Figures and tables:**
   - Figure 1(c): the legend ran over the y axis, the "13%" label touched the axis, and an empty "Unclear" segment left a gray line.
     I fixed all three (layout only). No other overlaps, legends over data or cut panel labels.
   - Both PDFs embed Times New Roman (regular and bold). The PNGs are 600 dpi and 6.4 in wide.
   - `tables.docx` rendered with Word: 2 pages, each table fits its landscape page. I fixed one awkward wrap ("n" / "= 54")
     with non-breaking spaces in the Word file.
   - Tests: 11 of 11 pass (`v2_step1_pytest_output.txt`).

## Changes and choices

- **Phase CSVs are 1-based** (`001-001_1.jpg` … `_45465.jpg`); annotations are 0-based. As written, `load_phase` would have shifted
  every label by one frame. It now detects the base and maps CSV frame k to frame k − 1. The fix is logged in
  `docs/protocol_changes.md` and was made before the exploratory step first ran. Effect: no lesion's phase classification
  changes. Only 002-003_4 (hyperplastic, annotated from frame 0) has a different first-frame label, and the fallback rule
  gives "insertion" either way [c7].
- **Layout fixes:** Figure 1(c) in `src/make_figures.py` (legend, narrow-segment label, empty segment); Table 2 non-breaking spaces in
  `src/make_tables.py`. No data, definitions or other code changed. `analysis.py`, `config.py` definitions and the
  box tags needed no change: the XML box tags match the README sample.
- Before the run, `lesions.json` and `results.json` were copied to `results/checks/lesions_v1.json` and `results_v1.json`. The SHA-256
  values of the version 1 frame lists are in `annotations_v1_sha256.txt`.
- `run_log.txt` has two version 2 runs: the first, and a final clean run after the layout fixes. The exploratory outputs are byte-identical.
- The existing conda environment was used; no packages changed, so `requirements.txt` is unchanged. Conda was called by its full path.
- Insertion-to-withdrawal time is reported as the 4 individual values rather than a median with CI, because n = 4. The
  hyperplastic value (n = 1) is not reported.

## Anything odd

- **003-015:** the cecum is labeled at 22.9 min, then 19 min of "insertion", then the cecum again, then withdrawal. This could be a
  second intubation or a labeling choice. It affects phase only for lesions in that window.
- **13 lesions were never annotated during withdrawal** (3 adenomas, 10 hyperplastic), all first seen during insertion. These are
  probably polyps removed on the way in. One of them is the 17-mm adenoma 001-009_1 (box 38% of the screen, first view 0.2 s), which is
  version 1's highest-loss adenoma.
- **Hyperplastic 002-003_4 is annotated from frame 0** of its recording.
- **The 1% box rule fragments views** (single-frame "first views" in 3 adenomas). Its loss estimates are an upper-side
  sensitivity, not a cleaner primary.
- **Bootstrap "CIs" in `extra_results.json`** for counts (`ad_n`, `*_reached_n`, `proc_n`), for `hp_ins_to_wd_*` (n = 1) and for
  some quartiles (for example `ad_sustained_q1` [0, 0]) are degenerate or meaningless; do not report them.
- The non-monotone sweep step (0.30% at 5 frames/s versus 0.36% at 6) is real, from one lesion.
- Recording 001-012 is the only one with many "uncertain" phase frames (9.3%), and it has no lesions.
