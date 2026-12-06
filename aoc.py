#!/usr/bin/env python3
"""Advent of Code harness.

Runs one day for one year. Each year is a self-contained package with a
manifest at src/year_<YEAR>/aoc.toml, so Rust, Go, and bash years
coexist. The harness runs a year's command from that year's own dir
(manifest key `cwd`), so the year's code never names its own year: the
run command takes only the day.

Commands:
  aoc.py <year> <day>            run one day with the year's command
  aoc.py run <year> <day>        same
  aoc.py run <year> --all        run every day that has a solver
  aoc.py list [year]             list years, and days inside a year
  aoc.py new <year> <day>        generate boilerplate from the year template
  aoc.py puzzle <year> <day>     print the local .puzzle text
  aoc.py data <year> <day>       print the local .data file
  aoc.py fetch <year> <day>      download .data and .puzzle
  aoc.py fetch <year> --through N   fetch days 1..N
  aoc.py submit <year> <day> <part> <answer>   submit an answer

Auth: env AOC_SESSION, then ./.aoc-session, then macOS keychain
(service "adventofcode.com"). The session cookie is a full account
credential. It must never be committed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html.parser
import os
import re
import shutil
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
import zoneinfo
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "https://adventofcode.com"
# Advent of Code answers 403 to non-browser user agents.
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
MIN_GAP = 2.0  # seconds between requests; Advent of Code asks for 1+
DAY_MIN, DAY_MAX = 1, 25

# Shown by `aoc.py --help`. Documents the per-year manifest so a new year
# is self-explanatory from the harness alone.
MANIFEST_HELP = """\
Year manifest: src/year_<YEAR>/aoc.toml (TOML). Required: run.

  lang      Free label. Shown by `list`.
  ext       Solver source extension, e.g. "rs". Drives `list`, `--all`,
            and the target name `new` writes (days/day<day>.<ext>).
  run       Command template, a string or a list of argv tokens. Tokens
            {year} and {day} are substituted; a run command needs only
            {day}. A list skips shell quoting.
  cwd       Directory to run in, relative to the repo root. Default ".".
            Cargo uses --manifest-path from the root; `go run .` needs the
            year dir as cwd, so set cwd = "src/year_<YEAR>".
  template  Boilerplate for `new`, relative to the year dir. A file is the
            solver body, written to days/day<day>.<ext>; the target name
            comes from ext, so the template file needs no braces or
            extension. A directory mirrors the year layout, expanding
            {day} in each path. Default "template".
  hint      String, or list of strings, printed after `new` for steps a
            template cannot do, e.g. wiring a module into a registry.
            Tokens {year} {day} {day_padded} {title} {dir} expand.

Example, a Cargo year (run from the year dir):
  lang = "rust"
  ext  = "rs"
  cwd  = "src/year_2022"
  run  = ["cargo", "run", "-q", "--", "{day}"]

Example, a Go module year (run from the year dir):
  lang = "go"
  ext  = "go"
  cwd  = "src/year_2026"
  run  = ["go", "run", ".", "{day}"]
"""


# ---------------------------------------------------------------- year config

class YearConfig:
    """One year's manifest: src/year_<year>/aoc.toml."""

    def __init__(self, year: int, manifest: Path, data: dict) -> None:
        self.year = year
        self.manifest = manifest
        self.dir = manifest.parent
        self.lang = data.get("lang", "unknown")
        self.ext = data.get("ext", "")
        # Boilerplate source for `new`, relative to this dir.
        self.template = data.get("template", "template")
        # Lines `new` prints for steps a template cannot do, e.g. Rust's
        # `mod dayN;` plus its match arm.
        hint = data.get("hint", [])
        if isinstance(hint, str):
            hint = [hint]
        self.hint = hint
        # Working dir for the run command, relative to the repo root.
        self.cwd = data.get("cwd", ".")
        run = data.get("run")
        if isinstance(run, str):
            run = [run]
        if not isinstance(run, list) or not all(isinstance(p, str) for p in run):
            raise SystemExit(f"{manifest}: 'run' must be a string or a list of strings")
        self.run_template = run

    def run_command(self, day: int) -> list[str]:
        return [expand_template(t, template_tokens(self, day, ""))
                for t in self.run_template]


