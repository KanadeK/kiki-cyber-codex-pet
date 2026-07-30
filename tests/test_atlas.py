from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from kiki_petlab.atlas import validate_package
from kiki_petlab.spec import ATLAS_HEIGHT, ATLAS_WIDTH, CELL_HEIGHT, CELL_WIDTH
from tests.helpers import write_valid_package


class AtlasTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.package = Path(self.temporary.name) / "pet"
        write_valid_package(self.package)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_valid_v2_package_passes_strict(self) -> None:
        report = validate_package(self.package, strict=True)
        self.assertTrue(report.ok, [item.to_dict() for item in report.diagnostics])
        self.assertEqual(74, report.atlas["usedCells"])
        self.assertEqual(14, report.atlas["unusedCells"])

    def test_wrong_dimensions_fail(self) -> None:
        Image.new("RGBA", (192, 208), (0, 0, 0, 0)).save(
            self.package / "spritesheet.webp", "WEBP", lossless=True
        )
        report = validate_package(self.package, strict=True)
        self.assertFalse(report.ok)
        self.assertIn("atlas.bad_dimensions", {item.code for item in report.diagnostics})

    def test_occupied_unused_cell_fails(self) -> None:
        path = self.package / "spritesheet.webp"
        with Image.open(path) as opened:
            image = opened.convert("RGBA")
        draw = ImageDraw.Draw(image)
        draw.rectangle(
            (
                7 * CELL_WIDTH + 60,
                0 * CELL_HEIGHT + 60,
                7 * CELL_WIDTH + 90,
                0 * CELL_HEIGHT + 90,
            ),
            fill=(30, 40, 50, 255),
        )
        image.save(path, "WEBP", lossless=True, exact=True)
        report = validate_package(self.package, strict=True)
        self.assertIn(
            "atlas.occupied_unused_cells", {item.code for item in report.diagnostics}
        )

    def test_empty_required_cell_fails(self) -> None:
        path = self.package / "spritesheet.webp"
        with Image.open(path) as opened:
            image = opened.convert("RGBA")
        draw = ImageDraw.Draw(image)
        draw.rectangle(
            (0, 0, CELL_WIDTH - 1, CELL_HEIGHT - 1),
            fill=(0, 0, 0, 0),
        )
        image.save(path, "WEBP", lossless=True, exact=True)
        report = validate_package(self.package, strict=True)
        self.assertIn("atlas.empty_used_cells", {item.code for item in report.diagnostics})

    def test_bad_manifest_stops_before_pixel_validation(self) -> None:
        value = json.loads((self.package / "pet.json").read_text(encoding="utf-8"))
        value["spriteVersionNumber"] = 1
        (self.package / "pet.json").write_text(
            json.dumps(value), encoding="utf-8", newline="\n"
        )
        report = validate_package(self.package, strict=True)
        self.assertFalse(report.ok)
        self.assertIsNone(report.atlas)

    def test_geometry_constants_match_contract(self) -> None:
        self.assertEqual((1536, 2288), (ATLAS_WIDTH, ATLAS_HEIGHT))


if __name__ == "__main__":
    unittest.main()
