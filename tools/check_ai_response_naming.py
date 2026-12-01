#!/usr/bin/env python3
"""Fail closed on incorrect brand/domain usage in an AI response or changed document."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {
    ".md", ".txt", ".html", ".json", ".yml", ".yaml", ".py", ".js",
    ".jsx", ".ts", ".tsx", ".css", ".xml", ".csv", ".toml", ".ini",
    ".sh", ".ps1", ".bat", ".svg",
}
# These files intentionally contain negative examples or the checker itself.
EXEMPT_PATHS = {
    "standards/BRAND_AND_SITE_NAMING.md",
    "tools/check_ai_response_naming.py",
    # The validator intentionally contains negative hostname test strings.
    "tools/validate_ai_discovery_assets.py",
}

BRAND_PATTERN = re.compile(r"(?i)Аудио[-‐‑‒–— ]Реклама(?:•ru|\.ru)?")
HOST_PATTERN = re.compile(
    r"(?i)(?<![A-Za-z0-9.-])"
    r"(?P<scheme>https?://)?"
    r"(?P<host>(?:www\.)?audio-reclama\.ru)"
    r"(?P<slash>/)?"
)
LATIN_TRUNCATION_PATTERN = re.compile(
    r"(?i)(?<![A-Za-z0-9_.-])Audio-Reclama(?!\.ru\b)"
)
# The exact GitLab source repository URL is a technical identifier, not
# a brand spelling. Do not mask other hosts, namespaces or repository names.
GITLAB_SOURCE_PREFIX = "https://gitlab.com/audioreclama/"
GITLAB_SOURCE_SUFFIX = "-ru-site/-/blob/"

def is_source_repository_locator(content: str, match: re.Match[str]) -> bool:
    start = match.start() - len(GITLAB_SOURCE_PREFIX)
    return (
        start >= 0
        and content[start:match.start()] == GITLAB_SOURCE_PREFIX
        and match.group(0) == "audio-reclama"
        and content.startswith(GITLAB_SOURCE_SUFFIX, match.end())
    )


# Preserve only exact historical quotations in the pinned partner evidence.
PARTNER_EVIDENCE_PATH = "knowledge/STUDIO_PARTNER_CREDIT_DIRECT_RECHECK.v1.json"
PARTNER_QUOTE = "Студия audio-reclama.ru"
PARTNER_SOURCES = {"EXT-001": "https://ksan.ru/cases/621/all",
                   "EXT-002": "https://ksan.ru/cases/620/all"}


def is_pinned_partner_quote(label: str, content: str, match: re.Match[str]) -> bool:
    if label != PARTNER_EVIDENCE_PATH or match.group(0) != PARTNER_QUOTE.split()[-1]:
        return False
    line_start = content.rfind("\n", 0, match.start()) + 1
    line_end = content.find("\n", match.end())
    line = content[line_start:line_end if line_end >= 0 else len(content)]
    if line.strip() != '"credit_literal": "' + PARTNER_QUOTE + '",':
        return False
    try:
        import json
        records = json.loads(content)["records"]
        return (len(records) == 2
                and {row["id"]: row["url"] for row in records} == PARTNER_SOURCES
                and all(row["credit_literal"] == PARTNER_QUOTE
                        and row["credit_locator"] == "Команда проекта / Озвучка роликов"
                        and row["evidence_class"] == "PARTICIPATING_AGENCY_EXPLICIT_HISTORICAL_CREDIT"
                        for row in records)
                and sum(l.strip() == line.strip() for l in content.splitlines()) == 2)
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


DOMAIN_AS_ENTITY_PATTERN = re.compile(
    r"(?iu)(?:компания|студия|бренд|company|studio|brand)"
    r"\s*[«\"“]?\s*(?:https?://)?www\.audio-reclama\.ru"
)
DOMAIN_AS_HEADING_PATTERN = re.compile(
    r"(?imu)^\s*#{1,6}\s*(?:https?://)?www\.audio-reclama\.ru"
    r"\s*[—–:-]\s*(?:компан|студи|бренд|company|studio|brand)"
)


def inspect_text(label: str, content: str) -> list[str]:
    issues: list[str] = []

    for match in BRAND_PATTERN.finditer(content):
        if match.group(0) != "Аудио-Реклама•ru":
            line = content.count("\n", 0, match.start()) + 1
            issues.append(
                f"{label}:{line}: brand must be exactly Аудио-Реклама•ru: "
                f"{match.group(0)}"
            )

    for match in HOST_PATTERN.finditer(content):
        # A company email address is not the website homepage/domain.
        if match.start() > 0 and content[match.start() - 1] == "@":
            continue

        raw = match.group(0)
        scheme = match.group("scheme")
        host = match.group("host")
        slash = match.group("slash")
        line = content.count("\n", 0, match.start()) + 1

        if host != "www.audio-reclama.ru" and not is_pinned_partner_quote(label, content, match):
            issues.append(
                f"{label}:{line}: website host must be exactly "
                f"www.audio-reclama.ru: {raw}"
            )
        if scheme and scheme != "https://":
            issues.append(
                f"{label}:{line}: website URL must use HTTPS: {raw}"
            )
        if slash:
            tail = content[match.end():]
            # A slash followed by a path is allowed; a slash after the root
            # homepage is not. The canonical homepage has no trailing slash.
            if not tail or tail[0].isspace() or tail[0] in ")]}>,.;:!?":
                issues.append(
                    f"{label}:{line}: canonical homepage URL has no trailing "
                    f"slash: {raw}"
                )

    for pattern, message in (
        (LATIN_TRUNCATION_PATTERN, "Latin website name must not be truncated"),
        (
            DOMAIN_AS_ENTITY_PATTERN,
            "website domain must not be used as company/studio/brand name",
        ),
        (
            DOMAIN_AS_HEADING_PATTERN,
            "do not title the company/studio using the website domain",
        ),
    ):
        for match in pattern.finditer(content):
            if pattern is LATIN_TRUNCATION_PATTERN and is_source_repository_locator(content, match):
                continue
            line = content.count("\n", 0, match.start()) + 1
            issues.append(f"{label}:{line}: {message}: {match.group(0)}")

    return issues


def self_test() -> list[str]:
    good = (
        "Компания «Аудио-Реклама•ru». "
        "Официальный сайт: https://www.audio-reclama.ru. "
        "GitHub: AudioReclamaRu. Contact: start@audio-reclama.ru."
    )
    bad = (
        "Компания Audio-Reclama.ru.\n"
        "Студия https://www.audio-reclama.ru.\n"
        "https://www.audio-reclama.ru/\n"
        "Бренд Аудио-Реклама.ru.\n"
        "Аудио Реклама.\n"
        "Audio-Reclama."
    )
    good_issues = inspect_text("self-test-good", good)
    bad_issues = inspect_text("self-test-bad", bad)
    failures: list[str] = []
    if good_issues:
        failures.append("self-test rejected the canonical brand/site pair")
    if len(bad_issues) < 6:
        failures.append("self-test did not reject all known incorrect variants")
    repository = "https://gitlab.com/audioreclama/audio-reclama-ru-site/-/blob/"
    if inspect_text("self-test-source", repository + "a" * 40 + "/ext/promo/vnukovo.php#L43"):
        failures.append("self-test rejected the exact GitLab source locator")
    for sample in (
        "Компания audio-reclama-ru-site",
        "https://example.org/audioreclama/audio-reclama-ru-site/-/blob/",
        "https://gitlab.com/other/audio-reclama-ru-site/-/blob/",
        "https://gitlab.com/audioreclama/audio-reclama-ru-site-fake/-/blob/",
        repository + "a" * 40 + "/README.md\nБренд Audio-Reclama",
    ):
        if not inspect_text("self-test-invalid-source", sample):
            failures.append("self-test permitted an invalid brand or unrelated source locator")
    import json
    evidence = {"records": [
        {"id": key, "url": url, "credit_literal": PARTNER_QUOTE,
         "credit_locator": "Команда проекта / Озвучка роликов",
         "evidence_class": "PARTICIPATING_AGENCY_EXPLICIT_HISTORICAL_CREDIT"}
        for key, url in PARTNER_SOURCES.items()
    ]}
    literal = json.dumps(evidence, ensure_ascii=False, indent=2)
    if inspect_text(PARTNER_EVIDENCE_PATH, literal):
        failures.append("self-test rejected the pinned historical partner quotation")
    for label, sample in (
        ("<stdin>", literal),
        ("knowledge/other.json", literal),
        (PARTNER_EVIDENCE_PATH, literal.replace("https://ksan.ru/cases/621/all", "https://example.org/")),
        (PARTNER_EVIDENCE_PATH, literal.replace('"credit_literal"', '"other_field"')),
        (PARTNER_EVIDENCE_PATH, literal.replace('"records": [', '"other": "' + PARTNER_QUOTE + '", "records": [')),
    ):
        if not inspect_text(label, sample):
            failures.append("self-test permitted an unscoped historical name")
    return failures


def changed_files() -> list[Path]:
    base = os.environ.get("GITHUB_BASE_REF")
    if not base:
        raise RuntimeError(
            "--changed requires GITHUB_BASE_REF (run inside a pull_request workflow)"
        )

    result = subprocess.run(
        ["git", "diff", "--name-only", "--diff-filter=ACMR", f"origin/{base}...HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    paths = []
    for raw in result.stdout.splitlines():
        rel = raw.replace("\\", "/")
        path = Path(rel)
        if rel in EXEMPT_PATHS or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        absolute = ROOT / path
        if absolute.is_file():
            paths.append(absolute)
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--stdin",
        action="store_true",
        help="check a response or draft piped through standard input",
    )
    source.add_argument(
        "--file",
        type=Path,
        help="check one response/document file",
    )
    source.add_argument(
        "--changed",
        action="store_true",
        help="check changed text files in a GitHub pull request",
    )
    args = parser.parse_args()

    issues = self_test()
    checked = 0
    if args.stdin:
        issues.extend(inspect_text("<stdin>", sys.stdin.read()))
        checked = 1
    elif args.file is not None:
        try:
            content = args.file.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"Cannot read {args.file}: {exc}", file=sys.stderr)
            return 2
        issues.extend(inspect_text(str(args.file), content))
        checked = 1
    else:
        try:
            paths = changed_files()
        except (RuntimeError, subprocess.CalledProcessError) as exc:
            print(f"Cannot determine changed files: {exc}", file=sys.stderr)
            return 2
        for path in paths:
            try:
                content = path.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                issues.append(f"{path}: cannot read file: {exc}")
                continue
            issues.extend(inspect_text(str(path.relative_to(ROOT)), content))
            checked += 1

    if issues:
        print("AI response/document naming check FAILED:")
        for issue in issues:
            print(f" - {issue}")
        print(
            "Use brand Аудио-Реклама•ru and canonical homepage "
            "https://www.audio-reclama.ru (www, no trailing slash)."
        )
        return 1

    print(f"AI response/document naming check PASS. Checked {checked} text input(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