def year_dir(year: int) -> Path:
    return ROOT / f"src/year_{year}"


def load_year(year: int) -> YearConfig:
    manifest = year_dir(year) / "aoc.toml"
    if not manifest.is_file():
        known = ", ".join(str(y) for y in known_years()) or "none"
        raise SystemExit(
            f"no manifest for year {year}: {rel(manifest)}\n"
            f"years with a manifest: {known}\n"
            f"create it: see aoc.py --help"
        )
    with manifest.open("rb") as fh:
        return YearConfig(year, manifest, tomllib.load(fh))


def known_years() -> list[int]:
    years = []
    for path in ROOT.glob("src/year_*"):
        if (path / "aoc.toml").is_file():
            years.append(int(path.name.removeprefix("year_")))
    return sorted(years)


def solver_days(cfg: YearConfig) -> list[int]:
    """Days that have a solver source file in src/year_<year>/days/."""
    days_dir = cfg.dir / "days"
    if not cfg.ext or not days_dir.is_dir():
        return []
    days = []
    for path in days_dir.glob(f"day*.{cfg.ext}"):
        m = re.fullmatch(r"day(\d+)\." + re.escape(cfg.ext), path.name)
        if m:
            days.append(int(m.group(1)))
    return sorted(days)


def data_path(year: int, day: int) -> Path:
    return year_dir(year) / "days" / f"day{day}.data"


def puzzle_path(year: int, day: int) -> Path:
    return year_dir(year) / "days" / f"day{day}.puzzle"


def rel(path: Path) -> str:
    return os.path.relpath(path, ROOT)


# ------------------------------------------------------------------- commands

def cmd_run(args: argparse.Namespace) -> int:
    cfg = load_year(args.year)
    if args.all:
        days = solver_days(cfg)
        if not days:
            print(f"year {cfg.year}: no solver files for ext {cfg.ext!r}")
            return 1
    else:
        if args.day is None:
            raise SystemExit("day is required (1-25), or pass --all")
        check_day(args.day)
        days = [args.day]

    failed = 0
    for day in days:
        cmd = cfg.run_command(day)
        if args.dry_run:
            print(shlex_join(cmd))
            continue
        if len(days) > 1:
            print(f"--- year {cfg.year} day {day} ---")
        # Each year package is self-contained. The harness runs it from the
        # year's own dir (manifest `cwd`, default = the repo root).
        proc = subprocess.run(cmd, cwd=(ROOT / cfg.cwd).resolve(), check=False)
        if proc.returncode != 0:
            failed += 1
            print(f"day {day}: exit {proc.returncode}", file=sys.stderr)
    return 1 if failed else 0


# ---------------------------------------------------------------------- new

def template_tokens(cfg: YearConfig, day: int, title: str) -> dict[str, str]:
    return {
        "{year}": str(cfg.year),
        "{day}": str(day),
        "{day_padded}": f"{day:02d}",
        "{title}": title,
        "{dir}": rel(cfg.dir),
    }


# One pass, so text a token inserts is never re-scanned for tokens. A
# --title containing "{day}" must not expand; sequential str.replace
# would expand it. Tokens are brace-delimited, so plain braces in a
# template (shell ${var}) pass through untouched.
def expand_template(text: str, tokens: dict[str, str]) -> str:
    pattern = re.compile("|".join(re.escape(t) for t in tokens))
    return pattern.sub(lambda m: tokens[m.group(0)], text)


