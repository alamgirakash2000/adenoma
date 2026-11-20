# Novelty check (16 November 2026)

Summary of the literature search done before the analysis. Search results cannot prove
that no equivalent study exists. Repeat a quick search before submission.

## Verdict

No published study was found that estimates, for histologically confirmed adenomas in
real full-length colonoscopy videos, the probability that periodic frame sampling drops
every frame of the first appearance, or that reports the adenoma-specific length of the
first appearance. Confidence: moderate. The paper is framed as a descriptive study of
first appearances with frame sampling as the applied analysis, because the sampling
question alone is partly predicted by the formula max(0, 1 − r·d).

## Closest work and overlap

| Work | What it measures | Overlap | How the paper treats it |
|---|---|---|---|
| Biffi et al., Sci Data 2024 (REAL-Colon) | Dataset. Appearance time and fragmentation for all 132 lesions together (1-s gap rule), detector accuracy in first 1 s and 3 s | Medium to high on description, none on sampling | Ref 7. We add adenoma-specific first view, hyperplastic comparison and sampling loss |
| Marchese Aizenman et al., Front Oncol 2024 | Per-polyp recall of detectors within 3 s of appearance on REAL-Colon | Medium (detector, not input) | Ref 8. Our outcome sits upstream of any detector |
| Parolari et al., ISBI 2025 | Tracklet re-identification for polyp counting on REAL-Colon | Low | Ref 9 |
| Gussman-Toh et al., ISBI 2026 | Detection delay using tracklets | Possibly medium, full text not read | Not cited. Read before submission if accessible |
| Doerrich et al., TRUE-Colon, arXiv 2026 | Detector latency and persistence, REAL-Colon, SUN, PICCOLO | Medium (latency) | Not cited (preprint). Cite if published by submission |
| Gao, arXiv:2610.31228 | Segmentation accuracy under frame skipping | Low (model accuracy, not lesion loss) | Not cited |
| Livovsky et al., GIE 2021 (DEEP2) | Sensitivity 84.9% for polyps in view under 2 s | Clinical motivation | Ref 5 |
| Brand et al., Digestion 2022 | Frame-by-frame CADe analysis, short activations | Clinical motivation | Ref 6 |

## Claims the paper must avoid

- "First study" or "novel". Use "to our knowledge, not previously reported for adenomas" only if needed.
- Any claim that live detection systems miss adenomas because of frame rate.
- Equating annotated visibility with recognizability or detection.
- Population miss rates or clinical benefit.
- Size or site effects as inferences.
- External validation. No public dataset allows it.

## Other public datasets checked

SUN, LDPolypVideo, PolypGen, CVC-ClinicVideoDB, ASU-Mayo, KUMC, PICCOLO, COLON.
None combines full procedures, per-lesion identity across the procedure and histology.
