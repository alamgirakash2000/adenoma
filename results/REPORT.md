# REPORT: first appearances of adenomas in REAL-Colon

Real run on REAL-Colon v2, 16 November 2026. All numbers come from `results/results.json`, except
the ones marked [check5], which come from `results/checks/check5_extra_descriptives_output.txt`
(computed from the saved lesion-level file and the same 2,000 bootstrap replicates).
Losses are means over lesions with 95% CIs from 2,000 stratified recording bootstraps (seed 20261116).
First appearance uses the 0.2 s gap rule unless stated. pp = percentage points.

## Counts

- **Recordings:** 60 (15 per clinical study), 2,757,723 frames. One XML file for every frame in all
  60 recordings (2,757,723 files): no missing files, no out-of-range indices, frame index base 0
  everywhere. Durations range from 11.6 to 82.4 min (median 22.0).
- **Native fps:** 29.97 (36 recordings), 25 (23), 60 (1, recording 001-012, which has no lesions).
  Every analyzed lesion is at 25 or 29.97 fps.
- **Lesions:** 132 in `lesion_info.csv`, in 46 recordings, all of them analysis-ready.
  Adenoma (AD) 55 in 36 recordings, hyperplastic (HP) 54 in 24 recordings. Counted only:
  NO POLYP 19, SSL 2, TSA 1, OTHER 1. These match the dataset paper: 132 lesions, 55 adenomas,
  351,264 boxes, 2,757,723 frames.
- **Exclusions:** none. `exclusion_log.csv` is empty. All 132 annotation `unique_id`s join
  `unique_object_id` directly, with no orphans.
- **Audit notes:** two lesions had the same box twice in one frame (003-001_1 AD, 3 frames;
  003-005_1 HP, 1 frame). The duplicates were removed as the protocol specifies. Every size is numeric.
  All sites map to a region after one spelling fix (see Changes).

## E1 First appearance (Table 1, Figure 1)

| | Adenoma (n = 55) | Hyperplastic (n = 54) | AD − HP (95% CI) |
|---|---|---|---|
| Duration, s, median (IQR) | 1.87 (1.04–3.94) | 2.38 (0.85–9.05) | −0.51 (−1.97 to 0.70) |
| Visible time, s, median (IQR) | 1.87 (1.00–3.94) | 2.34 (0.85–9.05) | −0.47 (−1.96 to 0.72) [check5] |
| Shorter than 1 s, n (%) | 13 (23.6) | 16 (29.6) | −6.0 pp (−22.0 to 10.3) |
| Shorter than 2 s, n (%) | 30 (54.5) | 24 (44.4) | +10.1 pp (−8.8 to 28.1) |
| Episodes per lesion, median (IQR) | 12 (8–23.5) | 8.5 (5.25–13) | 3.5 (0.0 to 7.5) [check5] |
| Episodes, 1 s gap rule, median (IQR) | 6 (4–13) | 4 (2–7) | |
| Time to longest episode, s, median (IQR) | 24.0 (10.0–64.1) | 23.8 (7.32–40.6) | 0.25 (−6.72 to 19.14) [check5] |
| Total visible time, s, median (IQR) | 83.6 (58.1–120.9) | 76.5 (47.8–111.5) | |

- Adenoma 95% CIs: median duration 1.40 to 2.52 s. Share under 1 s 13.3 to 36.0%. Share under 2 s 43.5 to 65.5%.
- Shortest adenoma first appearance: 0.20 s. No adenoma is under 0.2 s, but 2 HP are 0.08 s (2 frames).
- 44 of 55 adenoma first appearances (80.0%) are one unbroken run. The other 11 have a median of
  0.04 s (about 1 frame) of bridged unannotated time [check5].
- The first appearance is a median 1.9% (IQR 1.1–5.0%) of the lesion's total visible time. It is the
  longest episode for only 3 of 55 adenomas. A median 4 episodes (IQR 2–8) come before the longest
  one [check5].

