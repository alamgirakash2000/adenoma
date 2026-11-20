# Experiment plan, version 2

Version 1 ran on 16 November 2026 (`results/REPORT.md`). Version 2 keeps every primary result
and adds exploratory analyses that test where the clinical meaning lies. The Word draft is
written after this run.

## What the first run showed

- Adenoma first views are short: median 1.87 s, 13 of 55 (23.6%) under 1 s, 30 of 55 (54.5%) under 2 s.
- Sampling loses the first view of 11.8% of adenomas at 1 frame/s, 4.4% at 2, 0.3% at 5, 0% at 10.
  No adenoma is ever lost from the whole recording.
- The first view is almost always one unbroken run (80%). The breaks come afterward: a median of
  12 separate views per adenoma, and the longest view starts about 24 s after the first.
- Because first views are unbroken, the simple prediction 1 − rate × duration matches the exact
  loss (11.7% versus 11.8% at 1 frame/s).
- Adenomas and hyperplastic polyps do not differ, but the groups are uneven by study and colon site.

## The story for the paper

An adenoma's first view is brief, and the adenoma then comes and goes many times. Periodic sampling
at 1 to 2 frames per second removes that first view for a real share of adenomas and procedures, but
never the adenoma itself. About 4 to 5 frames per second keeps about 99%. First-view duration alone
predicts the loss, which gives investigators a simple rule for choosing a sampling rate.

## Experiments

Primary, unchanged (`docs/protocol.md`): E0 audit, E1 first-view profile, E2 sampling loss at
1, 2, 5, 10 frames/s, E3 sensitivity, E4 subgroups.

Exploratory, new (`docs/protocol_extra.md`, code `src/analysis_extra.py`):
- **X1 Procedure phase at the first view.** Public frame labels (insertion, withdrawal segments).
  Share of adenomas first seen during insertion, minutes until the first withdrawal view, and the
  loss analysis repeated on the first withdrawal view. Some detection systems run only during
  withdrawal, so this links the result to practice.
- **X2 After the first view.** Time until the adenoma is seen again, until a view of 2 s or longer,
  and until removal.
- **X3 Visibility on screen.** Box size and position at the first frame versus the longest view.
  Sensitivity analysis counting the first view only once the box covers 1% of the screen. This tests
  the main limitation: annotators traced each lesion backward knowing it was there.
- **X4 Rate sweep** from 0.5 to 15 frames/s and the lowest rate that keeps 99% of first views.
- **X5 Per procedure.** Share of procedures in which at least one adenoma loses its first view,
  with one sampling clock per recording.
- **X6 Distal colon only.** Adenoma versus hyperplastic polyp where both groups are present.

Dropped from the main text: the delay outcome (it mostly reflects the sampling interval itself),
bootstrap "intervals" for counts, and any emphasis on the size subgroup (11 adenomas).

**X8 Real detectors (version 4).** The nine REAL-Colon detectors released with TRUE-Colon run on the
held-out test videos (13 to 15). Does periodic sampling delay their first detection of an adenoma, and do
their patchy hits make the loss larger than the annotation alone shows? Definition in
`docs/protocol_extra.md`. Output: `results/x8_summary.md` and Figure 3.

## Figures (2, multi-panel)

Times New Roman in every label, the same font as the manuscript. 6.4 in wide, 600 dpi PNG plus PDF.
Bold panel labels (a), (b), (c), (d). Plain chart types for clinical readers. Colors pass a
color-vision check and every series also differs by fill, line or marker.

**Figure 1. How adenomas first appear.**
(a) One row per adenoma: the first view, the later views and the start of the longest view in the
first 30 s. (b) First-view duration in bins, adenoma versus hyperplastic polyp. (c) Procedure phase
at the first view, insertion versus withdrawal. (d) Adenoma box size on screen at the first frame
and during the longest view.

**Figure 2. What frame sampling does to the first view.**
(a) First views lost across sampling rates from 0.5 to 15 frames/s, with 95% CI band, for adenomas,
the first withdrawal view and hyperplastic polyps. (b) Each adenoma's chance of losing its first view
against first-view duration, on the line 1 − rate × duration, at 1 and 2 frames/s. (c) Share of
procedures losing the first view of at least one adenoma, at 1, 2, 5 and 10 frames/s.

The journal's image guide wants panel letters left off submitted image files, with each panel in its
own file. Composite figures are for drafting and review. The split happens at submission.

## Tables (2)

**Table 1. Characteristics of adenomas and hyperplastic polyps and how they first appear.**
Recordings, size, site, study. First view: duration, under 1 s and 2 s, phase at first view, box size
at the first frame. After the first view: separate views, time until seen again, until a 2-s view,
until the longest view, until removal, box size during the longest view.

**Table 2. Loss of the first view of adenomas under periodic frame sampling** (1, 2, 5, 10 frames/s).
Loss with 95% CI, the duration-only prediction, adenomas with any loss and with loss in at least half
of alignments, frame kept within 1 s and 3 s, per-procedure loss. Other definitions: first withdrawal
view, first view counted from a 1% box, three gap rules. Robustness: recording weighting,
leave-one-study-out. Comparison: hyperplastic polyps.

## Outputs after the run

| File | Content |
|---|---|
| `results/REPORT_v2.md` | Plain summary of all findings, written by Claude Code |
| `results/extra_summary.md`, `extra_results.json` | Exploratory numbers with 95% CIs |
| `results/extra_lesion_level.csv`, `extra_recording_level.csv` | One row per lesion, per recording |
| `results/results.json`, `lesion_level_results.csv` | Primary numbers (unchanged definitions) |
| `results/tables.docx`, `table1.csv`, `table2.csv` | Tables 1 and 2 |
| `figures/Figure1.png/.pdf/.tif`, `figures/Figure2.png/.pdf/.tif` | Figures 1 and 2 |
| `figures/Figure3.png/.pdf/.tif`, `results/x8_summary.md` | X8, real detectors |

## Next steps

1. Claude Code runs `CLAUDE_CODE_TASK.md` (version 2).
2. Claude writes the Word draft from the results.
3. Review and revise.
4. Journal formatting last.
