"""Tests for aoc.py. Stdlib unittest; no network, no real aoc.json writes."""
import argparse
import datetime as dt
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aoc


class TypeTests(unittest.TestCase):
    def test_year_type_accepts_range(self):
        self.assertEqual(aoc.year_type("2022"), 2022)
        self.assertEqual(aoc.year_type("1990"), 1990)

    def test_year_type_rejects_garbage(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            aoc.year_type("abc")
        with self.assertRaises(argparse.ArgumentTypeError):
            aoc.year_type("1800")

    def test_day_type_rejects_out_of_range(self):
        self.assertEqual(aoc.day_type("1"), 1)
        self.assertEqual(aoc.day_type("25"), 25)
        with self.assertRaises(argparse.ArgumentTypeError):
            aoc.day_type("0")
        with self.assertRaises(argparse.ArgumentTypeError):
            aoc.day_type("26")
        with self.assertRaises(argparse.ArgumentTypeError):
            aoc.day_type("nope")

    def test_part_type_tokens(self):
        self.assertEqual(aoc.part_type("1"), 1)
        self.assertEqual(aoc.part_type("2"), 2)
        self.assertEqual(aoc.part_type("Part 1"), 1)
        self.assertEqual(aoc.part_type("part 2"), 2)
        with self.assertRaises(argparse.ArgumentTypeError):
            aoc.part_type("3")
        with self.assertRaises(argparse.ArgumentTypeError):
            aoc.part_type("Part 9")

    def test_check_day_raises_systemexit(self):
        with self.assertRaises(SystemExit):
            aoc.check_day(0)
        self.assertEqual(aoc.check_day(7), 7)


class TemplateTests(unittest.TestCase):
    def test_expand_template_replaces_tokens(self):
        out = aoc.expand_template("day{day} of {year}", {"{day}": "3", "{year}": "2022"})
        self.assertEqual(out, "day3 of 2022")

    def test_expand_template_does_not_reexpand(self):
        # title containing {day} must not expand
        out = aoc.expand_template("{title}", {"{title}": "x{day}", "{day}": "9"})
        self.assertEqual(out, "x{day}")

    def test_shlex_join_quotes_unsafe(self):
        self.assertEqual(aoc.shlex_join(["a b", "c"]), "'a b' c")

    def test_template_tokens_day_padded(self):
        cfg = aoc.YearConfig(2022, Path("src/year_2022/aoc.json"), {"run": "./run.sh {day}"})
        tok = aoc.template_tokens(cfg, 3, "t")
        self.assertEqual(tok["{day_padded}"], "03")


class KnownAnswerTests(unittest.TestCase):
    def test_extracts_per_part(self):
        page = ("<p>Your puzzle answer was <code>AAA</code>.</p>"
                "<p>Your puzzle answer was <code>BBB</code>.</p>")
        self.assertEqual(aoc.known_answer(page, 1), "AAA")
        self.assertEqual(aoc.known_answer(page, 2), "BBB")

    def test_missing_answer_returns_none(self):
        self.assertIsNone(aoc.known_answer("<p>no answer</p>", 1))
        page = "<p>Your puzzle answer was <code>A1</code>.</p>"
        self.assertIsNone(aoc.known_answer(page, 2))


class RetryWaitTests(unittest.TestCase):
    def test_numeric_seconds(self):
        self.assertEqual(aoc._retry_wait("7"), 7.0)

    def test_future_http_date_returns_positive(self):
        future = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=10)).strftime(
            "%a, %d %b %Y %H:%M:%S GMT")
        wait = aoc._retry_wait(future)
        self.assertGreater(wait, 0)
        self.assertLess(wait, 11)

    def test_garbage_defaults_to_five(self):
        self.assertEqual(aoc._retry_wait("garbage"), 5.0)
        self.assertEqual(aoc._retry_wait(None), 5.0)


class DescribeStatusTests(unittest.TestCase):
    def test_200_is_none(self):
        self.assertIsNone(aoc.describe_status(200, 2022, 1, {}, b""))

    def test_404_and_403_and_429(self):
        self.assertIn("no such day", aoc.describe_status(404, 2022, 1, {}, b""))
        self.assertIn("403", aoc.describe_status(403, 2022, 1, {}, b""))
        self.assertIn("429", aoc.describe_status(429, 2022, 1, {"Retry-After": "3"}, b""))

    def test_fallback_includes_status_and_body(self):
        msg = aoc.describe_status(418, 2022, 1, {}, b"<p>teapot</p>")
        self.assertIn("418", msg)
        self.assertIn("teapot", msg)


