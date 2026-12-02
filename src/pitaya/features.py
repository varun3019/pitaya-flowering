"""Named feature sets, so every ablation is an explicit swap of one list."""

TASK1_FULL = ["day", "next_day", "gap", "length_t", "length_t1", "delta", "diameter_t", "n_t", "index", "treatment"]
TASK1_LATEST = ["day", "next_day", "gap", "length_t", "diameter_t", "n_t", "treatment"]  # no history
TASK1_NO_CLOCK = ["length_t", "length_t1", "delta", "diameter_t", "n_t", "treatment"]

TASK2_FULL = ["L0", "L2", "L5", "D0", "D2", "D5", "treatment"]
TASK2_LATEST = ["L5", "D5", "treatment"]

TASK3 = TASK1_FULL + ["stage_t"]

# History ablation, Task 1: the latest observation plus the two history terms
# (previous length and the last increment). Differs from TASK1_LATEST only by history.
TASK1_WITH_HISTORY = TASK1_LATEST + ["length_t1", "delta"]

# Task 2 "linear on early lengths"
TASK2_LENGTHS = ["L0", "L2", "L5"]

# columns the curve baselines need
CURVE_COLS = ["day", "next_day", "length_t"]
