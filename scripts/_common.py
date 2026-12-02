"""Shared setup for the scripts: import path, quiet warnings, results dir."""
import os
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("PYTHONWARNINGS", "ignore")
warnings.filterwarnings("ignore")

from dataclasses import replace  # noqa: E402

from pitaya.config import FIGURES, RESULTS, STEADY, LightingParams  # noqa: E402

RESULTS.mkdir(parents=True, exist_ok=True)
FIGURES.mkdir(parents=True, exist_ok=True)

# `--steady`: steady-state accounting (BUILD_SPEC section 8b). Without it the scripts run the
# specified 300-night accounting and write the original file names.
STEADY_MODE = "--steady" in sys.argv
BASE = replace(LightingParams(), **STEADY) if STEADY_MODE else LightingParams()
SUFFIX = "_steady" if STEADY_MODE else ""
N_JOBS = (os.cpu_count() or 1) if STEADY_MODE else 1
COUNTED_NIGHTS = BASE.n_nights - BASE.burn_in


def out_csv(name: str) -> Path:
    """results/<name>.csv, or results/<name>_steady.csv in steady mode."""
    return RESULTS / f"{name}{SUFFIX}.csv"
