"""Check the GFF3 conformance suite and score a validator against it.

Standard library only. Without options it checks the suite itself: the files
are what scripts/make_conformance.py generates (byte for byte), and the
manifest is consistent (every file exists, an invalid case has exactly one
error rule, a valid case has none, and in this repository every implemented
catalogue rule has a case).

Then, optionally, it runs a validator over every case and prints a table:

    # gff3-validator's JSON report: compares every finding (rule, level, line)
    python scripts/check_conformance.py --gff3-validate gff3-validate

    # any other tool: compares only the exit status (valid: 0, invalid: configured rejection codes)
    python scripts/check_conformance.py --command 'gt gff3validator {file}'

In the generic mode ``{file}`` is replaced by the case file and ``{genome}``,
if present, by the genome FASTA; cases that need a genome are skipped when the
command has no ``{genome}``, and cases with validator options (FHGFF3 header
modes) or that depend on FHGFF3 header support (``headers``) are always skipped.
In the gff3-validator mode, ``headers: checked`` cases run only when the
FAIR-bioHeaders toolkit with FHGFF3 support is importable here (the headers
extra), and ``headers: unavailable`` cases only when it is not. ``--status spec`` scores only the cases the GFF3
1.26 text settles. The exit status is 1 if any check or case fails.

Profile cases (the manifest's ``profile_cases``, status ``extension:PROFILE``)
are scored only in the gff3-validator mode, with ``--profile``: the exit status
(0 for a compliant file), the core findings and the profile findings. The
generic mode ignores them, as any core-only consumer can.
"""

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT / "conformance"
GENERATOR = ROOT / "scripts" / "make_conformance.py"
CATALOGUE = ROOT / "rules" / "catalogue.yaml"
PROFILES = ROOT / "profiles"
GENERATED = ("valid", "invalid", "genomes", "profiles")
OPTIONS = {"require_header": "--require-header", "no_header": "--no-header"}


def header_support():
    """Whether FHGFF3 header checks can run (the headers extra is installed)."""
    try:
        import bioheaders
        import bioheaders.gff3  # noqa: F401
    except ImportError:
        return False
    return hasattr(bioheaders, "FHGFF3_SCHEMA")


