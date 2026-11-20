# Annotation audit

- Recordings in video_info.csv: 60
- Lesions in lesion_info.csv: 132
- Histology classes: {'AD': 55, 'HP': 54, 'NO POLYP': 19, 'SSL': 2, 'OTHER': 1, 'TSA': 1}
- Sites: {'sigma': 32, 'rectum': 30, 'ascending': 25, 'descending': 14, 'transverse': 12, 'hepatic_flexure': 8, 'caecum': 4, 'splenic_flexure': 4, 'cecum': 2, 'trasnverse': 1}
- Region mapping: {'ascending': 'proximal', 'caecum': 'proximal', 'cecum': 'proximal', 'descending': 'distal', 'hepatic_flexure': 'proximal', 'rectum': 'distal', 'sigma': 'distal', 'splenic_flexure': 'distal', 'transverse': 'proximal', 'trasnverse': 'proximal'}
- Size values not parsed as numbers: 0

## Recordings

- Annotation mode counts: {'all frames': 60}
- Native fps values: {29.97: 36, 25.0: 23, 60.0: 1}
- Index base counts: {0: 60}
- Recordings with missing XML files: 0
- Recordings with XML indices outside the frame range: 0

## Lesions

- Analysis-ready lesions: 132
- Excluded lesions: 0
- Annotation unique_ids not in lesion_info.csv: 0 []
- Lesions with duplicate lesion-frame boxes: 2
- Lesions with missing XML near the first appearance: 0

Duplicates were removed. Frame indices were sorted numerically.
Durations and sampling losses do not depend on the index base,
because shifting all frames by one does not change gaps or phase coverage.
