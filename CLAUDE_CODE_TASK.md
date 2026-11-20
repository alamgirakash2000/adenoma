# Task for Claude Code, version 4: finish version 3, then (optional) the real-detector experiment X8

**Scope.** Always run Part A. Run Part B only if the user's prompt asks for X8 (for example "run the
task with X8"). Without that, stop after Part A and its report.

Versions 1 and 2 are done (`results/REPORT.md`, `results/REPORT_v2.md`). Version 3 has not run yet, so
Part A is version 3 unchanged. Part B is new: experiment X8 runs the nine released REAL-Colon polyp
detectors on the held-out test videos (definition: `docs/protocol_extra.md`, X8).

Work through every step **on your own, from start to finish**. Do not ask questions, do not pause for
confirmation, and do not give the user commands to run. When a choice comes up, take the most reasonable
option, write it in `results/REPORT_v4.md` and continue. Long downloads are expected: keep going.

**Never:** run `git commit`, `git push` or any command that changes a git repository; delete anything in
`data/raw/`; change `src/config.py` or any setting in `src/x8_config.py`; download an image-frame archive
in any way other than through `src/x8_fetch_frames.py` (it streams the six planned archives and stores
only the planned frames, never the archive); upload or share the detector checkpoints (AGPL-3.0).

The machine is Windows. Call conda by its full path if it is not on PATH, as before. Run Python from
`src/`.

## Part A. Version 3 (no download)

Changes since version 2: `src/analysis_extra.py` (X3 box-size sensitivity starts the first view at the
first frame whose box covers the threshold, then keeps all annotated frames), new `src/analysis_delay.py`
(X7), `src/make_figures.py` (Figure 1C and 1D, capital panel letters, uncompressed CMYK TIFF files,
journal art rules: serif text in one 8 pt size, 10 pt bold panel letters, lines of at least 1 pt),
`src/make_tables.py`.

A1. Copy `results/extra_results.json` to `results/checks/extra_results_v2.json`. Then run:

```
conda run -n adenoma-firstview python analysis_extra.py
conda run -n adenoma-firstview python analysis_delay.py
conda run -n adenoma-firstview python make_figures.py
conda run -n adenoma-firstview python make_tables.py
conda run -n adenoma-firstview python -m pytest ../tests -q
```
All tests must pass (19 tests, including 8 synthetic X8 tests).

A2. Verify (save scripts and outputs in `results/checks/v3_*`):
1. Compare `results/extra_results.json` with `results/checks/extra_results_v2.json`. Only keys that
   start with `conspic_` may differ. Any other difference is a bug.
2. `results/results.json` and `data/derived/lesions.json` must be unchanged (byte-identical).
3. These values must appear (rounded as shown). List each with PASS or FAIL:
   - adenoma first view lost with the 1% onset: 15.6 (9.0 to 22.4) at 1 frame/s, 7.0 (2.8 to 11.3) at 2,
     1.2 (0.0 to 3.2) at 5, 0.0 at 10
   - with the 0.5% onset: 12.8 at 1 frame/s and 4.7 at 2. With the 2% onset: 9.4 and 4.8
   - delay to the 1% onset: median 0.10 s (IQR 0.04 to 0.65). First view under the 1% onset: median 2.44 s
   - `results/delay_summary.md`, adenomas at 1 frame/s: 95th percentile 2.64 s (1.48 to 3.92), median when
     the first view is lost 2.27 s (1.70 to 3.24), maximum 14.80 s, share above 1 s 11.1%, above 3 s 3.6%
   - at 2 frames/s: 95th percentile 0.48 s, median when lost 1.43 s. At 5 frames/s: median when lost 1.30 s
4. Each figure has `figures/FigureN.tif`, CMYK, 600 dpi, not compressed (check with Pillow:
   `im.mode == "CMYK"`, `im.info["compression"] == "raw"`). In the PDF versions, all text is one serif
   font at 8 pt except the 10 pt bold panel letters (check with pdfplumber), and no drawn line is
   thinner than 1 pt except the light timeline bars of Figure 1A.
5. Look at `figures/Figure1.png`, `figures/Figure2.png` and a render of `results/tables.docx`. Fix only
   layout problems (overlapping text, a legend over data, a cut label) in the figure or table code.

## Part B. X8, real detectors

### B1. Plan (seconds)

