PYTHON ?= python3
export PYTHONPATH := software

.PHONY: test validate cad drawings targets electronics all clean

test:
	$(PYTHON) -m pytest -q

validate:
	$(PYTHON) -m specscan validate

cad:
	$(PYTHON) mechanical/cad/build_scanner.py

drawings:
	$(PYTHON) mechanical/cad/render_drawings.py

targets:
	$(PYTHON) mechanical/cad/draw_targets.py

electronics:
	$(PYTHON) electronics/schematic/draw_system.py

all: test validate cad drawings targets electronics

clean:
	rm -rf .pytest_cache software/**/__pycache__

