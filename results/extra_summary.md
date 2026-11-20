# Exploratory results (median / Q1 / Q3, or mean % with 95% CI)

Phase files missing for: none

## X1 Procedure phase at first view (adenoma)
- insertion 7, withdrawal 48, outside 0, unknown 0, no labels 0
- share first seen during insertion: 12.7 (3.9 to 22.4)
- insertion-first: minutes until first withdrawal view 6.33 / 0.83 / 15.27
- first withdrawal view duration, s: 1.99 / 1.04 / 4.81; under 1 s 21.2 (11.5 to 32.2)
- first withdrawal view lost at 1/2/5/10 fps: 9.9 (5.1 to 15.4) / 3.4 (0.8 to 6.5) / 0.0 (0.0 to 0.0) / 0.0 (0.0 to 0.0)
- hyperplastic share first seen during insertion: 20.4 (7.1 to 35.4)

## X2 After the first view (adenoma)
- time until seen again, s: 1.23 / 0.60 / 2.15
- time until a view of at least 2 s, s: 1.43 / 0.00 / 4.06
- time until last annotated frame, min: 2.10 / 1.30 / 3.64
- separate views: 12 / 8 / 24

## X3 Box size and position (adenoma)
- box area at first frame, % of image: 0.40 / 0.21 / 0.86
- box area during longest view, %: 3.35 / 2.14 / 8.24
- first frame smaller than longest view: 96.4 (91.1 to 100.0)
- centre distance first frame / longest view: 0.74 / 0.61 / 0.78 | 0.32 / 0.23 / 0.41
- box >= 0.5%: reached 55, delay s 0.03 / 0.00 / 0.11, first view s 1.84, lost 1 fps 12.8 (7.4 to 18.3), 2 fps 4.7 (1.8 to 7.9)
- box >= 1%: reached 55, delay s 0.10 / 0.04 / 0.65, first view s 2.44, lost 1 fps 15.6 (9.0 to 22.4), 2 fps 7.0 (2.8 to 11.3)
- box >= 2%: reached 55, delay s 1.70 / 0.11 / 6.06, first view s 3.56, lost 1 fps 9.4 (3.5 to 15.9), 2 fps 4.8 (0.9 to 10.0)

## X4 Loss across rates (adenoma first view)
- 0.5 fps: 26.0 (19.2 to 34.1)   hyperplastic 26.1 (18.5 to 33.5)
- 0.75 fps: 17.0 (11.0 to 23.9)   hyperplastic 18.2 (12.1 to 23.9)
- 1 fps: 11.8 (6.4 to 18.0)   hyperplastic 13.1 (7.8 to 18.3)
- 1.5 fps: 6.9 (2.9 to 11.6)   hyperplastic 7.9 (3.4 to 12.3)
- 2 fps: 4.4 (1.3 to 8.1)   hyperplastic 5.7 (1.6 to 9.9)
- 3 fps: 2.2 (0.3 to 4.6)   hyperplastic 4.0 (0.0 to 7.9)
- 4 fps: 1.0 (0.0 to 2.4)   hyperplastic 3.5 (0.0 to 6.9)
- 5 fps: 0.3 (0.0 to 1.0)   hyperplastic 3.0 (0.0 to 5.8)
- 6 fps: 0.4 (0.0 to 1.2)   hyperplastic 2.4 (0.0 to 4.8)
- 8 fps: 0.4 (0.0 to 1.2)   hyperplastic 1.4 (0.0 to 3.0)
- 10 fps: 0.0 (0.0 to 0.0)   hyperplastic 0.7 (0.0 to 1.6)
- 15 fps: 0.0 (0.0 to 0.0)   hyperplastic 0.0 (0.0 to 0.0)
- lowest rate with mean loss <= 1%: 4 fps; <= 5%: 2 fps

## X5 Per procedure (recordings with adenomas, shared clock)
- recordings: 36
- 1 fps: first view of >= 1 adenoma lost 17.9 (10.0 to 26.5); withdrawal view 14.7 (7.7 to 22.7)
- 2 fps: first view of >= 1 adenoma lost 6.7 (1.9 to 12.5); withdrawal view 5.0 (1.1 to 9.8)
- 5 fps: first view of >= 1 adenoma lost 0.5 (0.0 to 1.5); withdrawal view 0.0 (0.0 to 0.0)
- 10 fps: first view of >= 1 adenoma lost 0.0 (0.0 to 0.0); withdrawal view 0.0 (0.0 to 0.0)

## X6 Distal colon only, adenoma minus hyperplastic
- n 19 vs 50; share under 1 s difference 3.6 (-22.0 to 31.1); loss at 1 fps difference 1.2 (-9.9 to 14.8); median duration difference s -0.97 (-2.92 to 1.23)

Bootstrap stratified by study: True. Run time 38 s.
