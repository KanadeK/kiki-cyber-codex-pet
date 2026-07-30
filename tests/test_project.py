from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


class ProjectContractTests(unittest.TestCase):
    def test_version_is_consistent(self) -> None:
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        project_text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        project_version = re.search(
            r'(?m)^version\s*=\s*"([^"]+)"\s*$',
            project_text,
        )
        self.assertIsNotNone(project_version)
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertEqual(version, project_version.group(1))
        self.assertIn(f"version: {version}", citation)
        self.assertIn(f"## {version} ", changelog)

    def test_pet_manifest_is_the_documented_identity(self) -> None:
        manifest = json.loads((ROOT / "pet" / "pet.json").read_text(encoding="utf-8"))
        self.assertEqual("kiki-cyber-squirrel", manifest["id"])
        self.assertEqual(2, manifest["spriteVersionNumber"])
        self.assertEqual("spritesheet.webp", manifest["spritesheetPath"])

    def test_local_markdown_links_resolve(self) -> None:
        failures: list[str] = []
        for document in ROOT.rglob("*.md"):
            if any(part in {".git", "work", "dist"} for part in document.parts):
                continue
            text = document.read_text(encoding="utf-8")
            for target in MARKDOWN_LINK.findall(text):
                target = target.strip("<>")
                if (
                    not target
                    or target.startswith(("#", "http://", "https://", "mailto:"))
                ):
                    continue
                file_target = target.split("#", 1)[0]
                if not (document.parent / file_target).resolve().exists():
                    failures.append(f"{document.relative_to(ROOT)} -> {target}")
        self.assertEqual([], failures)

    def test_license_boundary_names_both_licenses(self) -> None:
        notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
        self.assertIn("MIT License", notice)
        self.assertIn("CC BY-SA 4.0", notice)
        self.assertIn("Tyson Tan", notice)


if __name__ == "__main__":
    unittest.main()
