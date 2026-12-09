# List recipes with `just --list`

year := env("YEAR", "2026")

# Lint then test
check: lint test

# python3 -m unittest test_aoc
test:
    python3 -m unittest test_aoc

# py_compile the harness
lint:
    python3 -m py_compile aoc.py test_aoc.py

# Run one day: `just run 4` → ./aoc.py run 2026 4
run day:
    ./aoc.py run {{year}} {{day}}

# Show years
list:
    ./aoc.py list

# Generate boilerplate: `just new 4`
new day:
    ./aoc.py new {{year}} {{day}}

# Download one day: `just fetch 3` (add `--force` to overwrite existing files)
fetch day force='':
    ./aoc.py fetch {{year}} {{day}} {{force}}

# Download through day N: `just fetch-through 10`
fetch-through n:
    ./aoc.py fetch {{year}} --through {{n}}

# Submit: `just submit 1 1` (answer via stdin) or `just submit 1 1 64929`
submit day part answer='':
    #!/usr/bin/env bash
    set -e
    if [ -z "{{answer}}" ]; then
        ./aoc.py submit {{year}} {{day}} {{part}}
    else
        ./aoc.py submit {{year}} {{day}} {{part}} "{{answer}}"
    fi