def parse_release(text):
    match = re.match(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return tuple(int(part) for part in match.groups()) if match else None


# Single copy of the boundary at which the toolkit adopted the R4
# canonical-base64 rule (issue #48; measured between 0.12.0 and 0.13.1, there
# is no 0.13.0 on PyPI). make_conformance.py and tests/test_header.py import
# this instead of restating it.
R4_CANONICAL_SINCE = (0, 13, 1)


def toolkit_release():
    """The installed fair-bioheaders release as a tuple, or None if absent.

    ``findings_if`` branches key on this. A version that IS installed but
    does not parse (e.g. ``0.15.dev0``) raises instead of silently scoring
    the base findings — the same loud-failure fix #49 made in
    ``tests/test_header.py``.
    """
    from importlib import metadata

    try:
        text = metadata.version("fair-bioheaders")
    except metadata.PackageNotFoundError:
        return None
    release = parse_release(text)
    if release is None:
        raise ValueError(f"unparseable fair-bioheaders version: {text!r}")
    return release


def case_findings(case):
    """Findings expected under the toolkit generation of THIS interpreter.

    The branch with the highest ``toolkit_min`` at or below the installed
    release wins; without an installed toolkit the base findings stand
    (headers-checked cases skip in that situation anyway). In
    ``--gff3-validate`` mode the CLI under test must live in the same Python
    environment as this script (the repository CI and the measured lanes of
    issue #48 do), because the expectation is selected here, not asked from
    the CLI.
    """
    release = toolkit_release()
    if release is not None:
        matched = []
        for branch in case.get("findings_if", ()):
            minimum = parse_release(branch["toolkit_min"])
            if minimum is not None and release >= minimum:
                matched.append((minimum, branch["findings"]))
        if matched:
            return max(matched, key=lambda m: m[0])[1]
    return case["findings"]


def header_skip(case, supported):
    """A skip reason when ``case`` assumes the other header-support state."""
    wanted = case.get("headers")
    if wanted == "checked" and not supported:
        return "needs FHGFF3 header support (the headers extra)"
    if wanted == "unavailable" and supported:
        return "assumes no FHGFF3 header support"
    return None


# -- the suite itself ------------------------------------------------------


def generated_files(directory):
    files = {}
    for name in GENERATED:
        for path in sorted((directory / name).rglob("*")):
            if path.is_file():
                files[path.relative_to(directory).as_posix()] = path.read_bytes()
    manifest = directory / "manifest.json"
    if manifest.is_file():
        files["manifest.json"] = manifest.read_bytes()
    return files


def check_up_to_date(suite):
    """Regenerate the suite in a temporary directory and compare bytes."""
    with tempfile.TemporaryDirectory() as temporary:
        result = subprocess.run(
            [sys.executable, str(GENERATOR), "--output", temporary],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            return [f"generator failed: {result.stderr.strip()}"]
        expected = generated_files(Path(temporary))
    actual = generated_files(suite)
    problems = [f"{name}: missing" for name in sorted(expected.keys() - actual.keys())]
    problems += [
        f"{name}: not produced by the generator"
        for name in sorted(actual.keys() - expected.keys())
    ]
    problems += [
        f"{name}: differs from the generator output (rerun make_conformance.py)"
        for name in sorted(expected.keys() & actual.keys())
        if expected[name] != actual[name]
    ]
    return problems


def implemented_rules():
    """Implemented rule ids from rules/catalogue.yaml, or None if unavailable."""
    try:
        import yaml
    except ImportError:
        return None
    if not CATALOGUE.is_file():
        return None
    data = yaml.safe_load(CATALOGUE.read_text(encoding="utf-8"))
    return {rule["id"] for rule in data["rules"] if rule["status"] == "implemented"}


def profile_rules():
    """{profile id: implemented profile rules and raised core rules} from
    profiles/*.yaml, or None if unavailable."""
    try:
        import yaml
    except ImportError:
        return None
    if not PROFILES.is_dir():
        return None
    found = {}
    for path in sorted(PROFILES.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        rules = {r["id"] for r in data["rules"] if r["status"] == "implemented"}
        rules |= {change["rule"] for change in data.get("levels") or ()}
        found[data["id"]] = rules
    return found


def check_manifest(suite, manifest):
    problems = []
    statuses = set(manifest["statuses"])
    seen = set()
    for case in manifest["cases"]:
        name = case["id"]
        if name in seen:
            problems.append(f"{name}: duplicate id")
        seen.add(name)
        for key in ("file", "genome"):
            if key in case and not (suite / case[key]).is_file():
                problems.append(f"{name}: {key} {case[key]} is missing")
        if case["status"] not in statuses:
            problems.append(f"{name}: unknown status {case['status']}")
        if (case["status"] == "proposed") != ("open_question" in case):
            problems.append(f"{name}: open_question goes with status proposed")
        errors = {x["rule"] for x in case["findings"] if x["level"] == "error"}
        if case["expected"] == "invalid" and errors != {case["rule"]}:
            problems.append(f"{name}: an invalid case has exactly its rule as error")
        if case["expected"] == "valid" and errors:
            problems.append(f"{name}: a valid case has error findings")
        for branch in case.get("findings_if", ()):
            if parse_release(branch.get("toolkit_min")) is None:
                problems.append(f"{name}: findings_if needs a parseable toolkit_min")
            berrors = {
                x["rule"] for x in branch.get("findings", ()) if x["level"] == "error"
            }
            if case["expected"] == "invalid" and len(berrors) != 1:
                problems.append(
                    f"{name}: a findings_if branch has exactly one error rule"
                )
            if case["expected"] == "valid" and berrors:
                problems.append(
                    f"{name}: a valid case has error findings in findings_if"
                )
        mins = [b.get("toolkit_min") for b in case.get("findings_if", ())]
        if len(mins) != len(set(mins)):
            problems.append(f"{name}: duplicate toolkit_min in findings_if")
        if case["file"].split("/")[0] != case["expected"]:
            problems.append(f"{name}: file is not in {case['expected']}/")
    implemented = implemented_rules()
    if implemented is not None:
        covered = {case["rule"] for case in manifest["cases"]}
        for rule in sorted(implemented - covered):
            problems.append(f"implemented rule {rule} has no case")
    problems += check_profile_cases(suite, manifest, statuses, seen)
    return problems


def check_profile_cases(suite, manifest, statuses, seen):
    problems = []
    profiles = manifest.get("profiles", {})
    for case in manifest.get("profile_cases", []):
        name = case["id"]
        if name in seen:
            problems.append(f"{name}: duplicate id")
        seen.add(name)
        for key in ("file", "genome"):
            if key in case and not (suite / case[key]).is_file():
                problems.append(f"{name}: {key} {case[key]} is missing")
        if case["profile"] not in profiles:
            problems.append(f"{name}: unknown profile {case['profile']}")
        if case["status"] not in statuses or case["status"] != (
            f"extension:{case['profile']}"
        ):
            problems.append(f"{name}: status must be extension:{case['profile']}")
        if case.get("findings_if"):
            problems.append(f"{name}: findings_if does not apply to profile cases")
        if case["expected"] != "valid" or any(
            x["level"] == "error" for x in case["findings"]
        ):
            problems.append(f"{name}: a profile case is valid GFF3")
        errors = {x["rule"] for x in case["profile_findings"] if x["level"] == "error"}
        if case["expected_profile"] == "not-compliant" and errors != {case["rule"]}:
            problems.append(
                f"{name}: a non-compliant case has exactly its rule as error"
            )
        if case["expected_profile"] == "compliant" and errors:
            problems.append(f"{name}: a compliant case has profile errors")
    found = profile_rules()
    if found is not None:
        for profile, rules in sorted(found.items()):
            covered = {
                case["rule"]
                for case in manifest.get("profile_cases", [])
                if case["profile"] == profile
            }
            for rule in sorted(rules - covered):
                problems.append(f"profile {profile}: rule {rule} has no case")
    return problems


# -- running validators ----------------------------------------------------


def run(command, timeout):
    try:
        return subprocess.run(
            command, capture_output=True, text=True, timeout=timeout, errors="replace"
        )
    except subprocess.TimeoutExpired:
        return None


def finding_key(finding):
    return (finding["rule"], finding["level"], finding["line"])


def show(findings):
    return ", ".join(
        f"{rule}/{level}@{'-' if line is None else line}"
        for rule, level, line in sorted(findings, key=lambda x: (x[0], x[2] or 0))
    )


def score_json(suite, case, base, timeout):
    """gff3-validator adapter: exit status and every (rule, level, line)."""
    reason = header_skip(case, header_support())
    if reason:
        return "skip", "", reason
    command = list(base) + ["--format", "json"]
    if "profile" in case:
        command += ["--profile", case["profile"]]
    if "genome" in case:
        command += ["--genome", str(suite / case["genome"])]
    for option, value in case.get("options", {}).items():
        if value:
            command.append(OPTIONS[option])
    command.append(str(suite / case["file"]))
    result = run(command, timeout)
    if result is None:
        return "fail", "?", "timed out"
    if result.returncode not in (0, 1):
        return "fail", "?", f"exit {result.returncode}: {result.stderr.strip()[:200]}"
    try:
        report = json.loads(result.stdout)
    except ValueError:
        return "fail", "?", "output is not JSON"
    details = []
    if "profile" in case:
        got = "compliant" if result.returncode == 0 else "not-compliant"
        wanted = case["expected_profile"]
        if not report["valid"]:
            details.append("not valid GFF3")
        profile = report.get("profile") or {}
        pairs = [
            ("", case["findings"], report["findings"]),
            ("profile: ", case["profile_findings"], profile.get("findings", [])),
        ]
    else:
        got = "valid" if result.returncode == 0 else "invalid"
        wanted = case["expected"]
        pairs = [("", case_findings(case), report["findings"])]
    if got != wanted:
        details.append(f"exit {result.returncode}")
    for label, wanted_findings, got_findings in pairs:
        expected = Counter(finding_key(x) for x in wanted_findings)
        actual = Counter(finding_key(x) for x in got_findings)
        if actual != expected:
            missing, extra = expected - actual, actual - expected
            if missing:
                details.append(label + "missing " + show(missing.elements()))
            if extra:
                details.append(label + "unexpected " + show(extra.elements()))
    return ("fail" if details else "pass"), got, "; ".join(details)


def score_exit(suite, case, template, timeout, invalid_exits=(1,)):
    """Generic adapter: exit status with explicit validation rejection codes."""
    if case.get("options"):
        return "skip", "", "needs validator options"
    if case.get("headers"):
        return "skip", "", "depends on FHGFF3 header support"
    if "genome" in case and "{genome}" not in template:
        return "skip", "", "needs a genome ({genome} not in the command)"
    values = {"file": str(suite / case["file"])}
    if "genome" in case:
        values["genome"] = str(suite / case["genome"])
    parts = shlex.split(template)
    if "genome" not in case:
        kept = []
        for part in parts:
            if "{genome}" in part:
                if part == "{genome}" and kept and kept[-1].startswith("-"):
                    kept.pop()
                continue
            kept.append(part)
        parts = kept
    command = [part.format(**values) for part in parts]
    result = run(command, timeout)
    if result is None:
        return "fail", "?", "timed out"
    output = result.stderr + result.stdout
    if (
        result.returncode < 0
        or result.returncode in (126, 127)
        or result.returncode not in (0, *invalid_exits)
        or "Traceback (most recent call last):" in output
    ):
        return "fail", "?", f"validator execution failed (exit {result.returncode})"
    got = "valid" if result.returncode == 0 else "invalid"
    detail = ""
    if got == "valid" and case["expected"] == "invalid":
        detail = "accepted (exit 0)"
    elif got != case["expected"]:
        lines = (result.stderr + result.stdout).strip().splitlines()
        errors = [line for line in lines if "error" in line.lower()]
        detail = (errors or lines or [f"exit {result.returncode}"])[0]
        detail = detail.replace(str(suite / case["file"]), "FILE")
        detail = detail.replace(command[0], Path(command[0]).name)[:160]
    return ("pass" if got == case["expected"] else "fail"), got, detail


def table(rows, markdown):
    header = ("case", "status", "expected", "got", "result", "detail")
    if markdown:
        lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
        for row in rows:
            cells = [str(cell).replace("|", "\\|") for cell in row]
            lines.append("| " + " | ".join(cells) + " |")
        return "\n".join(lines)
    widths = [max(len(str(row[i])) for row in rows + [header]) for i in range(5)]
    lines = []
    for row in [header] + rows:
        cells = [str(cell).ljust(widths[i]) for i, cell in enumerate(row[:5])]
        lines.append("  ".join(cells + [str(row[5])]).rstrip())
    return "\n".join(lines)


def summary(rows):
    by_status = {}
    for row in rows:
        by_status.setdefault(row[1], Counter())[row[4]] += 1
    total = Counter(row[4] for row in rows)
    parts = [
        f"{status}: {counts['pass']}/{counts['pass'] + counts['fail']} passed"
        + (f", {counts['skip']} skipped" if counts["skip"] else "")
        for status, counts in sorted(by_status.items())
    ]
    scored = total["pass"] + total["fail"]
    return (
        f"{total['pass']}/{scored} cases passed, {total['fail']} failed, "
        f"{total['skip']} skipped ({'; '.join(parts)})"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Check the GFF3 conformance suite and score a validator."
    )
    parser.add_argument("--suite", default=str(SUITE), help="conformance directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--gff3-validate",
        metavar="COMMAND",
        help="gff3-validator command (for example 'gff3-validate' or "
        "'poetry run gff3-validate'); compares the JSON findings",
    )
    mode.add_argument(
        "--command",
        metavar="TEMPLATE",
        help="any validator, with {file} (and optionally {genome}); compares "
        "the exit status only",
    )
    parser.add_argument(
        "--status",
        action="append",
        help="score only cases with this status (repeatable): spec, proposed, "
        "extension:fhgff3, extension:insdc, extension:agbiodata",
    )
    parser.add_argument(
        "--skip-compressed", action="store_true", help="skip gzip and BGZF cases"
    )
    parser.add_argument(
        "--no-suite-check",
        action="store_true",
        help="do not regenerate the suite or check the manifest",
    )
    parser.add_argument("--markdown", action="store_true", help="Markdown table")
    parser.add_argument(
        "--invalid-exit",
        type=int,
        action="append",
        help="generic rejection exit code (repeatable; default: 1)",
    )
    parser.add_argument("--timeout", type=float, default=60, help="seconds per case")
    parser.add_argument(
        "--jobs",
        type=int,
        default=os.cpu_count() or 1,
        help="cases run in parallel (default: number of CPUs)",
    )
    args = parser.parse_args(argv)

    invalid_exits = args.invalid_exit or [1]
    if any(code <= 0 or code in (126, 127) for code in invalid_exits):
        parser.error("--invalid-exit must be positive and cannot be 126 or 127")
    suite = Path(args.suite)
    manifest = json.loads((suite / "manifest.json").read_text(encoding="utf-8"))
    failed = False
    if not args.no_suite_check:
        problems = []
        if suite.resolve() == SUITE.resolve():
            problems += check_up_to_date(suite)
        problems += check_manifest(suite, manifest)
        for problem in problems:
            print(f"suite: {problem}", file=sys.stderr)
        cases = manifest["cases"]
        print(
            f"suite: {len(cases)} cases, {len(manifest['rules'])} rules, "
            f"{len(manifest.get('profile_cases', []))} profile cases"
            + (": OK" if not problems else f": {len(problems)} problems"),
            file=sys.stderr,
        )
        failed = bool(problems)

    if not (args.gff3_validate or args.command):
        return 1 if failed else 0
    candidates = list(manifest["cases"])
    if args.gff3_validate:
        candidates += manifest.get("profile_cases", [])
    cases = [
        case for case in candidates if not args.status or case["status"] in args.status
    ]

    def score(case):
        if args.skip_compressed and case.get("compression"):
            return "skip", "", "compressed"
        if args.gff3_validate:
            base = shlex.split(args.gff3_validate)
            return score_json(suite, case, base, args.timeout)
        return score_exit(suite, case, args.command, args.timeout, invalid_exits)

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = list(pool.map(score, cases))
    rows = [
        (
            case["id"],
            case["status"],
            case.get("expected_profile", case["expected"]),
            got,
            outcome,
            detail,
        )
        for case, (outcome, got, detail) in zip(cases, results)
    ]
    print(table(rows, args.markdown))
    print()
    print(summary(rows))
    if any(row[4] == "fail" for row in rows):
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    sys.exit(main())