## E2 Sampling loss (Table 2, Figure 2)

| Adenomas | 1 frame/s | 2 frames/s | 5 frames/s | 10 frames/s |
|---|---|---|---|---|
| First appearance lost, mean % (95% CI) | 11.8 (6.4–18.0) | 4.4 (1.3–8.1) | 0.3 (0.0–1.0) | 0.0 (0.0–0.0) |
| Duration-only prediction max(0, 1 − r·visible), % | 11.7 | 4.4 | 0.3 | 0.0 |
| Exact − prediction, pp (95% CI) [check5] | 0.15 (−0.00 to 0.36) | 0.00 (0.00 to 0.00) | 0.00 (0.00 to 0.01) | 0.00 |
| Any chance of loss, n (%) | 15 (27.3) | 5 (9.1) | 1 (1.8) | 0 |
| Lost in ≥ half of alignments, n (%) | 5 (9.1) | 2 (3.6) | 0 | 0 |
| Change from 1 frame/s, pp (95% CI) | reference | −7.5 (−11.6 to −3.8) | −11.5 (−17.6 to −6.4) | −11.8 (−18.0 to −6.4) |
| Annotated frame kept within 1 s, % (95% CI) | 88.9 (82.9–94.1) | 96.3 (92.6–99.3) | 99.7 (99.0–100) | 100 |
| Annotated frame kept within 3 s, % (95% CI) | 96.4 (93.0–99.1) | 99.5 (98.4–100) | 100 | 100 |
| Delay to first kept frame, s, median (IQR) | 0.48 (0.48–0.61) | 0.23 (0.23–0.23) | 0.08 (0.08–0.08) | 0.03 (0.03–0.03) |
| Hyperplastic loss, % (95% CI) | 13.1 (7.8–18.3) | 5.7 (1.6–9.9) | 3.0 (0.0–5.8) | 0.7 (0.0–1.6) |
| AD − HP, pp (95% CI) | −1.3 (−8.4 to 6.9) | −1.3 (−6.4 to 4.3) | −2.7 (−5.5 to 0.0) | −0.7 (−1.6 to 0.0) |

- Gap between exact loss and prediction: only 2 adenomas exceed the prediction by more than 0.1 pp at 1 frame/s.
  The largest single-lesion gap is 4.0 pp (003-003_5: exact 20%, predicted 16%). At 2 frames/s no
  adenoma exceeds it. A prediction based on span instead of visible time is 11.2% at 1 frame/s (0.62 pp below exact).
- No adenoma is missed for the whole recording at any rate (probability 0.00%). At 1 frame/s, the
  first kept annotated frame comes more than 1 s after the first appearance with probability 11.1% (mean), up to 3.3 s
  for one lesion [check5].

## E3 Sensitivity (adenoma loss at 1 / 2 / 5 / 10 frames/s, %)

- Strictly continuous first appearance: 14.0 / 6.3 / 1.2 / 0.0
- Gaps up to 0.5 s: 10.0 / 3.7 / 0.3 / 0.0
- Gaps up to 1 s: 7.1 / 2.4 / 0.0 / 0.0
- Equal weight per recording: 12.1 (6.9–16.8) / 4.5 (1.4–7.0) / 0.5 (0.0–0.8) / 0.0
- Leave one clinical study out, range: 8.8–14.0 / 2.3–6.0 / 0.0–0.4 / 0.0. At 1 frame/s, leaving out
  001 gives 8.8, 002 gives 13.4, 003 gives 10.7 and 004 gives 14.0.
- Excluding lesions with missing XML near the first appearance: identical to primary (n = 55, because no file is missing).
- Exact versus 10,000 simulated phases: largest difference 0.000068 over all 132 lesions and rates.

## E4 Exploratory subgroups (adenomas, descriptive only)