```
conda run -n adenoma-firstview python x8_fetch_frames.py --plan-only
```
Expected: 19 lesions (11 adenomas, 6 hyperplastic, 1 sessile serrated, 1 traditional serrated) in 6
videos (001-014, 002-014, 003-013, 003-015, 004-014, 004-015), 22,377 planned frames, and no planned frame
without a box. If any of this differs, stop Part B and report why.

### B2. Fetch frames (hours: about 126 GB are streamed, about 3.5 GB are kept)

```
conda run -n adenoma-firstview python x8_fetch_frames.py --jobs 2
```
- The script checks free disk first (frames plus 20 GB spare). If it stops for disk space, report it and
  skip to Step B6.
- Each archive is streamed once and checked with the Figshare MD5. A failed stream is retried up to 4
  times. If the script ends with failed videos, run it again (finished videos are skipped), up to 3 more
  times. A network that keeps failing: try `--jobs 1` once. Still failing: report and skip to B6.
- Run long steps in the background and poll the log, so a terminal timeout does not kill the stream.
- `results/x8_fetch_report.md` must show MD5 ok and 0 missing frames for every video. Missing frames are
  allowed only if the archive truly lacks them: list them in the report, do not work around them.

### B3. Detector environment

```
conda env create -f ../environment_x8.yml
conda run -n adenoma-x8 python -c "import torch, ultralytics; print(torch.__version__, torch.cuda.is_available(), ultralytics.__version__)"
```
If CUDA is not available with the cu124 wheel, try the cu121 wheel of the same torch version. If CUDA is
still not available, continue on the CPU (several hours) and say so in the report. Save
`pip freeze` of the env to `results/checks/env_x8.txt`.

### B4. Run the nine detectors (about 1 hour on a laptop GPU)

```
conda run -n adenoma-x8 python x8_detect.py
```
On a GPU out-of-memory error use `--batch 8`, then `--batch 4`. The script skips finished
checkpoint-video pairs, so a rerun continues. `results/x8_detect_report.md` lists every pair.
If a checkpoint cannot be downloaded from HuggingFace after 3 tries, continue without it and report it.

### B5. Analysis and checks

```
conda run -n adenoma-firstview python x8_analysis.py
conda run -n adenoma-firstview python x8_overlay_check.py --model rtdetr_s0
conda run -n adenoma-firstview python x8_overlay_check.py --model yolov8_s0
```
Checks (save scripts and outputs in `results/checks/v4_*`, list each with PASS or FAIL):
1. **Box alignment.** Open several `results/checks/x8_overlay_*.png`. The green ground-truth box must sit on
   the polyp in the frame. A green box that is shifted, scaled or off the polyp means the coordinate
   mapping is wrong: find and fix the bug, rerun B5, and log the fix in `docs/protocol_changes.md`.
2. **Annotation reference equals the main analysis.** In `results/x8_lesion_level.csv`, rows with
   `model == "annotation"` and `mode == "matched"`: for every lesion, `r1_fv_detected` equals 1 minus
   `loss_r1_g02` in `results/lesion_level_results.csv` (difference below 1e-9), and `r1_within1` equals
   `ret_w1_r1` (difference below 0.002). Same at 2, 5 and 10 frames/s. Every `n_unusable` is 0. The mean
   `loss_r1_g02` of the 11 adenomas is 3.3%.
3. **Detectors behave as published.** Matched threshold, every frame: report the share of adenomas
   detected within 1, 3 and 5 s and the median time to first detection for each architecture. Most
   adenomas should be detected within a few seconds. If almost none are detected by any checkpoint, the
   pipeline is broken (check letterboxing, color order, coordinates) rather than the detectors.
4. **Reproducible.** Run `x8_analysis.py` a second time. `results/x8_results.json` and
   `results/x8_lesion_level.csv` must be identical.
5. Look at `figures/Figure3.png`. Fix only layout problems in `figure3()` of `src/x8_analysis.py`.

### B6. Report

Write `results/REPORT_v4.md` (Part A only, if Part B was not asked for):
- Part A: the PASS/FAIL list, layout fixes, anything odd.
- Part B: data streamed (GB, hours), frames kept, MD5 status, device and versions, minutes per detector,
  the full `results/x8_summary.md`, the PASS/FAIL list of B5, and any deviation from this task.
- Do not interpret the X8 results beyond the numbers. Do not change thresholds, windows, lesion sets or
  any other X8 setting after seeing the results.

Update the Status section of `README.md`. Do not commit or push. Stop when the report is written.
