
# AI-assisted (ChatGPT), checked by me
# QA metrics for SeatBook 1.0.
# Uses Python standard library only.
# Calculations follow Task 4 and SRS exit criteria.

import csv
import sys
import xml.etree.ElementTree as ET

REQUIREMENTS = [f"R{i}" for i in range(1, 14)]


def parse_junit(path):
    counts = {
        "total": 0,
        "passed": 0,
        "failed": 0,
        "errors": 0,
        "skipped": 0,
        "xfailed": 0,
    }

    root = ET.parse(path).getroot()

    for case in root.iter("testcase"):
        counts["total"] += 1

        if case.find("failure") is not None:
            counts["failed"] += 1
        elif case.find("error") is not None:
            counts["errors"] += 1
        elif any(
            item.get("type") == "pytest.xfail"
            for item in case.findall("skipped")
        ):
            counts["xfailed"] += 1
        elif case.find("skipped") is not None:
            counts["skipped"] += 1
        else:
            counts["passed"] += 1

    return counts


def pass_rate(counts):
    denominator = (
        counts["passed"]
        + counts["failed"]
        + counts["errors"]
    )

    if denominator == 0:
        return 0.0

    return round(100 * counts["passed"] / denominator, 1)


def load_bugs(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return [
            {
                key.strip(): (value or "").strip()
                for key, value in row.items()
                if key is not None
            }
            for row in csv.DictReader(file)
        ]


def bug_summary(bugs):
    summary = {
        "total": len(bugs),
        "open": 0,
        "open_by_severity": {
            "Critical": 0,
            "Major": 0,
            "Minor": 0,
            "Trivial": 0,
        },
        "by_priority": {
            "P1": 0,
            "P2": 0,
            "P3": 0,
        },
    }

    for bug in bugs:
        status = bug.get("status", "").strip().lower()
        severity = bug.get("severity", "").strip().title()
        priority = bug.get("priority", "").strip().upper()

        if status in ("open", "reopened"):
            summary["open"] += 1

            if severity in summary["open_by_severity"]:
                summary["open_by_severity"][severity] += 1

        if priority in summary["by_priority"]:
            summary["by_priority"][priority] += 1

    return summary


def requirement_coverage(path, requirements=REQUIREMENTS):
    covered = set()

    with open(path, encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            row = {
                key.strip(): (value or "").strip()
                for key, value in row.items()
                if key is not None
            }

            requirement = row.get("requirement", "").upper()
            test_case = row.get("test_case", "")

            if requirement and test_case:
                covered.add(requirement)

    missing = [
        req for req in requirements
        if req.strip().upper() not in covered
    ]

    if not requirements:
        return 0.0, missing

    percentage = round(
        100 * (len(requirements) - len(missing))
        / len(requirements),
        1,
    )

    return percentage, missing


def exit_decision(counts, summary, coverage_pct):
    reasons = []

    critical = summary["open_by_severity"]["Critical"]
    major = summary["open_by_severity"]["Major"]
    rate = pass_rate(counts)

    if critical > 0:
        reasons.append(
            f"{critical} open Critical bug(s) \u2013 must be 0"
        )

    if major > 2:
        reasons.append(
            f"{major} open Major bug(s) \u2013 must be at most 2"
        )

    if coverage_pct != 100.0:
        reasons.append(
            f"requirement coverage {coverage_pct:.1f}%"
            " \u2013 must be 100%"
        )

    if rate < 95.0:
        reasons.append(
            f"pass rate {rate:.1f}%"
            " \u2013 must be at least 95%"
        )

    return ("NO-GO", reasons) if reasons else ("GO", [])


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    if len(argv) != 3:
        print(
            "Usage: python qa_metrics.py "
            "<results.xml> <bugs.csv> <traceability.csv>"
        )
        return 1

    results_path, bugs_path, traceability_path = argv

    counts = parse_junit(results_path)
    summary = bug_summary(load_bugs(bugs_path))
    coverage, missing = requirement_coverage(traceability_path)

    decision, reasons = exit_decision(
        counts, summary, coverage
    )

    severity = summary["open_by_severity"]
    priority = summary["by_priority"]

    print(
        f"Tests: {counts['total']} "
        f"(passed {counts['passed']}, "
        f"failed {counts['failed']}, "
        f"errors {counts['errors']}, "
        f"skipped {counts['skipped']}, "
        f"xfailed {counts['xfailed']})"
    )

    print(f"Pass rate: {pass_rate(counts):.1f}%")

    print(
        f"Bugs: {summary['total']} logged, "
        f"{summary['open']} open "
        f"(Critical {severity['Critical']}, "
        f"Major {severity['Major']}, "
        f"Minor {severity['Minor']}, "
        f"Trivial {severity['Trivial']})"
    )

    print(
        f"Priority: P1 {priority['P1']}, "
        f"P2 {priority['P2']}, "
        f"P3 {priority['P3']}"
    )

    missing_text = ", ".join(missing) if missing else "none"

    print(
        f"Requirement coverage: {coverage:.1f}% "
        f"(missing: {missing_text})"
    )

    print(f"Decision: {decision}")

    for reason in reasons:
        print(f" - {reason}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
