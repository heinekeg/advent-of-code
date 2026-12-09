# Advent of Code

Solutions and a small harness. `aoc.py` runs the days. Each year is a
self-contained package under `src/year_<YEAR>/`, so Rust, Go, and
TypeScript years coexist. The harness never names a language: it runs
whatever command the year's manifest declares.

## Layout

```
aoc.py                  the harness
test_aoc.py             harness tests
justfile                test, lint, check, run, list, new, fetch, submit
Cargo.toml              virtual workspace: groups the Rust years only
src/year_<YEAR>/        one self-contained package per year
  aoc.json              year manifest
  days/                 day<N>.<ext> solvers, day<N>.data inputs,
                        day<N>.puzzle texts
  template              boilerplate for `aoc.py new`
```

## Quick start

```sh
./aoc.py list               # years with a manifest
./aoc.py fetch 2026 3       # download input + puzzle text
./aoc.py new 2026 4         # write day 4 boilerplate
./aoc.py run 2026 4         # run the year's command for day 4
./aoc.py run 2026 --all     # every day that has a solver
./aoc.py submit 2026 4 1    # submit a part 1 answer
```

`aoc.py --help` prints the full command list. Every command takes
`--help` too.

## just recipes

`YEAR` defaults to 2026. Override it: `YEAR=2022 just run 4`.

| Recipe | Does |
|---|---|
| `just test` | run the harness tests (`python3 -m unittest test_aoc`) |
| `just lint` | compile `aoc.py` and `test_aoc.py` |
| `just check` | lint then test |
| `just run 4` | `./aoc.py run $YEAR 4` |
| `just list` | list years |
| `just new 4` | `./aoc.py new $YEAR 4` |
| `just fetch 4` | `./aoc.py fetch $YEAR 4` |
| `just fetch 4 --force` | same, overwriting existing files |
| `just fetch-through 10` | `./aoc.py fetch $YEAR --through 10` |
| `just submit 1 1 [64929]` | `./aoc.py submit $YEAR 1 1 ...` |

`just --list` prints the recipes with their comments.

## Years

A year is declared in `src/year_<YEAR>/aoc.json`. Required key: `run`.

| Key | Meaning |
|---|---|
| `lang` | free label, shown by `list` |
| `ext` | solver extension; drives `list`, `--all`, and `new` |
| `run` | command template, string or argv list; `{day}` and `{year}` expand |
| `cwd` | directory the command runs in, relative to the repo root |
| `template` | boilerplate file or directory for `new` |
| `hint` | lines `new` prints for manual wiring steps |

Rust year:

```json
{
  "lang": "rust",
  "ext": "rs",
  "cwd": "src/year_2022",
  "run": ["cargo", "run", "-q", "--", "{day}"]
}
```

Go year:

```json
{
  "lang": "go",
  "ext": "go",
  "cwd": "src/year_2026",
  "run": ["go", "run", ".", "{day}"]
}
```

To add a year: create `src/year_<YEAR>/aoc.json`, add the solver files
under `days/`, and list the Rust package in the root `Cargo.toml` if it
uses Cargo.

## Days

Generate a day with the year's template:

```sh
./aoc.py new 2026 4
```

The template expands `{day}`, `{year}`, `{day_padded}`, `{title}`, and
`{dir}`. The manifest's `hint` lines tell you the manual wiring, e.g.
the Rust `mod day4;` plus match arm.

Fetch the input and puzzle text:

```sh
./aoc.py fetch 2026 4
./aoc.py fetch 2026 --through 10
```

Fetch refuses a day that has not unlocked yet. Advent of Code releases
a day at midnight New York time. Pass `--force` to override.

## Auth

The harness needs a session cookie, in this order:

1. `AOC_SESSION` environment variable
2. `./.aoc-session` file (gitignored)
3. macOS keychain, service `adventofcode.com`

The cookie is the `session` value on adventofcode.com. It is a full
account credential. Never commit it.

## Notes

- Fetch is rate-limited to one request per 2 seconds, and retries a 429
  with `Retry-After`.
- `submit` verifies an already-solved part locally instead of
  POSTing, so a wrong answer never overwrites a recorded one.
- `.puzzle` files are markdown; the Zed settings render them as such.