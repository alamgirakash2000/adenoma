"""Run the whole study end to end with one command.

    conda activate adenoma-firstview
    python run_all.py              # real data: download, audit, analysis, figures, tables
    python run_all.py --synthetic  # dry run on synthetic data in a temporary folder (not results)

Each step logs to results/run_log.txt. A step that fails stops the run with a clear message.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"

STEPS = [
    ("unit tests on constructed examples", [sys.executable, str(HERE / "tests" / "test_core.py")]),
    ("download metadata and annotation archives", [sys.executable, str(SRC / "download_data.py")]),
    ("extract annotations", [sys.executable, str(SRC / "extract_annotations.py")]),
    ("audit annotations and build lesion file", [sys.executable, str(SRC / "audit.py")]),
    ("prespecified analysis", [sys.executable, str(SRC / "analysis.py")]),
    ("exploratory analyses", [sys.executable, str(SRC / "analysis_extra.py")]),
    ("delay analysis (X7)", [sys.executable, str(SRC / "analysis_delay.py")]),
    ("figures", [sys.executable, str(SRC / "make_figures.py")]),
    ("tables", [sys.executable, str(SRC / "make_tables.py")]),
]


def main():
    synthetic = "--synthetic" in sys.argv
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"   # Windows consoles default to cp1252
    env["PYTHONUTF8"] = "1"
    steps = list(STEPS)
    if synthetic:
        root = Path(tempfile.mkdtemp(prefix="afv_synthetic_"))
        env["AFV_ROOT"] = str(root)
        subprocess.run([sys.executable, str(HERE / "tests" / "make_synthetic_dataset.py"), str(root)],
                       check=True)
        steps = [s for s in steps if not s[0].startswith("download")]
        steps = [(n, c + ["--synthetic"]) if n == "figures" else (n, c) for n, c in steps]
        print(f"SYNTHETIC dry run in {root}. Outputs there are not results.")
    results = Path(env.get("AFV_ROOT", HERE)) / "results"
    results.mkdir(parents=True, exist_ok=True)
    log = open(results / "run_log.txt", "a", encoding="utf-8")
    log.write(f"\n=== run {datetime.now().isoformat(timespec='seconds')} synthetic={synthetic} ===\n")
    for name, cmd in steps:
        t0 = time.time()
        print(f"\n>>> {name}")
        p = subprocess.run(cmd, cwd=SRC, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        print(p.stdout[-4000:])
        log.write(f"\n--- {name} (exit {p.returncode}, {time.time() - t0:.0f} s)\n{p.stdout}\n{p.stderr}\n")
        log.flush()
        if p.returncode != 0:
            print(p.stderr[-4000:])
            sys.exit(f"STOPPED at step: {name}. See results/run_log.txt")
    print("\nAll steps finished. Results in results/, figures in figures/.")


if __name__ == "__main__":
    main()
