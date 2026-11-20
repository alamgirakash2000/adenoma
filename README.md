# First appearances of colorectal adenomas (REAL-Colon)

Original Article project for the Journal of Digestive Endoscopy (changed from
The Southwest Journal of Medicine on 17 Nov 2026): how long adenomas are visible
when they first appear in full-length colonoscopy videos, and how often periodic
frame sampling removes that first appearance. Secondary analysis of the public
REAL-Colon dataset.

## Status

- Version 1 run done (16 Nov 2026): primary results in `results/REPORT.md`.
- Version 2 run done (16 Nov 2026): exploratory analyses X1 to X6
  (`docs/protocol_extra.md`), `figures/Figure1` and `figures/Figure2`, and
  revised `results/tables.docx`. Summary, story check and verification are in
  `results/REPORT_v2.md`. Primary results are unchanged (byte-identical). All
  checks pass.
- Key v2 numbers:
  - Adenoma first views are small and at the screen edge: box 0.40% of the
    screen versus 3.35% during the longest view.
  - The adenoma is seen again after a median 1.2 s.
  - 12.7% of adenomas are first seen during insertion.
  - At 1 frame/s, 17.9% of procedures lose the first view of at least one
    adenoma.
  - Mean adenoma loss is at or below 1% from 4 frames/s (0.3% at 5).
  - Counting the first view only once the box covers 1% of the screen raises the
    loss at 1 frame/s to 37.6%.
- One pre-analysis fix: the phase CSVs number frames from 1
  (`docs/protocol_changes.md`).
- Version 3 run done (19 Nov 2026, Part A of task v4): onset-based box-size
  sensitivity, delay analysis X7, revised figures (CMYK TIFF, 8 pt serif, 10 pt
  bold panel letters) and tables. All checks pass and no layout fixes were
  needed. See `results/REPORT_v4.md`.
  - Primary results are byte-identical.
  - With the 1% onset, 15.6% of adenoma first views are lost at 1 frame/s (7.0%
    at 2).
  - X7 at 1 frame/s: 95th-percentile delay 2.64 s; median delay when the first
    view is lost 2.27 s.
- Version 4 Part B (X8, real detectors): not run yet, because it runs only when
  asked for (for example "run the task with X8"). `x8_fetch_frames.py`,
  `x8_detect.py` and `x8_overlay_check.py` are not in `src/` yet.

## Start here

| File                           | Read it for                                                  |
| ------------------------------ | ------------------------------------------------------------ |
| `EXPERIMENT_PLAN.md`           | The experiments, the 2 figures and the 2 tables              |
| `CLAUDE_CODE_TASK.md`          | Instructions for Claude Code                                 |
| `docs/protocol.md`             | Frozen primary definitions                                   |
| `docs/protocol_extra.md`       | Exploratory analyses added after the first results           |
| `docs/novelty_check.md`        | Closest prior work and claims to avoid                       |
| `docs/journal_requirements.md` | Journal of Digestive Endoscopy limits, file and figure rules |
| `docs/preview_synthetic/`      | Figure style preview from SYNTHETIC data, not results        |

## Run

```
conda env create -f environment.yml
conda run -n adenoma-firstview python run_all.py             # real data
conda run -n adenoma-firstview python run_all.py --synthetic # dry run, not results
```

## Code

| File                                            | Role                                                                                             |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `src/config.py`                                 | All settings in one place                                                                        |
| `src/core.py`                                   | Episode rule and exact sampling-loss math                                                        |
| `src/download_data.py`                          | Figshare download with MD5 checks (annotations and CSVs only)                                    |
| `src/extract_annotations.py`                    | Per-lesion frame lists from the XML archives                                                     |
| `src/audit.py`                                  | Joins, frame ranges, missing files, exclusions                                                   |
| `src/analysis.py`                               | Primary analysis: lesion-level outcomes, bootstrap by recording, sensitivity analyses            |
| `src/analysis_extra.py`                         | Exploratory analyses X1 to X6 (phase, after the first view, box size, rate sweep, per procedure) |
| `src/analysis_delay.py`                         | X7: delay from first appearance to the first kept annotated frame                                |
| `src/make_figures.py`, `src/make_tables.py`     | Multi-panel Figures 1 and 2, Tables 1 and 2                                                      |
| `src/x8_config.py`                              | X8 settings: test split, checkpoints, thresholds, letterbox                                      |
| `src/x8_fetch_frames.py`                        | X8: streams frame archives of the test videos, keeps only the planned frames                     |
| `src/x8_detect.py`                              | X8: runs the nine released detectors (conda env `adenoma-x8`, `environment_x8.yml`)              |
| `src/x8_analysis.py`, `src/x8_overlay_check.py` | X8: detection timing and Figure 3; box alignment check                                           |
| `tests/`                                        | Unit tests on constructed examples, synthetic data generator                                     |

Created at run time: `data/raw/` (untouched downloads), `data/derived/`,
`results/`, `figures/`, `data/x8_weights/` (detector checkpoints, AGPL-3.0, not
for redistribution).

## Data

REAL-Colon version 2 (Biffi et al., Sci Data 2024; doi
10.25452/figshare.plus.22202866.v2), CC BY 4.0.
