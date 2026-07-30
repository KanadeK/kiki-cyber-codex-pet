from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from kiki_petlab.manifest import load_manifest


class ManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.package = Path(self.temporary.name)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def write(self, value: object) -> None:
        (self.package / "pet.json").write_text(
            json.dumps(value), encoding="utf-8", newline="\n"
        )

    def valid(self) -> dict[str, object]:
        return {
            "id": "kiki-cyber-squirrel",
            "displayName": "Kiki Cyber Squirrel",
            "description": "A test manifest.",
            "spriteVersionNumber": 2,
            "spritesheetPath": "spritesheet.webp",
        }

    def test_accepts_exact_v2_manifest(self) -> None:
        self.write(self.valid())
        manifest, issues = load_manifest(self.package)
        self.assertIsNotNone(manifest)
        self.assertEqual([], issues)

    def test_rejects_path_escape(self) -> None:
        value = self.valid()
        value["spritesheetPath"] = "../outside.webp"
        self.write(value)
        manifest, issues = load_manifest(self.package)
        self.assertIsNone(manifest)
        self.assertIn("manifest.unsafe_spritesheet_path", {item.code for item in issues})

    def test_rejects_duplicate_keys(self) -> None:
        (self.package / "pet.json").write_text(
            '{"id":"one","id":"two"}', encoding="utf-8", newline="\n"
        )
        manifest, issues = load_manifest(self.package)
        self.assertIsNone(manifest)
        self.assertEqual("manifest.invalid_json", issues[0].code)

    def test_unknown_field_is_a_warning(self) -> None:
        value = self.valid()
        value["spriteVersion"] = 2
        self.write(value)
        manifest, issues = load_manifest(self.package)
        self.assertIsNotNone(manifest)
        self.assertEqual("warning", issues[0].severity)

    def test_rejects_oversized_manifest_before_parsing(self) -> None:
        (self.package / "pet.json").write_text(
            " " * (64 * 1024 + 1), encoding="utf-8", newline="\n"
        )
        manifest, issues = load_manifest(self.package)
        self.assertIsNone(manifest)
        self.assertEqual("manifest.too_large", issues[0].code)


if __name__ == "__main__":
    unittest.main()
