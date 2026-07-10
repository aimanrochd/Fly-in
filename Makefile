PY ?= python3
MAP ?= maps/easy_linear.txt

.PHONY: install run debug clean lint lint-strict

install:
	$(PY) -m pip install -r requirements.txt

run:
	$(PY) main.py $(MAP)

debug:
	$(PY) -m pdb main.py $(MAP)

clean:
	rm -rf __pycache__ */__pycache__ .mypy_cache .pytest_cache
	find . -name '*.pyc' -delete

lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs

lint-strict:
	flake8 .
	mypy . --strict
