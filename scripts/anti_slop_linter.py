#!/usr/bin/env python3
"""Standalone Anti-Slop Linter for Power of Now Agent 2 deliverables.

Scans JSON or Markdown files for banned AI tells:
- Em-dash character (—)
- Arabic contrast clichés (مش بس ... ده كمان, ليس مجرد ... بل, مش مجرد ... ده)
- Disguised semicolon/colon contrast patterns (؛ ده / ؛ بل / : بل / : ده مش)
- Generic superlative buzzwords (رحلة استثنائية, تجربة لا تُنسى, الأفضل على الإطلاق, أعلى جودة)

Usage:
    python scripts/anti_slop_linter.py <file_or_glob>... [--warn-only]
"""

from __future__ import annotations

import argparse
import glob
import json
import re
import sys
from pathlib import Path
from typing import Iterable, List, Tuple

RULES: List[Tuple[str, re.Pattern[str]]] = [
    ("em_dash", re.compile("\u2014")),
    (
        "arabic_contrast_mash_bas",
        re.compile(r"مش\s+بس\b[^.\n؟!]{1,80}\b(?:ده|دا|كمان|و?لكن|بل)\b"),
    ),
    (
        "arabic_contrast_laysa_mujarrad",
        re.compile(r"(?:ليس|مش|ليست|ما\s+هو)\s+مجرد\b[^.\n؟!]{1,80}\b(?:بل|ده|دا|إنما|لكن)\b"),
    ),
    (
        "disguised_semicolon_colon_contrast",
        re.compile(r"(?:؛\s*(?:ده|دا|بل|إنما|لكن)\b|:\s*(?:بل|ده\s+مش|دا\s+مش)\b)"),
    ),
    (
        "generic_superlative_buzzword",
        re.compile(
            r"(?:رحلة\s+استثنائية|تجربة\s+لا\s+ت[ُّ]?نسى|الأفضل\s+على\s+الإطلاق|أعلى\s+جودة(?:\s+ممكنة)?)"
        ),
    ),
]


def _iter_strings_from_json(value: object, path: str = "$") -> Iterable[Tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            yield from _iter_strings_from_json(item, f"{path}[{idx}]")
    elif isinstance(value, dict):
        for key, item in value.items():
            # Skip meta-audit descriptions that explicitly quote banned rule names
            if key in {"anti_slop_gate_audit", "banned_patterns_checked"}:
                continue
            yield from _iter_strings_from_json(item, f"{path}.{key}")


def scan_file(file_path: Path) -> List[Tuple[str, str, str]]:
    """Return list of (location, rule_name, snippet) violations."""
    findings: List[Tuple[str, str, str]] = []
    text = file_path.read_text(encoding="utf-8", errors="replace")

    if file_path.suffix.lower() == ".json":
        try:
            payload = json.loads(text)
            sources = list(_iter_strings_from_json(payload))
        except json.JSONDecodeError:
            sources = [(f"line:{i+1}", line) for i, line in enumerate(text.splitlines())]
    else:
        sources = [(f"line:{i+1}", line) for i, line in enumerate(text.splitlines())]

    for loc, content in sources:
        for rule_name, pattern in RULES:
            for match in pattern.finditer(content):
                start = max(0, match.start() - 20)
                end = min(len(content), match.end() + 25)
                snippet = content[start:end].replace("\n", " ").strip()
                findings.append((loc, rule_name, snippet))
    return findings


def expand_inputs(patterns: List[str]) -> List[Path]:
    paths: List[Path] = []
    seen = set()
    for pat in patterns:
        matches = glob.glob(pat, recursive=True)
        if not matches and Path(pat).exists():
            matches = [pat]
        for m in sorted(matches):
            p = Path(m).resolve()
            if p.is_file() and p not in seen:
                seen.add(p)
                paths.append(p)
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description="Power of Now Anti-Slop Linter")
    parser.add_argument("targets", nargs="+", help="File paths or glob patterns to scan")
    parser.add_argument(
        "--warn-only",
        action="store_true",
        help="Report violations without failing exit code",
    )
    args = parser.parse_args()

    files = expand_inputs(args.targets)
    if not files:
        print("No matching files found.", file=sys.stderr)
        return 2

    total_violations = 0
    for fpath in files:
        findings = scan_file(fpath)
        if findings:
            total_violations += len(findings)
            print(f"[WARN] {fpath.name}: {len(findings)} finding(s)")
            for loc, rule_name, snippet in findings[:15]:
                print(f"  - ({rule_name}) @ {loc}: {snippet}")
            if len(findings) > 15:
                print(f"  ... and {len(findings) - 15} more")
        else:
            print(f"[PASS] {fpath.name}: 0 findings")

    print(f"Summary: scanned {len(files)} file(s), {total_violations} total finding(s).")
    if total_violations > 0 and not args.warn_only:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
