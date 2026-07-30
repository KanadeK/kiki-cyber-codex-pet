from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from kiki_petlab.packaging import build_release, sha256_file
from tests.helpers import write_valid_package


class PackagingTests(unittest.TestCase):
    def test_release_zip_is_byte_reproducible(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "pet"
            write_valid_package(package)
            first = root / "first.zip"
            second = root / "second.zip"
            first_meta = build_release(package, first, version="0.1.0")
            second_meta = build_release(package, second, version="0.1.0")
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(sha256_file(first), first_meta["sha256"])
            self.assertEqual(first_meta["sha256"], second_meta["sha256"])
            with ZipFile(first) as archive:
                self.assertEqual(
                    [
                        "kiki-cyber-squirrel/pet.json",
                        "kiki-cyber-squirrel/spritesheet.webp",
                    ],
                    archive.namelist(),
                )


if __name__ == "__main__":
    unittest.main()
