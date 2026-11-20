# Exploratory analyses added after the first results

Written on 16 November 2026, after the primary results were seen and before any of these
analyses was run on the real data. They are labeled exploratory in the paper. The primary
protocol (`docs/protocol.md`) and its outputs stay unchanged and stay primary.

## Why they were added

The first run confirmed that adenoma first views are short (median 1.87 s, 24% under 1 s) and
that 1 to 2 frames/s sampling loses some of them (11.8% and 4.4%). It weakened two parts of the
planned story. The first view itself is rarely broken (44 of 55 are one unbroken run), and the
duration-only formula predicts the loss almost exactly. These analyses test where the clinical
meaning lies: when in the procedure the first view happens, how visible it is, what follows it,
which sampling rate is safe, and what the loss means per patient.

## Definitions (fixed before running)

All use the primary view rule (gaps of at most 0.2 s joined, bridged frames stay unannotated).

**X1 Procedure phase.** Public frame-level labels for the same 60 recordings (Figshare 26472913,
v1, CC BY 4.0). Each frame is outside, insertion, a withdrawal segment (cecum, ileum, ascending,
transverse, descending, sigmoid, rectum) or unknown (n.a., uncertain, missing). Phase of a view =
label of its first frame, or the most common known label among its frames if the first frame is
unknown. First withdrawal view = first view formed from annotated frames labeled as a withdrawal
segment. Outcomes: share of lesions first seen during insertion, minutes from first view to first
withdrawal view, duration and loss of the first withdrawal view.

**X2 After the first view.** Time until seen again = unannotated time between the end of the first
view and the start of the second. Time until a view of 2 s or longer = start of the first view
lasting at least 2 s, measured from the first annotated frame (0 if the first view lasts 2 s).
Time until the last annotated frame = from the first annotated frame to the last one, which marks
removal because annotation ran backward from resection.

**X3 Visibility on screen.** From the box coordinates in the annotation files: box area as a share
of the image and box-centre distance from the image centre (0 centre, 1 corner). Duplicate boxes in
one frame keep the larger. Reported at the first annotated frame and as the median over the longest
view. Sensitivity: the first view starts at the first annotated frame whose box covers at least 1% of
the image (also 0.5% and 2%) and then keeps every annotated frame under the primary gap rule. Outcomes
are its delay, duration and loss at 1, 2, 5 and 10 frames/s. (Version 3 definition. Version 2 kept only
frames above the threshold, which split continuous views wherever the box size dipped below it; see
`docs/protocol_changes.md`.)

**X4 Rate sweep.** Loss of the first view at 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 6, 8, 10 and 15
frames/s, exact, for adenomas, hyperplastic polyps and the first withdrawal view of adenomas.
Lowest tested rate with mean adenoma loss at or below 1% and 5%.

**X5 Per procedure.** For each recording with at least one adenoma, the probability that at least
one adenoma loses its first view, with one sampling clock shared by all lesions in the recording
(4,000 evenly spaced phases). Mean over recordings at 1, 2, 5 and 10 frames/s. Same for first
withdrawal views.

**X6 Distal colon only.** Adenoma minus hyperplastic difference in the share of first views under
1 s, in median duration and in loss at 1 frame/s, because 50 of 54 hyperplastic polyps are distal.

## Statistics

Same as primary: 2,000 bootstrap resamples of whole recordings, stratified by clinical study,
seed 20261116, percentile 95% intervals. Descriptive only, no p-values.

**X7 Delay to the first chance of seeing the lesion (added 16 November 2026, after review).** For each
lesion and 2,000 evenly spaced clock phases, the time from the first annotated frame to the first
annotated frame that sampling keeps, in any view. Pooled over lesions with equal weight: median, 90th,
95th and 99th percentile, maximum, share above 1 and 3 s, and the median when the first view itself is
lost. 1, 2, 5 and 10 frames/s. Same stratified recording bootstrap and seed. `src/analysis_delay.py`.

**X8 Real detectors (added 17 November 2026, written before any detector output was seen).** Question:
does periodic sampling also delay the first detection made by a trained polyp detector? Models: the nine
REAL-Colon detectors released with TRUE-Colon (YOLOv8-M, YOLOv11-M, RT-DETR; training seeds 0, 42, 123;
HuggingFace owner sdoerrich97). They were trained on videos 1 to 10 of each study and tuned on videos 11
and 12, so only videos 13 to 15 are used (held out). Lesions: every lesion in those videos that hold an
adenoma or hyperplastic polyp (six videos). Primary group: the adenomas (11). Secondary: all lesions in
the six videos. Frames: each lesion's annotated frames up to 60 s after its first annotated frame,
letterboxed to 640 x 640 exactly as in TRUE-Colon training. Inference: NMS IoU 0.5, at most 100 boxes,
full precision. A frame counts as detected when a box at or above the threshold overlaps the lesion's
box (IoU > 0, the TRUE-Colon rule). Operating points: the published matched thresholds (YOLOv8 0.06,
YOLOv11 0.05, RT-DETR 0.30) as primary, the published fixed threshold 0.20 as sensitivity. Outcomes at
every frame and at 1, 2, 5 and 10 frames/s (2,000 evenly spaced phases, exact geometry for the first
view): detection during the first view (gap rule 0.2 s), first detection within 1, 3 and 5 s of the
first annotated frame, median time to first detection, no detection within 60 s, and the added delay
over every frame. Primary contrast: 1 frame/s minus every frame, for detection within 1 s and for
detection during the first view, averaged over the nine checkpoints, with 2,000 bootstrap resamples of
recordings (seed 20261116). The annotation itself, used as a perfect detector, repeats the main
analysis on the same lesions as a reference. Descriptive only: 11 adenomas in 6 recordings. Code:
`src/x8_fetch_frames.py`, `src/x8_detect.py`, `src/x8_analysis.py`, settings in `src/x8_config.py`.
