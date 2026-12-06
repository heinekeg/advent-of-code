# Advent of Code repo. Run from the repo root.

.PHONY: test lint check run list

test:
	python3 -m unittest test_aoc

lint:
	python3 -m py_compile aoc.py test_aoc.py

check: lint test

run:
	./aoc.py run 2022 $(DAY)

list:
	./aoc.py list
