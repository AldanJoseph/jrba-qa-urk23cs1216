
# AI-assisted (ChatGPT), checked by me
# Metrics tests using the supplied sample files.
# Expected values follow the assessment PDF.
# Includes temporary file and console output verification.

from pathlib import Path

import pytest
import qa_metrics as qm

pytestmark = pytest.mark.metrics

SAMPLE = Path(__file__).resolve().parents[1] / "sample_data"


def test_sample_junit():
    counts = qm.parse_junit(SAMPLE / "results_sample.xml")

    assert counts == {
        "total": 40,
        "passed": 33,
        "failed": 2,
        "errors": 1,
        "skipped": 1,
        "xfailed": 3,
    }

    assert qm.pass_rate(counts) == 91.7


def test_sample_bug_summary():
    bugs = qm.load_bugs(SAMPLE / "bugs_sample.csv")

    assert qm.bug_summary(bugs) == {
        "total": 9,
        "open": 5,
        "open_by_severity": {
            "Critical": 1,
            "Major": 2,
            "Minor": 1,
            "Trivial": 1,
        },
        "by_priority": {
            "P1": 3,
            "P2": 4,
            "P3": 2,
        },
    }


def test_sample_coverage_and_decision():
    coverage, missing = qm.requirement_coverage(
        SAMPLE / "traceability_sample.csv"
    )

    assert coverage == 84.6
    assert missing == ["R11", "R12"]

    counts = qm.parse_junit(SAMPLE / "results_sample.xml")
    summary = qm.bug_summary(
        qm.load_bugs(SAMPLE / "bugs_sample.csv")
    )

    decision, reasons = qm.exit_decision(
        counts, summary, coverage
    )

    assert decision == "NO-GO"
    assert len(reasons) == 3


def test_temporary_junit(tmp_path):
    path = tmp_path / "results.xml"

    path.write_text(
        '<testsuite>'
        '<testcase name="pass"/>'
        '<testcase name="fail"><failure/></testcase>'
        '<testcase name="error"><error/></testcase>'
        '<testcase name="skip"><skipped/></testcase>'
        '<testcase name="xfail">'
        '<skipped type="pytest.xfail"/>'
        '</testcase>'
        '</testsuite>',
        encoding="utf-8",
    )

    counts = qm.parse_junit(path)

    assert counts == {
        "total": 5,
        "passed": 1,
        "failed": 1,
        "errors": 1,
        "skipped": 1,
        "xfailed": 1,
    }

    assert qm.pass_rate(counts) == 33.3


def test_main_output(capsys):
    result = qm.main([
        str(SAMPLE / "results_sample.xml"),
        str(SAMPLE / "bugs_sample.csv"),
        str(SAMPLE / "traceability_sample.csv"),
    ])

    output = capsys.readouterr().out

    assert result == 0
    assert (
        "Tests: 40 (passed 33, failed 2, errors 1, "
        "skipped 1, xfailed 3)"
    ) in output

    assert "Pass rate: 91.7%" in output

    assert (
        "Bugs: 9 logged, 5 open "
        "(Critical 1, Major 2, Minor 1, Trivial 1)"
    ) in output

    assert "Priority: P1 3, P2 4, P3 2" in output

    assert (
        "Requirement coverage: 84.6% (missing: R11, R12)"
    ) in output

    assert "Decision: NO-GO" in output
    assert " - 1 open Critical bug(s)" in output
    assert " - requirement coverage 84.6%" in output
    assert " - pass rate 91.7%" in output
