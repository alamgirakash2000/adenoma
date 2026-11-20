# REPORT v4: Part A (version 3) only

Run on 19 November 2026. The prompt ("Run CLAUDE_CODE_TASK.md") did not ask for X8, so **Part B (X8, real
detectors) was not run**: no frame archive was streamed, no detector environment was built, and no X8 output
exists. Part A ran in full. Checks are in `results/checks/v3_*`.

## A1. Run

- `results/extra_results.json` was copied to `results/checks/extra_results_v2.json` first.
- `analysis_extra.py`, `analysis_delay.py`, `make_figures.py` and `make_tables.py` ran without error from `src/`.
- **Tests: 19 of 19 pass** (`results/checks/v3_pytest_output.txt`), including the 8 synthetic X8 tests.

## A2. Verification (`results/checks/v3_check_a2.py`, output `v3_check_a2_output.txt`)

| # | Check | Result |
|---|---|---|
| 1 | `extra_results.json` versus v2: only box-onset keys differ (36 raw and 36 CI keys, all `ad_/hp_a5_`, `a10_`, `a20_`; these come from the `conspic_*` lesion columns). Phase files, settings and stratification are unchanged. No key was added or removed. | PASS |
| 2 | `results/results.json` byte-identical | PASS |
| 2 | `data/derived/lesions.json` byte-identical | PASS |
| 3 | 1% onset, first view lost: 15.6 (9.0 to 22.4) at 1 /s; 7.0 (2.8 to 11.3) at 2; 1.2 (0.0 to 3.2) at 5; 0.0 at 10 | PASS (all 4) |
| 3 | 0.5% onset: 12.8 at 1 /s, 4.7 at 2. 2% onset: 9.4 at 1 /s, 4.8 at 2 | PASS (all 4) |
| 3 | Delay to the 1% onset: median 0.10 s (IQR 0.04 to 0.65). First view under the 1% onset: median 2.44 s | PASS (both) |
| 3 | X7 adenomas at 1 /s: p95 2.64 (1.48 to 3.92); median when the first view is lost 2.27 (1.70 to 3.24); maximum 14.80 s; above 1 s 11.1%; above 3 s 3.6% | PASS (all 5) |
| 3 | X7 at 2 /s: p95 0.48 s, median when lost 1.43 s. At 5 /s: median when lost 1.30 s | PASS (all 3) |
| 4 | `Figure1.tif`: CMYK, 600 dpi, compression raw, 3840 × 3720 px (6.40 × 6.20 in) | PASS |
| 4 | `Figure2.tif`: CMYK, 600 dpi, compression raw, 3840 × 3120 px (6.40 × 5.20 in) | PASS |
| 4 | PDFs: Times New Roman only. Every text size is 8 pt, except the panel letters (A–D, A–C), which are 10 pt bold | PASS |
| 4 | PDFs: nothing is stroked with a line thinner than 1 pt. Widths used: 1.0 to 1.8 pt. Width 0 is set only before fill-only shapes such as backgrounds, legend patches and the Figure 1A timeline bars | PASS |
| 5 | Figures and tables inspected. No overlapping text, no legend over data, no cut label. Both tables fit their pages (Word render, 2 pages) | PASS, no fix needed |

**How check 4 was done.** pdfplumber was asked for and was used. It reported two false failures, so the decisive
check reads the PDF operators directly. Both pdfplumber views are kept in the output.
- **Text size.** pdfplumber reports a per-character size taken from the glyph box, which is wrong for rotated text. All
  y-axis labels came out as 2 to 6.7 pt. The `Tf` operators show only 8 pt and 10 pt; the 10-pt runs are exactly
  the bold panel letters.
- **Line width.** pdfplumber does not carry the line width into Form XObjects. The 220 (Figure 1) and 76 (Figure 2)
  scatter and line markers therefore showed width 0. In the content stream, `1 w` is set before every marker `Do`.

## Layout fixes

None. The figures and tables needed no change.

## Changes and choices

- **Part B not run**, because the prompt did not ask for X8. `src/x8_fetch_frames.py`, `src/x8_detect.py` and
  `src/x8_overlay_check.py` are not in `src/` at the moment; only `x8_analysis.py` and `x8_config.py` are. A later X8 run will need them.
- **pdfplumber 0.11.10** was installed with pip into the `adenoma-firstview` env for check 4, with its dependencies
  pdfminer.six, pypdfium2, cryptography, cffi and pycparser. It is not used by the pipeline. `requirements.txt` is unchanged.
- No source file, setting or definition was changed. Conda was called by its full path.

## Anything odd

- **The box-onset sensitivity is not monotone in the threshold.** Loss at 1 frame/s is 12.8% (0.5%), 15.6% (1%) and
  9.4% (2%). At 5 and 10 frames/s the 2% onset loses more than the 1% onset: 1.7 against 1.2 at 5 frames/s, and 0.4 against 0.0 at 10.
  A higher threshold starts the first view later. That view is longer overall (median 3.56 s at 2%) but can still be short for single lesions.
  The rule is now an onset rule, so the version 2 figure of 37.6% at 1 frame/s (a fragmenting rule) no longer applies.
  `REPORT_v2.md` describes the old rule.
- **X7 "median delay when the first view is lost" at 5 frames/s** has a degenerate CI (1.30 to 1.30), because one
  adenoma carries it. For hyperplastic polyps at 10 frames/s it rests on very few phases.
- **Figure 1 no longer has the procedure-phase panel.** Phase now appears only in Table 1 ("First seen during insertion").
  The version 1 files `figures/fig1_first_view.*` and `fig2_sampling_loss.*` are still in `figures/`.
- **Table 2 omits the 1-s window and the "lost in at least half of alignments" rows,** as logged in
  `docs/protocol_changes.md` (version 3b).
