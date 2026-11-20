"""Frozen analysis settings. Change nothing here after outcomes are seen.

Any change after the first full run must be logged in docs/protocol_changes.md
and the original setting must stay reported as primary.
"""
import os
from pathlib import Path

# Project root. AFV_ROOT lets the synthetic test run in a temporary folder.
ROOT = Path(os.environ.get("AFV_ROOT", Path(__file__).resolve().parents[1]))
RAW = ROOT / "data" / "raw"            # untouched downloads
DERIVED = ROOT / "data" / "derived"    # compact extracted annotations
RESULTS = ROOT / "results"             # tables of numbers, logs, audit
FIGURES = ROOT / "figures"             # figure files for review

# Data source: REAL-Colon, Figshare+ article 22202866, version 2
FIGSHARE_ARTICLE_ID = 22202866
FIGSHARE_VERSION = 2
FIGSHARE_API = "https://api.figshare.com/v2/articles/{id}/versions/{v}"

# Public frame-level procedure-phase labels for the same 60 recordings
# (Figshare 26472913, version 1, CC BY 4.0). Used only by analysis_extra.py.
PHASE_ARTICLE_ID = 26472913
PHASE_VERSION = 1
PHASE_RAW = RAW / "phase"
WITHDRAWAL_LABELS = ["ceacum", "cecum", "caecum", "ileum", "ascending", "transverse",
                     "descending", "sigmoid", "rectum"]
UNKNOWN_LABELS = ["n.a.", "na", "uncertain", ""]

# Lesion groups (histology_class values in lesion_info.csv)
PRIMARY_CLASS = "AD"        # adenoma, primary population
COMPARATOR_CLASS = "HP"     # hyperplastic polyp, comparison group
NOT_POLYP_CLASS = "NO POLYP"

# First-appearance episode: join positive frames across negative gaps
# lasting at most this many seconds. Bridged frames stay negative.
GAP_PRIMARY_S = 0.2
GAP_SENSITIVITY_S = [0.0, 0.5, 1.0]
ALL_GAPS_S = [0.0, 0.2, 0.5, 1.0]

# Periodic sampling rates (frames per second)
RATES = [1, 2, 5, 10]
REFERENCE_RATE = 1

# Early windows after first appearance (seconds)
WINDOWS_S = [1.0, 3.0]

# Short-appearance thresholds for the descriptive aim (seconds)
SHORT_THRESHOLDS_S = [1.0, 2.0]

# Phase handling. Loss probabilities are exact (interval geometry).
# The grid is a numerical check and is used for the delay outcome.
N_PHASE_CHECK = 10000
N_PHASE_DELAY = 2000

# Uncertainty
N_BOOT = 2000
SEED = 20261116
MIN_RECORDINGS_PER_COHORT_FOR_STRATA = 2

# Exploratory analyses added after the first results (docs/protocol_extra.md)
SWEEP_RATES = [0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 15]
PROCEDURE_RATES = [1, 2, 5, 10]
N_PHASE_PROCEDURE = 4000          # shared-clock grid for per-procedure loss
SUSTAINED_VIEW_S = 2.0            # first view lasting at least this long
BOX_AREA_THRESHOLDS = [0.005, 0.01, 0.02]   # share of the image; 0.01 is the main one
BOX_AREA_MAIN = 0.01

# Exploratory subgroups
SIZE_CUT_MM = 5  # <= 5 mm versus > 5 mm
PROXIMAL_KEYS = ["cec", "caec", "ascend", "hepatic", "transv",
                 "trasnv"]  # "trasnverse": misspelling of transverse in lesion_info.csv
DISTAL_KEYS = ["splenic", "descend", "sigm", "rect"]

for _d in (RAW, DERIVED, RESULTS, FIGURES):
    _d.mkdir(parents=True, exist_ok=True)