- ≤ 5 mm (n = 44): median first appearance 1.99 s, loss 9.1% at 1 frame/s and 1.5% at 2 frames/s.
- \> 5 mm (n = 11): 1.17 s, 22.7% and 15.7%.
- Proximal (n = 36): 1.95 s, 11.1% and 4.8%.
- Distal (n = 19): 1.67 s, 13.3% and 3.5%.

## Does the story hold?

**1. "Adenomas often enter the view briefly at first." Confirmed, but not specific to adenomas.**
About one adenoma in four is first seen for under 1 s: 13 of 55 (23.6%, CI 13.3 to 36.0). Just over half
are first seen for under 2 s: 30 of 55 (54.5%). The median is 1.87 s. The first view is a small part of each
adenoma's visibility (median 1.9% of total visible time), and the longest view starts a median 24.0 s
later. Hyperplastic polyps look the same: 29.6% are under 1 s, a difference of −6.0 pp (CI −22.0 to 10.3), and the
difference in median duration is −0.51 s (CI −1.97 to 0.70).

**2. "... and in broken pieces at first." Weakened.** Visibility over the whole recording is broken into
many episodes. Every adenoma has more than one (median 12, IQR 8–23.5), a median 4 episodes come before the
longest one, and the first episode is the longest for only 3 of 55. The first appearance itself, however, is
almost never broken. 44 of 55 (80.0%) are a single unbroken run, and the other 11 contain a median of
0.04 s (about one frame) of unannotated time. Median visible time equals median duration (1.87 s). So
"broken pieces" describes the series of separate views, not the first view.

**3. "At a reduced frame rate the first view can drop out completely." Confirmed at 1 and 2 frames/s,
negligible at 5 and 10.** At 1 frame/s, 11.8% (CI 6.4 to 18.0) of adenoma first appearances are lost on
average. 15 of 55 adenomas (27.3%) have some chance of loss and 5 (9.1%) are lost in at least half of clock
alignments. The figures are 4.4% (CI 1.3 to 8.1) at 2 frames/s, 0.3% at 5 and 0.0% at 10. The result holds
across gap rules (7.1 to 14.0% at 1 frame/s), recording weighting (12.1%) and leave-one-study-out
(8.8 to 14.0%). The effect is mainly a short delay rather than a lost lesion. At 1 frame/s an annotated
frame is kept within 3 s in 96.4%, and no adenoma is lost for the whole recording.

**4. "Its length alone underestimates how often that happens." Rejected.** The duration-only
prediction is almost exactly the true loss: 11.7% versus 11.8% at 1 frame/s, a difference of 0.15 pp
(CI −0.00 to 0.36). The two are equal at 2, 5 and 10 frames/s. Only 2 of 55 adenomas exceed the prediction
by more than 0.1 pp. This follows from point 2: an unbroken first view is exactly the case where
max(0, 1 − r·d) is exact. The dataset therefore supports the simpler message: first-view length predicts
sampling loss.

**Adenoma versus hyperplastic.** None of the outcomes separates the groups. The loss differences are
−1.3, −1.3, −2.7 and −0.7 pp, and every CI includes 0. Hyperplastic polyps lose slightly more at
5 and 10 frames/s. Three of them have first views under 0.2 s (0.08, 0.08 and 0.12 s), and no adenoma does.

## Checks (Step 4, scripts and outputs in `results/checks/`)

1. Audit (`check1_audit_summary`): every figure under Counts above. The totals match the dataset paper exactly.
2. `grid_maxdiff` = 0.000068 (limit 0.002). **PASS**
3. `loss_r{r}_g02 ≥ fvis_r{r}` for all 132 lesions at all 4 rates (tolerance 1e-9). Loss ≥ `fspan` also holds. **PASS**
4. Independent recomputation using only the standard library, with a different algorithm. It cuts the phase
   circle at every frame boundary and actually samples each piece. Results:
   shortest 003-005_2 (0.200 s, loss 0.800), median 001-006_3 (1.869 s, 0.000) and longest
   002-006_2 (27.127 s, 0.000) match at 1, 2, 5 and 10 frames/s with absolute difference 0.
   I added the most fragmented adenoma, 003-003_5 (span 1.04 s, visible 0.84 s, loss 0.200 versus
   prediction 0.160), because the three required picks are unbroken runs that never test the
   bridged-gap logic. It also matches. **PASS**
