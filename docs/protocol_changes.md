# Protocol changes

Record every change to the frozen protocol here: date, what changed, why, and whether outcomes had been seen.

## 2026-11-16: site spelling "trasnverse" mapped to proximal

- What: added the key `"trasnv"` to `PROXIMAL_KEYS` in `src/config.py`.
- Why: `lesion_info.csv` spells one lesion site "trasnverse", a misspelling of transverse colon.
  The original keys did not match it, so that lesion would have been region "unknown". The transverse
  colon is proximal under the protocol (cecum to transverse colon), so this is an anatomy-only fix
  allowed by `CLAUDE_CODE_TASK.md`.
- Outcomes seen: no. Made during the first real run, before the audit step and before any outcome
  was computed. Found by reading the `site` column of `lesion_info.csv`.
- Effect: region only (Table 1 site rows and the E4 proximal/distal subgroup). No primary or secondary outcome uses region.

## 2026-11-16: frame numbers written as floats in recording 001-012

- What: the frame-number regular expressions in `src/extract_annotations.py` (`NUM_RE` for the XML
  member name and `FILE_NUM_RE` for the `<filename>` tag) now accept an optional `.0` suffix:
  `(\d+)(?:\.0+)?\.xml$` and `(\d+)(?:\.0+)?\.(jpg|jpeg|png)$`. Extraction was rerun with `--force`.
- Why: in recording 001-012 (the only 60 fps recording) every file is named like
  `001-012_40104.0.xml` with `<filename>001-012_40104.0.jpg</filename>`. The old pattern read the
  trailing `0` as the frame number, so all 42,420 files mapped to frame 0 and the audit wrongly
  labeled the recording "annotated frames only" with 42,419 duplicate files. The other 59 recordings
  use integer names (for example `001-001_24369.xml`) and are parsed the same way as before.
- Outcomes seen: no. Found from the audit counts of the first real run; the fix was made before any
  results file was opened.
- Effect: none on any outcome. Recording 001-012 has no lesions in `lesion_info.csv` and no boxes.
  After the rerun, `data/derived/lesions.json` is byte-identical, every lesion-level value is identical
  (max absolute difference 0) and all formatted results are identical. The audit now reports all 60
  recordings in "all frames" mode with no duplicates.

## 2026-11-16 (version 2): phase-label frame numbering is 1-based

- What: `load_phase` in `src/analysis_extra.py` now detects the frame-number base of each phase CSV
  and maps phase frame k to 0-based frame k − 1 when the file runs from 1 to `num_frames`
  (`phase_index_base` is recorded per recording in `results/extra_results.json`).
- Why: all phase CSVs (Figshare 26472913) name frames `SSS-VVV_1.jpg` … `SSS-VVV_<num_frames>.jpg`,
  one row per frame, while the REAL-Colon annotation files and `lesions.json` number frames from 0
  (`SSS-VVV_0.xml` … `num_frames − 1`). The original code subtracted the annotation base (0), which
  would have shifted every phase label by one frame, left frame 0 unlabeled and dropped the last label.
- Outcomes seen: no. Found by printing the first lines of the phase files during the version 2 download,
  before the exploratory step ran.
- Effect: the phase label of each frame moves by one frame (0.03 to 0.04 s). X1 only.

## 2026-11-16 (version 3): box-size sensitivity starts at an onset, it does not filter frames

- What: in `src/analysis_extra.py`, the X3 box-size sensitivity now starts the first view at the first
  annotated frame whose box covers at least the threshold (0.5%, 1%, 2% of the image) and then keeps all
  annotated frames, joined by the primary 0.2 s gap rule. Version 2 dropped every frame below the
  threshold before forming views.
- Why: the version 2 report showed that box size hovers around the threshold, so dropping frames cut
  continuous views into fragments (9 adenomas got a first view under 0.2 s, 3 a single frame). That
  measured threshold flicker, not visibility. The question the sensitivity asks is "what if the lesion
  only counts as visible once it is large enough", which is an onset, not a frame filter.
- Outcomes seen: yes. This change was made after the version 2 results, because of an artifact found in
  them. It is labeled as a sensitivity analysis in the paper. Primary outcomes are unaffected.
- Effect: only the `conspic_*` entries change. Adenoma loss at 1/2/5/10 frames/s with the 1% onset is
  15.6% (9.0 to 22.4) / 7.0% (2.8 to 11.3) / 1.2% (0.0 to 3.2) / 0.0%, against 37.6 / 25.9 / 12.5 / 5.5 in
  version 2. Figure 1(c) now shows box size at the first frame and during the longest view, and
  Figure 1(d) the distance from the screen centre. The procedure-phase panel was removed (insertion is
  12.7% of adenomas and is reported in the text).

## 2026-11-16 (version 3b): delay analysis X7 and Table 2 additions, after an external review

- What: new `src/analysis_delay.py` (X7, definition in `docs/protocol_extra.md`), added to `run_all.py`
  after the exploratory step. Table 2 gains two delay rows and the 0.5% and 2% box-threshold rows, and its
  note explains the 52 adenomas with a view during withdrawal. Table 2 no longer shows "first view lost in
  at least half of clock alignments" or "kept within 1 s".
- Why: a review asked what the loss means in seconds and asked for all box thresholds to be reported.
- Outcomes seen: yes. Exploratory and labeled so. Primary outcomes are unchanged.
- Check: the share of delays above 1 s and 3 s at 1 frame/s (11.1% and 3.6%) equals the primary
  results (`ad_pdelay1_r1` and 1 minus `ad_ret_w3_r1`).

## 2026-11-17 (version 4): real-detector experiment X8 and journal figure files

- What: new X8 (definition in `docs/protocol_extra.md`) with three new scripts and their own settings file
  `src/x8_config.py`. `src/config.py` is not changed. Figures are also saved as uncompressed CMYK TIFF
  for the Journal of Digestive Endoscopy, and panel letters are capitals.
- Why: a review asked whether the loss of annotated first views matters for a real detector. The target
  journal changed to the Journal of Digestive Endoscopy, which asks for separate uncompressed TIFF files.
- Outcomes seen: the annotation results, yes. Detector outputs, no. X8 was fully specified and its code
  tested on synthetic data before any frame was downloaded.
- Effect on earlier results: none. X8 reads `data/derived/lesions.json` and writes only new files.

## 2026-11-19 (version 4, figures): journal art rules

- What: `src/make_figures.py` and Figure 3 in `src/x8_analysis.py` now use one 8 pt serif text size with
  10 pt bold panel letters, black axes and ticks, and lines of at least 1 pt, as the Journal of Digestive
  Endoscopy art guidelines ask. The data and every plotted value are unchanged.
- Outcomes seen: yes, but the change is to style only.
- 2026-11-19: the TIFF files are now rendered at 400 dpi (still above the 300 dpi minimum) because the
  submission system accepts at most 30 MB per file. Figure1.tif is 25.4 MB and Figure2.tif 21.3 MB.
