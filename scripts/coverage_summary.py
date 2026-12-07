"""Builds the test and coverage summary shown in the README and in CI.

Reads the reports that a full test run writes (any that are missing are
left out):

* ``backend/coverage.json`` and ``backend/junit.xml``  (pytest)
* ``frontend/coverage/coverage-summary.json`` and ``frontend/junit.xml`` (Vitest)
* ``e2e/junit.xml``  (Playwright: workflows, axe and keyboard tests)

Usage (from the repository root)::

    python scripts/coverage_summary.py                  # print Markdown
    python scripts/coverage_summary.py --update-readme  # rewrite the README section

CI appends the printed Markdown to each job's summary page, so the numbers
for every run are visible on GitHub without downloading anything.
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
START, END = "<!-- coverage:start -->", "<!-- coverage:end -->"
BADGES_START, BADGES_END = "<!-- badges:start -->", "<!-- badges:end -->"
GATE = 80.0


@dataclass
class Tests:
    total: int
    failed: int
    skipped: int

    @property
    def passed(self) -> int:
        return self.total - self.failed - self.skipped

    def describe(self) -> str:
        text = f"{self.passed} passed"
        if self.failed:
            text += f", **{self.failed} failed**"
        if self.skipped:
            text += f", {self.skipped} skipped"
        return text


def read_junit(path: Path) -> Tests | None:
    """Totals from a JUnit XML report (summed over its <testsuite> elements)."""
    if not path.is_file():
        return None
    total = failed = skipped = 0
    for suite in ET.parse(path).getroot().iter("testsuite"):
        total += int(suite.get("tests", 0))
        failed += int(suite.get("failures", 0)) + int(suite.get("errors", 0))
        skipped += int(suite.get("skipped", 0))
    return Tests(total, failed, skipped)


def percent(covered: int, total: int) -> float:
    return 100.0 if total == 0 else 100.0 * covered / total


def cell(
    value: float | None, covered: int | None = None, total: int | None = None
) -> str:
    if value is None:
        return "–"
    mark = "✅" if value >= GATE else "❌"
    counts = f" ({covered}/{total})" if total is not None else ""
    return f"{mark} {value:.1f}%{counts}"


def badge(label: str, message: str, value: float | None = None) -> str:
    colour = "brightgreen"
    if value is not None:
        colour = "brightgreen" if value >= 90 else "green" if value >= GATE else "red"

    def escape(text: str) -> str:  # shields.io: "-" is written "--"
        return quote(text.replace("-", "--"))

    url = f"https://img.shields.io/badge/{escape(label)}-{escape(message)}-{colour}"
    return f"![{label}: {message}]({url})"


def build() -> tuple[str, str]:
    """Returns (badges line, table)."""
    rows: list[str] = []
    badges: list[str] = []
    all_tests = Tests(0, 0, 0)

    def count(tests: Tests | None) -> str:
        if tests is None:
            return "–"
        all_tests.total += tests.total
        all_tests.failed += tests.failed
        all_tests.skipped += tests.skipped
        return tests.describe()

    backend = ROOT / "backend" / "coverage.json"
    backend_tests = read_junit(ROOT / "backend" / "junit.xml")
    if backend.is_file() or backend_tests:
        lines = branches = None
        line_cell = branch_cell = "–"
        if backend.is_file():
            totals = json.loads(backend.read_text(encoding="utf-8"))["totals"]
            lines = percent(totals["covered_lines"], totals["num_statements"])
            branches = percent(totals["covered_branches"], totals["num_branches"])
            line_cell = cell(lines, totals["covered_lines"], totals["num_statements"])
            branch_cell = cell(
                branches, totals["covered_branches"], totals["num_branches"]
            )
            badges.append(badge("back-end coverage", f"{lines:.0f}%", lines))
        rows.append(
            f"| Back end (pytest: unit + integration) | {count(backend_tests)} "
            f"| {line_cell} | {branch_cell} | – | Total (lines + branches) ≥ 80% |"
        )

    frontend = ROOT / "frontend" / "coverage" / "coverage-summary.json"
    frontend_tests = read_junit(ROOT / "frontend" / "junit.xml")
    if frontend.is_file() or frontend_tests:
        cells = ["–", "–", "–"]
        if frontend.is_file():
            total = json.loads(frontend.read_text(encoding="utf-8"))["total"]
            cells = [
                cell(total[key]["pct"], total[key]["covered"], total[key]["total"])
                for key in ("lines", "branches", "functions")
            ]
            lines = total["lines"]["pct"]
            badges.append(badge("front-end coverage", f"{lines:.0f}%", lines))
        rows.append(
            f"| Front end (Vitest + Testing Library) | {count(frontend_tests)} "
            f"| {cells[0]} | {cells[1]} | {cells[2]} "
            "| Lines, branches, functions and statements ≥ 80% |"
        )

    e2e_tests = read_junit(ROOT / "e2e" / "junit.xml")
    if e2e_tests:
        rows.append(
            "| End to end (Playwright: workflows, axe WCAG 2.2 AA, keyboard) "
            f"| {count(e2e_tests)} | – | – | – | Every test passes |"
        )

    if all_tests.total:
        badges.insert(
            0,
            badge(
                "tests",
                f"{all_tests.passed} passed"
                + (f", {all_tests.failed} failed" if all_tests.failed else ""),
                0 if all_tests.failed else 100,
            ),
        )
    if not rows:
        return "", "No test reports found. Run the test suites first.\n"

    table = "\n".join(
        [
            "| Suite | Tests | Lines | Branches | Functions | CI gate |",
            "|---|---|---|---|---|---|",
            *rows,
            "",
        ]
    )
    return " ".join(badges), table


def replace_between(text: str, start: str, end: str, content: str) -> str:
    """Replaces everything between two marker comments."""
    if start not in text or end not in text:
        sys.exit(f"README.md needs {start} and {end} markers")
    before, rest = text.split(start, 1)
    _, after = rest.split(end, 1)
    return f"{before}{start}\n{content}{end}{after}"


def update_readme(badges: str, table: str) -> None:
    """Rewrites the badges at the top and the table under "Test coverage"."""
    stamp = (
        f"_Last updated {date.today():%d %B %Y} from a full local run "
        "(`python scripts/coverage_summary.py --update-readme`). "
        "Every CI run publishes the same table on its summary page._\n"
    )
    text = README.read_text(encoding="utf-8")
    text = replace_between(text, BADGES_START, BADGES_END, f"{badges}\n")
    text = replace_between(text, START, END, f"{badges}\n\n{table}\n{stamp}")
    README.write_text(text, encoding="utf-8")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # the Windows console defaults to cp1252
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--update-readme", action="store_true")
    args = parser.parse_args()
    badges, table = build()
    if args.update_readme:
        update_readme(badges, table)
        print("README.md updated.")
    else:
        print(f"{badges}\n\n{table}")


if __name__ == "__main__":
    main()
