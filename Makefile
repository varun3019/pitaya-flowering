ifeq ($(OS),Windows_NT)
PY ?= .venv/Scripts/python.exe
else
PY ?= .venv/bin/python
endif

.PHONY: all growth benchmark ablations simulation daygate gateband evpi steady figures test

all: growth benchmark ablations simulation daygate gateband evpi steady figures

# not in BUILD_SPEC: steady-state accounting (BUILD_SPEC section 8b), writes *_steady.csv
steady:
	$(PY) scripts/run_simulation.py --steady
	$(PY) scripts/run_day_gate.py --steady
	$(PY) scripts/run_gate_band.py --steady
	$(PY) scripts/run_evpi.py --steady

# not in BUILD_SPEC: night-gate sensitivity band 15-19 C
gateband:
	$(PY) scripts/run_gate_band.py

# not in BUILD_SPEC: EVPI decomposition, ported from src/pitaya/evpi2.py
evpi:
	$(PY) scripts/run_evpi.py

# not in BUILD_SPEC: day/night-gated runs, added after the gate check
daygate:
	$(PY) scripts/run_day_gate.py

growth:
	$(PY) scripts/run_growth.py

benchmark:
	$(PY) scripts/run_benchmark.py

ablations:
	$(PY) scripts/run_ablations.py

simulation:
	$(PY) scripts/run_simulation.py

figures:
	$(PY) scripts/make_figures.py

test:
	$(PY) -m pytest -q
