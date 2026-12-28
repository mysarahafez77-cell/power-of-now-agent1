"""Lightweight secret-scanning guard for git-tracked files in Power of Now OS.

Exits 0 when clean, 1 when a potential secret literal is detected.
Never prints matched secret values; only reports file path, line number, and rule name.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

SECRET_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private_key_block", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("supabase_secret_literal", re.compile(r"sb_secret_[A-Za-z0-9_-]{12,}")),
    ("google_api_key", re.compile(r"AIzaSy[A-Za-z0-9_-]{20,}")),
    ("github_pat", re.compile(r"\b(?:ghp|gho|github_pat)_[A-Za-z0-9_]{20,}")),
    ("openai_like_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}")),
    ("hardcoded_jwt", re.compile(r"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")),
)

# Public browser-only Supabase anon key intentionally embedded in static dashboard UI (RLS-protected read-only).
ALLOWLIST: dict[tuple[str, str], str] = {
    ("dashboard/index.html", "hardcoded_jwt"): "Public Supabase anon key (RLS SELECT-only, documented in docs/SECURITY_AUDIT_2026_12.md)",
}

SKIP_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".woff", ".woff2", ".pdf", ".mp4", ".mp3"}


def list_tracked_files() -> list[Path]:
    res = subprocess.run(
        ["git", "ls-files"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    paths: list[Path] = []
    for line in res.stdout.splitlines():
        rel = line.strip()
        if not rel:
            continue
        p = REPO_ROOT / rel
        if p.is_file() and p.suffix.lower() not in SKIP_EXTENSIONS:
            paths.append(p)
    return paths


def scan_repo() -> tuple[list[tuple[str, int, str]], list[tuple[str, int, str, str]]]:
    findings: list[tuple[str, int, str]] = []
    allowlisted: list[tuple[str, int, str, str]] = []

    for path in list_tracked_files():
        rel = path.relative_to(REPO_ROOT).as_posix()
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for rule_name, pattern in SECRET_RULES:
                if pattern.search(line):
                    reason = ALLOWLIST.get((rel, rule_name))
                    if reason:
                        allowlisted.append((rel, lineno, rule_name, reason))
                    else:
                        findings.append((rel, lineno, rule_name))
    return findings, allowlisted


def main() -> int:
    findings, allowlisted = scan_repo()
    if allowlisted:
        for rel, lineno, rule_name, reason in allowlisted:
            print(f"ALLOWLISTED: {rel}:{lineno} [{rule_name}] - {reason}")
    if findings:
        for rel, lineno, rule_name in findings:
            print(f"FAIL: {rel}:{lineno} [{rule_name}] (value redacted)")
        print(f"SECRET GUARD FAILED: {len(findings)} potential secret(s) detected.")
        return 1
    print(f"SECRET GUARD PASS: 0 unapproved secrets across tracked files ({len(allowlisted)} allowlisted public key).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