PUZZLE_HTML = """
<html><body>
<main>
<article>
<h2>--- Day 1: Test ---</h2>
<p>Body one.</p>
</article>
<p>Your puzzle answer was <code>AAA</code>.</p>
<article>
<h2>--- Part 2 ---</h2>
<p>Body two.</p>
</article>
<p>Your puzzle answer was <code>BBB</code>.</p>
</main>
</body></html>
"""


class ToMarkdownTests(unittest.TestCase):
    def test_basic_render(self):
        text = aoc.to_markdown(PUZZLE_HTML)
        self.assertIn("Day 1: Test", text)
        self.assertIn("Body one.", text)
        self.assertIn("Body two.", text)
        self.assertIn("Your puzzle answer was `AAA`.", text)
        self.assertIn("Your puzzle answer was `BBB`.", text)

    def test_missing_article_raises(self):
        with self.assertRaises(ValueError):
            aoc.to_markdown("<html><body><p>nope</p></body></html>")

    def test_empty_main_raises(self):
        with self.assertRaises(ValueError):
            aoc.to_markdown("<main></main>")


class ThrottleTests(unittest.TestCase):
    def test_first_request_no_sleep(self):
        th = aoc._Throttle(gap=1.0)
        with mock.patch.object(aoc.time, "sleep") as sleep:
            th.wait()
        sleep.assert_not_called()

    def test_second_request_waits(self):
        th = aoc._Throttle(gap=5.0)
        th.last = aoc.time.monotonic()  # just happened
        with mock.patch.object(aoc.time, "sleep") as sleep:
            th.wait()
        sleep.assert_called_once()


class SolverDaysTests(unittest.TestCase):
    def test_solver_days_filters_and_sorts(self):
        with tempfile.TemporaryDirectory() as tmp:
            year_dir = Path(tmp) / "src/year_2099"
            days = year_dir / "days"
            days.mkdir(parents=True)
            (year_dir / "aoc.json").write_text('{"lang":"rust","ext":"rs","run":"{day}"}')
            (days / "day10.rs").write_text("")
            (days / "day2.rs").write_text("")
            (days / "day1.txt").write_text("")
            with mock.patch.object(aoc, "ROOT", Path(tmp)):
                cfg = aoc.load_year(2099)
                self.assertEqual(aoc.solver_days(cfg), [2, 10])

    def test_known_years_skips_non_numeric(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "src/year_2022").mkdir(parents=True)
            (Path(tmp) / "src/year_2022/aoc.json").write_text('{"run":"x"}')
            (Path(tmp) / "src/year_bogus").mkdir(parents=True)
            (Path(tmp) / "src/year_bogus/aoc.json").write_text('{"run":"x"}')
            with mock.patch.object(aoc, "ROOT", Path(tmp)):
                self.assertEqual(aoc.known_years(), [2022])


class RetryTests(unittest.TestCase):
    def test_retry_on_429_then_success(self):
        calls = []

        def fake_request(method, path, session, data=None):
            calls.append(1)
            if len(calls) < 3:
                return 429, b"", {"Retry-After": "0"}
            return 200, b"ok", {}

        with mock.patch.object(aoc, "_request", fake_request):
            with mock.patch.object(aoc.time, "sleep"):
                self.assertEqual(aoc.http_get("/x", "s"), (200, b"ok", {}))
        self.assertEqual(len(calls), 3)

    def test_gives_up_after_attempts(self):
        with mock.patch.object(aoc, "_request", lambda *a, **k: (429, b"", {"Retry-After": "0"})):
            with mock.patch.object(aoc.time, "sleep"):
                status, _, _ = aoc.http_get("/x", "s")
        self.assertEqual(status, 429)


class FetchDryRunTests(unittest.TestCase):
    def test_dry_run_prints_urls_and_exits_zero(self):
        args = mock.Mock(year=2022, day=1, through=None, force=False, dry_run=True)
        buf = io.StringIO()
        with mock.patch.object(sys, "stdout", buf):
            rc = aoc.cmd_fetch(args)
        self.assertEqual(rc, 0)
        self.assertIn("/2022/day/1", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