def collect_templates(cfg: YearConfig) -> list[tuple[str, str]]:
    """(relative path, content) pairs. A single file gets a name from ext."""
    tdir = cfg.dir / cfg.template
    if tdir.is_dir():
        return [(p.relative_to(tdir).as_posix(), p.read_text())
                for p in sorted(tdir.rglob("*")) if p.is_file()]
    if tdir.is_file():
        name = f"day{{day}}.{cfg.ext}" if cfg.ext else "day{day}"
        return [(f"days/{name}", tdir.read_text())]
    raise SystemExit(
        f"no template for year {cfg.year}: {rel(tdir)}\n"
        f"template must be a file (the solver body) or a directory mirroring "
        f"the year layout, e.g. {cfg.dir.name}/{cfg.template}/days/day{{day}}.{cfg.ext}"
    )


def cmd_new(args: argparse.Namespace) -> int:
    cfg = load_year(args.year)
    day = check_day(args.day)
    tokens = template_tokens(cfg, day, args.title)
    created, skipped = [], []
    for relpath, content in collect_templates(cfg):
        expanded = expand_template(relpath, tokens)
        dest = cfg.dir / expanded
        body = expand_template(content, tokens)
        if dest.exists() and not args.force:
            skipped.append(rel(dest))
            continue
        if args.dry_run:
            print(f"would write {rel(dest)}")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(body)
        if dest.suffix == ".sh":
            dest.chmod(0o755)
        created.append(rel(dest))
    for path in skipped:
        print(f"exists, use --force: {path}")
    if args.dry_run:
        return 0
    for path in created:
        print(f"created {path}")
    if created:
        print(f"next: ./aoc.py fetch {cfg.year} {day}  (input + puzzle)")
        for line in cfg.hint:
            print("  " + expand_template(line, tokens))
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    if args.year is None:
        years = known_years()
        if not years:
            print("no year manifests found")
            return 1
        for year in years:
            cfg = load_year(year)
            print(f"{year}  lang={cfg.lang}  run={shlex_join(cfg.run_template)}")
        return 0

    cfg = load_year(args.year)
    days = solver_days(cfg)
    have_data = [d for d in days if data_path(cfg.year, d).is_file()]
    print(f"year {cfg.year}  lang={cfg.lang}  manifest={rel(cfg.manifest)}")
    print(f"solvers ({len(days)}): {' '.join(str(d) for d in days) or '-'}")
    missing = [d for d in days if d not in have_data]
    print(f"inputs ({len(have_data)}): {' '.join(str(d) for d in have_data) or '-'}")
    if missing:
        print(f"missing inputs: {' '.join(str(d) for d in missing)}")
    return 0


def cmd_puzzle(args: argparse.Namespace) -> int:
    return cat_file(puzzle_path(args.year, check_day(args.day)))


def cmd_data(args: argparse.Namespace) -> int:
    return cat_file(data_path(args.year, check_day(args.day)))


def cat_file(path: Path) -> int:
    if not path.is_file():
        raise SystemExit(f"missing file: {rel(path)}  (run: aoc.py fetch)")
    sys.stdout.write(path.read_text())
    return 0


# --------------------------------------------------------------------- fetch

_last_request = 0.0


