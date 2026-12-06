"""The conformance suite (conformance/) is up to date and the engine passes it.

CI also runs scripts/check_conformance.py against the installed CLI; this
test runs the same comparison in-process so that it is quick locally.
"""

import importlib.util
import json
from collections import Counter
from pathlib import Path

import pytest

from gff3_validator import header, validate

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "conformance"
MANIFEST = json.loads((SUITE / "manifest.json").read_text(encoding="utf-8"))
HEADER_MODES = {"require_header": "require", "no_header": "skip"}


def load_checker():
    path = ROOT / "scripts" / "check_conformance.py"
    spec = importlib.util.spec_from_file_location("check_conformance", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_suite_is_up_to_date_and_consistent():
    checker = load_checker()
    assert checker.check_up_to_date(SUITE) == []
    assert checker.check_manifest(SUITE, MANIFEST) == []


def header_marks(case):
    return [pytest.mark.headers] if case.get("headers") == "checked" else []


@pytest.mark.parametrize(
    "case",
    [pytest.param(c, id=c["id"], marks=header_marks(c)) for c in MANIFEST["cases"]],
)
def test_engine_passes_case(case):
    # Header cases run with the real toolkit (marked); the others as if it
    # were absent, so "headers: unavailable" cases always apply here.
    reason = load_checker().header_skip(case, header.toolkit_supports_fhgff3())
    if reason:
        pytest.skip(reason)
    options = {}
    if "genome" in case:
        options["genome"] = str(SUITE / case["genome"])
    for option, value in case.get("options", {}).items():
        if value:
            options["header_mode"] = HEADER_MODES[option]
    report = validate(SUITE / case["file"], **options)
    actual = Counter((x.rule, x.level, x.line) for x in report.findings)
    # findings_if: a frozen fixture scores under its generation branch when a
    # newer toolkit is installed (issue #48); the checker owns that selection.
    expected = Counter(
        (x["rule"], x["level"], x["line"]) for x in load_checker().case_findings(case)
    )
    assert actual == expected
    assert report.valid == (case["expected"] == "valid")


def test_findings_if_branch_selection(monkeypatch):
    # CI otherwise only ever takes the installed-generation branch; pin the
    # selection rule for every generation directly (issue #48 review).
    checker = load_checker()
    case = next(c for c in MANIFEST["cases"] if c["id"] == "hdr-009-stale-genome")
    base, branch = case["findings"], case["findings_if"][0]["findings"]
    assert [x["rule"] for x in base] == ["HDR-009"]
    assert [x["rule"] for x in branch] == ["HDR-007"]
    for release, expected in (
        ((0, 12, 0), base),
        (checker.R4_CANONICAL_SINCE, branch),
        ((0, 14, 0), branch),
        ((99, 0, 0), branch),
        (None, base),
    ):
        monkeypatch.setattr(checker, "toolkit_release", lambda: release)
        assert checker.case_findings(case) == expected, release


def test_findings_if_highest_branch_wins(monkeypatch):
    checker = load_checker()
    case = {
        "findings": [{"rule": "A", "level": "error", "line": None}],
        "findings_if": [
            {
                "toolkit_min": "0.13.1",
                "findings": [{"rule": "B", "level": "error", "line": None}],
            },
            {
                "toolkit_min": "0.9.0",
                "findings": [{"rule": "C", "level": "error", "line": None}],
            },
        ],
    }
    monkeypatch.setattr(checker, "toolkit_release", lambda: (0, 14, 0))
    assert checker.case_findings(case)[0]["rule"] == "B"
    monkeypatch.setattr(checker, "toolkit_release", lambda: (0, 10, 0))
    assert checker.case_findings(case)[0]["rule"] == "C"


def test_unparseable_installed_version_raises(monkeypatch):
    # A present-but-odd toolkit version (e.g. a dev release) must not silently
    # score the base branch (issue #48 review; mirrors #49's test_header fix).
    checker = load_checker()
    from importlib import metadata

    monkeypatch.setattr(metadata, "version", lambda name: "0.15.dev0", raising=False)
    with pytest.raises(ValueError, match="unparseable"):
        checker.toolkit_release()
