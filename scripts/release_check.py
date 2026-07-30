#!/usr/bin/env python3
"""One-command release gate with machine-readable evidence."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from kiki_petlab.atlas import validate_package  # noqa: E402
from kiki_petlab.packaging import build_release, sha256_file  # noqa: E402

from build_site import build_site  # noqa: E402

REQUIRED_FILES = (
    "LICENSE",
    "NOTICE.md",
    "README.md",
    "README.zh-CN.md",
    "VERSION",
    "pet/pet.json",
    "pet/spritesheet.webp",
    "docs/ARCHITECTURE.md",
    "docs/REPAIR.md",
    "docs/RESEARCH.md",
    "docs/RELEASE_NOTES_0.1.0.md",
    ".github/workflows/ci.yml",
    ".github/workflows/pages.yml",
    ".github/workflows/release.yml",
)
TEXT_SUFFIXES = {".md", ".py", ".mjs", ".js", ".html", ".css", ".json", ".yml", ".yaml", ".toml"}
PLACEHOLDER_PATTERN = re.compile(r"\b(?:TODO|FIXME|TBD)\b|lorem ipsum", re.IGNORECASE)


def run_command(name: str, command: list[str]) -> dict[str, object]:
    completed = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    return {
        "name": name,
        "ok": completed.returncode == 0,
        "command": command,
        "returnCode": completed.returncode,
        "stdout": completed.stdout[-5000:],
        "stderr": completed.stderr[-5000:],
    }


def scan_placeholders() -> list[str]:
    matches: list[str] = []
    excluded_roots = {".git", "dist", "work", "__pycache__"}
    for path in ROOT.rglob("*"):
        if (
            not path.is_file()
            or path.suffix.lower() not in TEXT_SUFFIXES
            or any(part in excluded_roots for part in path.parts)
            or path == Path(__file__).resolve()
        ):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), 1):
            if PLACEHOLDER_PATTERN.search(line):
                matches.append(f"{path.relative_to(ROOT)}:{number}")
    return matches


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--allow-dirty",
        action="store_true",
        help="permit uncommitted files during development only",
    )
    args = parser.parse_args()

    steps: list[dict[str, object]] = []
    missing = [name for name in REQUIRED_FILES if not (ROOT / name).is_file()]
    steps.append(
        {
            "name": "required-files",
            "ok": not missing,
            "missing": missing,
        }
    )

    placeholders = scan_placeholders()
    steps.append(
        {
            "name": "placeholder-scan",
            "ok": not placeholders,
            "matches": placeholders,
        }
    )

    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    steps.append(
        {
            "name": "version",
            "ok": bool(re.fullmatch(r"\d+\.\d+\.\d+", version)),
            "value": version,
        }
    )

    validation = validate_package(ROOT / "pet", strict=True)
    steps.append(
        {
            "name": "pet-validation",
            "ok": validation.ok,
            "report": validation.to_dict(),
        }
    )

    steps.append(
        run_command(
            "python-tests",
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-t",
                ".",
                "-v",
            ],
        )
    )

    node = os.environ.get("KIKI_NODE") or shutil.which("node")
    if node:
        steps.append(
            run_command(
                "javascript-tests",
                [node, "--test", "tests/js/pet-runtime.test.mjs"],
            )
        )
    else:
        steps.append(
            {
                "name": "javascript-tests",
                "ok": False,
                "error": "node was not found; set KIKI_NODE to an executable",
            }
        )

    steps.append(run_command("git-whitespace", ["git", "diff", "--check"]))
    status = run_command("git-status", ["git", "status", "--porcelain"])
    if args.allow_dirty:
        status["ok"] = status["returnCode"] == 0
        status["developmentOverride"] = True
    else:
        status["ok"] = status["returnCode"] == 0 and not status["stdout"].strip()
    steps.append(status)

    with tempfile.TemporaryDirectory(prefix="kiki-release-check-") as temporary:
        temporary_root = Path(temporary)
        first = temporary_root / "first" / "candidate.zip"
        second = temporary_root / "second" / "candidate.zip"
        try:
            first_meta = build_release(ROOT / "pet", first, version=version)
            second_meta = build_release(ROOT / "pet", second, version=version)
            same_bytes = first.read_bytes() == second.read_bytes()
            steps.append(
                {
                    "name": "reproducible-package",
                    "ok": same_bytes,
                    "firstSha256": sha256_file(first),
                    "secondSha256": sha256_file(second),
                    "metadataEqual": first_meta == second_meta,
                    "bytesEqual": same_bytes,
                }
            )
        except (OSError, ValueError) as exc:
            steps.append(
                {
                    "name": "reproducible-package",
                    "ok": False,
                    "error": str(exc),
                }
            )
        try:
            site_result = build_site(temporary_root / "site")
            steps.append({"name": "static-site", **site_result})
        except (OSError, ValueError) as exc:
            steps.append({"name": "static-site", "ok": False, "error": str(exc)})

    ok = all(bool(step.get("ok")) for step in steps)
    report = {
        "schemaVersion": 1,
        "ok": ok,
        "version": version,
        "python": sys.version.split()[0],
        "steps": steps,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