def _request(method: str, path: str, session: str,
             data: bytes | None = None) -> tuple[int, bytes, dict]:
    """One Advent of Code request, rate-limited."""
    global _last_request
    gap = MIN_GAP - (time.monotonic() - _last_request)
    if gap > 0:
        time.sleep(gap)

    headers = {"User-Agent": UA, "Accept": "text/plain, text/html",
               "Cookie": f"session={session}"}
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(
        BASE + path, data=data, headers=headers, method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            _last_request = time.monotonic()
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        _last_request = time.monotonic()
        return exc.code, exc.read(), dict(exc.headers)


def http_get(path: str, session: str) -> tuple[int, bytes, dict]:
    """GET one Advent of Code path. Keeps the request rate under the limit."""
    return _request("GET", path, session)


def http_post(path: str, session: str, data: bytes) -> tuple[int, bytes, dict]:
    """POST one Advent of Code path. Keeps the request rate under the limit."""
    return _request("POST", path, session, data)


def known_answer(page: str, part: int) -> str | None:
    """The answer recorded for `part` on a puzzle page, or None if unsolved."""
    needle = "Your puzzle answer was <code>"
    seen = 0
    rest = page
    while True:
        idx = rest.find(needle)
        if idx == -1:
            return None
        after = rest[idx + len(needle):]
        close = after.find("</code>")
        if close == -1:
            return None
        seen += 1
        if seen == part:
            return after[:close]
        rest = after[close:]


def resolve_session() -> str:
    value = os.environ.get("AOC_SESSION", "").strip()
    if value:
        return value
    local = ROOT / ".aoc-session"
    if local.is_file():
        value = local.read_text().strip()
        if value:
            return value
    if shutil.which("security"):
        proc = subprocess.run(
            ["security", "find-generic-password", "-s", "adventofcode.com", "-w"],
            capture_output=True, text=True, check=False
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    raise SystemExit(
        "no session cookie. Pick one:\n"
        "  export AOC_SESSION=<cookie>\n"
        f"  write the cookie to {rel(local)}\n"
        '  security add-generic-password -s adventofcode.com -a "<email>" -w\n'
        "The cookie is the 'session' value on adventofcode.com. Get it in "
        "DevTools > Application > Cookies. It must never be committed."
    )


def check_unlocked(year: int, day: int, force: bool) -> None:
    """Advent of Code releases a day at midnight New York time."""
    if force:
        return
    zone = zoneinfo.ZoneInfo("America/New_York")
    now = dt.datetime.now(zone)
    release = dt.datetime(year, 12, day, tzinfo=zone)
    if now < release:
        raise SystemExit(
            f"day {year}-12-{day:02d} unlocks at {release:%Y-%m-%d %H:%M} "
            f"New York time (now {now:%Y-%m-%d %H:%M})"
        )


def cmd_fetch(args: argparse.Namespace) -> int:
    cfg = load_year(args.year)
    days = list(range(1, args.through + 1)) if args.through else [check_day(args.day)]
    session = None
    problems = []

    for day in days:
        dpath, ppath = data_path(cfg.year, day), puzzle_path(cfg.year, day)
        if args.dry_run:
            print(f"GET /{cfg.year}/day/{day}/input  -> {rel(dpath)}")
            print(f"GET /{cfg.year}/day/{day}       -> {rel(ppath)}")
            continue
        check_unlocked(cfg.year, day, args.force)
        session = session or resolve_session()
        dpath.parent.mkdir(parents=True, exist_ok=True)

        want_data = args.force or not has_content(dpath)
        want_puzzle = args.force or not has_content(ppath)

        if want_data:
            status, body, headers = http_get(f"/{cfg.year}/day/{day}/input", session)
            err = describe_status(status, cfg.year, day, headers, body)
            if not err and body.lstrip()[:1] == b"<":
                err = ("200 with an HTML body. Advent of Code does that when the "
                       "day is not yours to open, so the login page came back.")
            if err:
                problems.append(f"day {day} input: {err}")
                continue
            dpath.write_bytes(body)
            print(f"{rel(dpath)}  {len(body)} bytes")

        if want_puzzle:
            status, body, headers = http_get(f"/{cfg.year}/day/{day}", session)
            err = describe_status(status, cfg.year, day, headers, body)
            if err:
                problems.append(f"day {day} puzzle: {err}")
                continue
            text = to_markdown(body.decode("utf-8", "replace"))
            ppath.write_text(text)
            print(f"{rel(ppath)}  {len(text)} chars")

        if not want_data and not want_puzzle:
            print(f"day {day}: files exist, use --force to refetch")

    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


def _part_arg(text: str) -> int:
    """Parse "1", "2", "Part 1", "part 2" -> 1 or 2."""
    m = re.match(r"^\s*(?:part\s*)?([12])\s*$", text, re.IGNORECASE)
    if not m:
        raise SystemExit(f"part must be 1 or 2 (got {text!r})")
    return int(m.group(1))


def cmd_submit(args: argparse.Namespace) -> int:
    check_day(args.day)
    part = _part_arg(args.part)
    answer = args.answer
    if answer is None:
        buf = sys.stdin.read()
        answer = buf.strip()
    if not answer:
        raise SystemExit("empty answer")
    session = resolve_session()
    # The puzzle page records "Your puzzle answer was <code>X</code>." for
    # solved parts. If this part is already solved, verify locally instead of
    # POSTing — so a wrong answer never overwrites a recorded one.
    status, body, headers = http_get(f"/{args.year}/day/{args.day}", session)
    err = describe_status(status, args.year, args.day, headers, body)
    if err:
        print(err, file=sys.stderr)
        return 1
    page = body.decode("utf-8", "replace")
    known = known_answer(page, part)
    if known is not None:
        if known == answer:
            print(f"ok  {args.year} day {args.day} part {part}")
            return 0
        print(f"mismatch  {args.year} day {args.day} part {part}", file=sys.stderr)
        return 1
    form = urllib.parse.urlencode({"level": str(part), "answer": answer}).encode()
    status, body, headers = http_post(f"/{args.year}/day/{args.day}/answer", session, form)
    err = describe_status(status, args.year, args.day, headers, body)
    if err:
        print(err, file=sys.stderr)
        return 1
    # AoC returns an HTML page; render the inner content minimally.
    text = to_markdown(body.decode("utf-8", "replace"))
    sys.stdout.write(text)
    return 0


def describe_status(status: int, year: int, day: int, headers: dict, body: bytes) -> str | None:
    if status == 200:
        return None
    if status == 404:
        return f"{year}/day/{day}: Advent of Code has no such day (not unlocked, or the year has no puzzle)"
    if status == 400:
        return (f"{year}/day/{day}: HTTP 400. Advent of Code returns this for a "
                "missing session cookie, for a year it does not have, or for a "
                "day whose input you have never opened in the browser.")
    if status == 403:
        snippet = re.sub(r"<[^>]+>", " ", body.decode("utf-8", "replace"))[:160]
        return "403 blocked by Advent of Code (WAF). The session cookie is stale, or the request looks scripted. Re-copy the cookie." + f" Body: {' '.join(snippet.split())}"
    if status == 429:
        return f"429 rate limited. Retry-After: {headers.get('Retry-After', 'unknown')}. Wait, then refetch."
    if status == 500:
        return (f"{year}/day/{day}: HTTP 500. Advent of Code returns this for a "
                "session cookie it does not accept. Re-copy the cookie.")
    snippet = re.sub(r"<[^>]+>", " ", body.decode("utf-8", "replace"))[:160]
    return f"HTTP {status}. Body: {' '.join(snippet.split())}"


def has_content(path: Path) -> bool:
    return path.is_file() and path.stat().st_size > 0


def check_day(day: int) -> int:
    if not DAY_MIN <= day <= DAY_MAX:
        raise SystemExit(f"day must be {DAY_MIN}-{DAY_MAX}, got {day}")
    return day


# ---------------------------------------------------------- puzzle -> markdown

class _Node:
    __slots__ = ("attrs", "kids", "tag")

    def __init__(self, tag: str, attrs: dict) -> None:
        self.tag = tag
        self.attrs = attrs
        self.kids: list = []


class _Tree(html.parser.HTMLParser):
    VOID = {"br", "img", "hr", "meta", "link", "input"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Node("#root", {})
        self.stack: list[_Node] = [self.root]

    def handle_starttag(self, tag, attrs):
        node = _Node(tag, dict(attrs))
        self.stack[-1].kids.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].kids.append(_Node(tag, dict(attrs)))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if data:
            self.stack[-1].kids.append(data)


def _walk(node: _Node, tag: str):
    for kid in node.kids:
        if isinstance(kid, _Node):
            if kid.tag == tag:
                yield kid
            yield from _walk(kid, tag)


def _inline(node) -> str:
    if isinstance(node, str):
        return re.sub(r"\s+", " ", node)
    tag, kids = node.tag, node.kids
    if tag == "br":
        return "\n"
    inner = "".join(_inline(k) for k in kids)
    if tag == "code":
        fence = "`"
        while fence in inner:
            fence += "`"
        pad = " " if inner.startswith("`") or inner.endswith("`") else ""
        return f"{fence}{pad}{inner}{pad}{fence}"
    if tag == "em":
        return f"*{inner}*"
    if tag == "strong":
        return f"**{inner}**"
    if tag == "sup":
        return f"^{inner}^"
    if tag == "sub":
        return f"~{inner}~"
    if tag == "a":
        href = node.attrs.get("href", "")
        if href.startswith("/"):
            href = BASE + href
        return f"[{inner}]({href})"
    return inner


def _block(node: _Node, out: list[str]) -> None:
    tag = node.tag
    if tag == "pre":
        code = "".join(n if isinstance(n, str) else _plain(n) for n in node.kids)
        code = code.strip("\n")
        out.append("```\n" + code + "\n```\n")
        return
    if tag in ("ul", "ol"):
        for kid in node.kids:
            if isinstance(kid, _Node) and kid.tag == "li":
                out.append(f"- {_inline_content(kid)}\n")
        out.append("\n")
        return
    if tag == "dl":
        for kid in node.kids:
            if isinstance(kid, _Node) and kid.tag in ("dt", "dd"):
                prefix = "**" if kid.tag == "dt" else ""
                suffix = "**" if kid.tag == "dt" else ""
                out.append(f"{prefix}{_inline_content(kid)}{suffix}\n")
        out.append("\n")
        return
    if tag in ("p", "blockquote"):
        out.append(_inline_content(node).strip() + "\n\n")
        return
    for kid in node.kids:
        if isinstance(kid, _Node):
            _block(kid, out)


def _inline_content(node: _Node) -> str:
    return "".join(_inline(k) for k in node.kids).strip()


def _plain(node) -> str:
    if isinstance(node, str):
        return node
    return "".join(_plain(k) for k in node.kids)


def _article_title(h2: _Node | None) -> str:
    if h2 is None:
        return ""
    text = _inline_content(h2).strip()
    # h2 inner text is wrapped in --- markers, e.g. "--- Day 1: ... ---"
    text = re.sub(r"^---\s*", "", text)
    text = re.sub(r"\s*---$", "", text)
    return text.strip()


def _article_answer(following: _Node | None) -> str:
    if following is None or following.tag != "p":
        return ""
    text = _inline_content(following)
    m = re.match(r"Your puzzle answer was (?P<ans>.+?)\.$", text)
    if m:
        ans = m.group("ans").strip()
        # the answer is already wrapped in backticks by _inline (code -> `...`)
        if not (ans.startswith("`") and ans.endswith("`")):
            ans = f"`{ans}`"
        return f"Your puzzle answer was {ans}.\n"
    return ""


def _render_article(article: _Node, following: _Node | None = None) -> str:
    h2 = next(_walk(article, "h2"), None)
    title = _article_title(h2)
    body = _block_beyond(article, h2)
    head = f"\\--- {title} ---\n----------\n\n" if title else ""
    text = head + "".join(body).rstrip() + "\n"
    answer = _article_answer(following)
    if answer:
        text = text.rstrip() + "\n\n" + answer
    return text


def to_markdown(page: str) -> str:
    """Advent of Code HTML -> markdown, matching the 2022 .puzzle files."""
    tree = _Tree()
    tree.feed(page)
    # find the <main> that contains the articles
    mains = list(_walk(tree.root, "main"))
    main = mains[0] if mains else tree.root
    children = main.kids
    articles = [k for k in children if isinstance(k, _Node) and k.tag == "article"]
    if not articles:
        raise SystemExit("puzzle page has no <article>; the WAF served a challenge page")
    parts = []
    for i, art in enumerate(articles):
        # the direct sibling that follows this article (before the next article)
        # is this part's "Your puzzle answer" line.
        following = None
        seen_art = False
        for k in children:
            if k is art:
                seen_art = True
                continue
            if seen_art:
                if isinstance(k, _Node) and k.tag == "article":
                    break
                if isinstance(k, _Node) and k.tag == "p":
                    following = k
                    break
                # ignore inter-node whitespace strings
                if isinstance(k, str):
                    continue
                break
        parts.append(_render_article(art, following).rstrip())
    return "\n\n".join(parts) + "\n"


def _block_beyond(article: _Node, h2: _Node | None) -> list[str]:
    out: list[str] = []
    for kid in article.kids:
        if isinstance(kid, str):
            continue
        if kid is h2:
            continue
        _block(kid, out)
    return out


# ------------------------------------------------------------------ plumbing

def shlex_join(cmd: list[str]) -> str:
    import shlex

    return " ".join(shlex.quote(p) for p in cmd)


def year_type(text: str) -> int:
    year = int(text)
    if year < 1990 or year > 2100:
        raise argparse.ArgumentTypeError(f"year out of range: {year}")
    return year


def day_type(text: str) -> int:
    return check_day(int(text))


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="aoc.py",
        description=(
            "Advent of Code harness.\n\n"
            "Each year is a self-contained package declared in "
            "src/year_<YEAR>/aoc.toml, so Rust, Go, and bash years coexist. A "
            "year's command runs from that year's own dir, so the code names "
            "only the day, never the year.\n\n"
            "Run 'aoc.py <command> --help' for a command's options."
        ),
        epilog=MANIFEST_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = ap.add_subparsers(dest="cmd", metavar="command")

    def add_year(p):
        p.add_argument("year", type=year_type)

    def command(name, help_text, description, examples):
        # Raw formatter so the example lines keep their layout.
        p = sub.add_parser(
            name, help=help_text, description=description, epilog=examples,
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        return p

    runp = command(
        "run", "run a day with the year's run command",
        "Run one day, or every day that has a solver (--all). The command\ncomes from the year's manifest 'run' key.",
        "examples:\n"
        "  aoc.py run 2022 1        run day 1 of 2022\n"
        "  aoc.py 2022 1            same, bare form\n"
        "  aoc.py run 2022 --all    every day with a solver\n"
        "  aoc.py run 2026 3 --dry-run    print the command, run nothing",
    )
    add_year(runp)
    runp.add_argument("day", type=day_type, nargs="?")
    runp.add_argument("--all", action="store_true", help="every day with a solver")
    runp.add_argument("--dry-run", action="store_true", help="print the command")
    runp.set_defaults(fn=cmd_run)

    lst = command(
        "list", "list years, then days and inputs",
        "No year: list every year with a manifest. With a year: list its\nsolver days and which have a local input.",
        "examples:\n"
        "  aoc.py list          all years\n"
        "  aoc.py list 2022     days and inputs for 2022",
    )
    lst.add_argument("year", type=year_type, nargs="?")
    lst.set_defaults(fn=cmd_list)

    puz = command(
        "puzzle", "print the local .puzzle text",
        "Print days/day<day>.puzzle (the saved puzzle text as markdown).\nFetch it first with 'aoc.py fetch'.",
        "example:\n  aoc.py puzzle 2022 1",
    )
    add_year(puz)
    puz.add_argument("day", type=day_type)
    puz.set_defaults(fn=cmd_puzzle)

    dat = command(
        "data", "print the local .data file",
        "Print days/day<day>.data (the saved puzzle input).\nFetch it first with 'aoc.py fetch'.",
        "example:\n  aoc.py data 2022 1",
    )
    add_year(dat)
    dat.add_argument("day", type=day_type)
    dat.set_defaults(fn=cmd_data)

    fet = command(
        "fetch", "download .data and .puzzle",
        "Download the day's input and puzzle text into days/. Needs a session\ncookie (see below). Skips files that exist unless --force. Refuses a\nday that has not unlocked yet unless --force.",
        "examples:\n"
        "  aoc.py fetch 2022 1              one day\n"
        "  aoc.py fetch 2022 --through 10   days 1..10\n"
        "  aoc.py fetch 2022 1 --dry-run    print the URLs, download nothing\n\n"
        "Session cookie, in order: $AOC_SESSION, ./.aoc-session, macOS\n"
        "keychain (service adventofcode.com). The cookie is a full account\n"
        "credential; never commit it. ./.aoc-session is gitignored.",
    )
    add_year(fet)
    fet.add_argument("day", type=day_type, nargs="?")
    fet.add_argument("--through", type=day_type, help="fetch days 1..N")
    fet.add_argument("--force", action="store_true", help="overwrite existing files")
    fet.add_argument("--dry-run", action="store_true", help="print the URLs")
    fet.set_defaults(fn=cmd_fetch)

    new = command(
        "new", "generate a day's boilerplate from the year's template",
        "Write a day's source from the year's 'template'. Refuses to overwrite\nan existing file unless --force. Prints the fetch command, then the\nmanifest 'hint' lines for any manual wiring (e.g. Rust mod + match arm).",
        "examples:\n"
        "  aoc.py new 2022 3                 generate day 3\n"
        "  aoc.py new 2022 3 --title Name    fill {title} in the template\n"
        "  aoc.py new 2026 7 --dry-run       print target paths, write nothing",
    )
    add_year(new)
    new.add_argument("day", type=day_type)
    new.add_argument("--title", default="", help="puzzle title, for {title}")
    new.add_argument("--force", action="store_true", help="overwrite existing files")
    new.add_argument("--dry-run", action="store_true", help="print target paths")
    new.set_defaults(fn=cmd_new)

    sub = command(
        "submit", "submit an answer for one part",
        "Submit an answer for one part of a day. If ANSWER is omitted it is\n"
        "read from stdin. If the part is already solved, the answer is verified\n"
        "locally against the recorded one instead of being POSTed.",
        "examples:\n"
        "  aoc.py submit 2022 1 1 64929    submit part 1 answer\n"
        "  aoc.py submit 2026 1 Part 2   submit part 2, read answer from stdin\n"
        "  echo 64929 | aoc.py submit 2026 1 1    pipe the answer",
    )
    add_year(sub)
    sub.add_argument("day", type=day_type)
    sub.add_argument("part", help="1, 2, 'Part 1', 'part 2', ...")
    sub.add_argument("answer", nargs="?", default=None, help="answer; read from stdin if omitted")
    sub.set_defaults(fn=cmd_submit)
    return ap


def main(argv: list[str]) -> int:
    ap = build_parser()
    commands = ("run", "list", "puzzle", "data", "fetch", "new", "submit")
    if not argv:
        ap.print_help()
        return 2
    # A leading flag (e.g. --help) belongs to the command parser, so it shows
    # the full command list. A bare `aoc.py 2022 1` (year, day) uses the form
    # below. Year and day are plain integers, so they never start with "-".
    if argv[0] not in commands and not argv[0].startswith("-"):
        # Bare positional form: aoc.py 2022 1
        bare = argparse.ArgumentParser(
            prog="aoc.py", description="run one day: aoc.py YEAR DAY"
        )
        bare.add_argument("year", type=year_type)
        bare.add_argument("day", type=day_type)
        bare.add_argument("--dry-run", action="store_true")
        args = bare.parse_args(argv)
        args.cmd = "run"
        args.all = False
        args.fn = cmd_run
    else:
        args = ap.parse_args(argv)
    if getattr(args, "all", False) and args.day is not None:
        raise SystemExit("pass a day or --all, not both")
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
