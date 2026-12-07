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
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
BADGE_DIR = ROOT / "docs" / "badges"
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


# Badge colours. White text on each meets WCAG AA (4.5:1), unlike the usual
# light-green badges.
LABEL_COLOUR = "#444444"
GOOD, FAIR, BAD = "#1b6e20", "#4d6b00", "#b71c1c"


def text_width(text: str) -> float:
    """Approximate width in px of `text` in 11px Verdana (the badge font)."""
    widths = {" ": 3.9, ".": 4.0, ",": 4.0, ":": 4.6, "%": 12.0, "-": 4.6}
    total = 0.0
    for char in text:
        if char in widths:
            total += widths[char]
        elif char in "iljt!|'1":
            total += 3.9
        elif char.isupper() or char in "mw":
            total += 7.6
        elif char.isdigit():
            total += 7.0
        else:
            total += 6.3
    return total


def badge_svg(label: str, message: str, colour: str) -> str:
    """A flat two-part badge, like shields.io's, built locally so it shows in
    any Markdown viewer (no external image service)."""
    left = round(text_width(label) + 12)
    right = round(text_width(message) + 12)
    title = escape(f"{label}: {message}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{left + right}" height="20" '
        f'role="img" aria-label="{title}"><title>{title}</title>'
        f'<clipPath id="r"><rect width="{left + right}" height="20" rx="3"/></clipPath>'
        f'<g clip-path="url(#r)">'
        f'<rect width="{left}" height="20" fill="{LABEL_COLOUR}"/>'
        f'<rect x="{left}" width="{right}" height="20" fill="{colour}"/></g>'
        '<g fill="#fff" text-anchor="middle" '
        'font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">'
        f'<text x="{left / 2}" y="14" textLength="{left - 12}">{escape(label)}</text>'
        f'<text x="{left + right / 2}" y="14" textLength="{right - 12}">'
        f"{escape(message)}</text></g></svg>\n"
    )


@dataclass
class Badge:
    slug: str
    label: str
    message: str
    colour: str

    @property
    def markdown(self) -> str:
        return f"![{self.label}: {self.message}](docs/badges/{self.slug}.svg)"


def coverage_badge(slug: str, label: str, value: float) -> Badge:
    colour = GOOD if value >= 90 else FAIR if value >= GATE else BAD
    return Badge(slug, label, f"{value:.0f}%", colour)


#: Badges that do not depend on a test run, written alongside the others.
STATIC_BADGES = [
    Badge("live-demo", "live demo", "Render", "#0b6e5b"),
    Badge("wcag", "WCAG 2.2 AA", "axe clean", GOOD),
]


NO_COVERAGE = ["–", "–", "–"]


def backend_coverage() -> tuple[list[str], Badge | None]:
    """(lines, branches, functions) cells and a badge, from coverage.json."""
    report = ROOT / "backend" / "coverage.json"
    if not report.is_file():
        return NO_COVERAGE, None
    totals = json.loads(report.read_text(encoding="utf-8"))["totals"]
    lines, statements = totals["covered_lines"], totals["num_statements"]
    branches, all_branches = totals["covered_branches"], totals["num_branches"]
    line_pct = percent(lines, statements)
    cells = [
        cell(line_pct, lines, statements),
        cell(percent(branches, all_branches), branches, all_branches),
        "–",  # coverage.py does not measure functions
    ]
    return cells, coverage_badge("backend-coverage", "back-end coverage", line_pct)


def frontend_coverage() -> tuple[list[str], Badge | None]:
    """(lines, branches, functions) cells and a badge, from Vitest's summary."""
    report = ROOT / "frontend" / "coverage" / "coverage-summary.json"
    if not report.is_file():
        return NO_COVERAGE, None
    total = json.loads(report.read_text(encoding="utf-8"))["total"]
    cells = [
        cell(total[key]["pct"], total[key]["covered"], total[key]["total"])
        for key in ("lines", "branches", "functions")
    ]
    line_pct = total["lines"]["pct"]
    return cells, coverage_badge("frontend-coverage", "front-end coverage", line_pct)


def build() -> tuple[list[Badge], str]:
    """Returns (badges, table)."""
    rows: list[str] = []
    badges: list[Badge] = []
    all_tests = Tests(0, 0, 0)

    def count(tests: Tests | None) -> str:
        if tests is None:
            return "–"
        all_tests.total += tests.total
        all_tests.failed += tests.failed
        all_tests.skipped += tests.skipped
        return tests.describe()

    backend_cells, badge = backend_coverage()
    backend_tests = read_junit(ROOT / "backend" / "junit.xml")
    if badge or backend_tests:
        badges += [badge] if badge else []
        rows.append(
            f"| Back end (pytest: unit + integration) | {count(backend_tests)} "
            f"| {' | '.join(backend_cells)} | Total (lines + branches) ≥ 80% |"
        )

    frontend_cells, badge = frontend_coverage()
    frontend_tests = read_junit(ROOT / "frontend" / "junit.xml")
    if badge or frontend_tests:
        badges += [badge] if badge else []
        rows.append(
            f"| Front end (Vitest + Testing Library) | {count(frontend_tests)} "
            f"| {' | '.join(frontend_cells)} "
            "| Lines, branches, functions and statements ≥ 80% |"
        )

    e2e_tests = read_junit(ROOT / "e2e" / "junit.xml")
    if e2e_tests:
        rows.append(
            "| End to end (Playwright: workflows, axe WCAG 2.2 AA, keyboard) "
            f"| {count(e2e_tests)} | – | – | – | Every test passes |"
        )

    if all_tests.total:
        message = f"{all_tests.passed} passed"
        if all_tests.failed:
            message += f", {all_tests.failed} failed"
        badges.insert(
            0, Badge("tests", "tests", message, BAD if all_tests.failed else GOOD)
        )
    if not rows:
        return [], "No test reports found. Run the test suites first.\n"

    table = "\n".join(
        [
            "| Suite | Tests | Lines | Branches | Functions | CI gate |",
            "|---|---|---|---|---|---|",
            *rows,
            "",
        ]
    )
    return badges, table


def replace_between(text: str, start: str, end: str, content: str) -> str:
    """Replaces everything between two marker comments."""
    if start not in text or end not in text:
        sys.exit(f"README.md needs {start} and {end} markers")
    before, rest = text.split(start, 1)
    _, after = rest.split(end, 1)
    return f"{before}{start}\n{content}{end}{after}"


def write_badges(badges: list[Badge]) -> None:
    """Writes docs/badges/<slug>.svg for each badge, plus the static ones."""
    BADGE_DIR.mkdir(parents=True, exist_ok=True)
    for item in [*badges, *STATIC_BADGES]:
        svg = badge_svg(item.label, item.message, item.colour)
        (BADGE_DIR / f"{item.slug}.svg").write_text(svg, encoding="utf-8")


def update_readme(badges: list[Badge], table: str) -> None:
    """Writes the badge images, then rewrites the badges at the top of the
    README and the table under "Test coverage"."""
    write_badges(badges)
    line = " ".join(item.markdown for item in badges)
    stamp = (
        f"_Last updated {date.today():%d %B %Y} from a full local run "
        "(`python scripts/coverage_summary.py --update-readme`). "
        "Every CI run publishes the same table on its summary page._\n"
    )
    text = README.read_text(encoding="utf-8")
    text = replace_between(text, BADGES_START, BADGES_END, f"{line}\n")
    text = replace_between(text, START, END, f"{line}\n\n{table}\n{stamp}")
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
        # For CI run summaries: just the table (relative badge images do not
        # resolve on the summary page).
        print(table)


if __name__ == "__main__":
    main()