5. Figures and tables were inspected visually. In Figure 1, the 10/s guide line ran through the legend text. The legend now has
   an opaque white box (layout only). Figure 2 has no layout problems: the black prediction dashes sit
   on the adenoma means because the two values are equal. `tables.docx` was rendered with Word: landscape,
   one table per page, no overflow.
   Also: unit tests 10/10 pass (`step1_pytest_output.txt`), and the synthetic dry run completed.

## Changes and choices

- **Site spelling "trasnverse"** (1 lesion) was added to the proximal keys as `"trasnv"` in `src/config.py`. This
  is anatomy only, made before the audit ran (`docs/protocol_changes.md`).
- **Recording 001-012** names its frames as floats (`001-012_40104.0.xml`), so every file read as
  frame 0. The two frame-number regexes in `src/extract_annotations.py` now accept `.0`, and extraction was
  rerun with `--force`. The recording has no lesions. `lesions.json` and every result came out byte-identical, and only the audit
  line for that recording changed (`docs/protocol_changes.md`).
- **Figure 1 legend:** opaque white background, as described above (`src/make_figures.py`).
- **Environment:** created from `environment.yml` with no changes (Python 3.12.16). `requirements.txt` now
  lists exact versions from `pip list --format=freeze`, because `pip freeze` prints conda build paths.
- **Commands:** `conda` is not on the PowerShell PATH on this machine, so I called it by full path
  (`C:\Users\alamg\anaconda3\Scripts\conda.exe`). `run_log.txt` holds three real runs: before the 001-012 fix,
  after it, and a final clean run. All produced identical results.
- No frozen definition was changed: gap rules, rates, outcomes, seed and bootstrap are as specified.

## Anything odd

- **Histology is confounded with study, site and frame rate.** 31 of 54 HP come from study 002, and
  study 004 has only 2 HP. 50 of 54 HP are distal, against 19 of 55 adenomas. Most HP are 25 fps (34 of 54),
  while most adenomas are 29.97 fps (33 of 55). 96% of HP are ≤ 5 mm. The AD–HP comparison is not like for like.
- **Larger adenomas had shorter first views** (median 1.17 s versus 1.99 s) and more loss at 1 frame/s
  (22.7% versus 9.1%). n = 11. This is counterintuitive and descriptive only. The largest adenoma (001-009_1,
  17 mm, the only one above 10 mm) has the highest loss (83% at 1 frame/s, with a 0.2 s first view).
- **The delay outcome mostly reflects the sampling grid.** For any first view at least one sampling
  interval long, the mean delay is about half the interval minus half a frame (0.48 s at 1 frame/s). That is why
  the IQRs at 2 to 10 frames/s are a single value and the bootstrap CIs of the median are degenerate.
- **Several `results.json` entries should not be reported.** Count-type entries carry bootstrap "CIs" that are
  resampling artifacts (for example `ad_nrec` = 36 with "CI" 20 to 27). `fmt.ad_share_med` prints "0.0"
  because of a wrong formatter; the raw value is 0.019.
- **Mixed decimals in Table 1.** Cells such as "8.5 (5.25–13)" and "23.8 (7.32–40.6)" mix decimal places
  because of the formatting rule. They were left unchanged (number format, not layout); harmonize them in the draft.
- The missing-XML sensitivity analysis cannot differ from the primary, because no file is missing in any recording.
- Sites are spelled inconsistently in `lesion_info.csv`: "sigma" for sigmoid, both "caecum" and "cecum", and "trasnverse".
