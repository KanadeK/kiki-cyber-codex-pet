from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from kiki_petlab.installer import (
    InstallError,
    install_pet,
    list_backups,
    materialize_source,
    recover_lock,
    rollback_pet,
    uninstall_pet,
)
from tests.helpers import write_valid_package


class InstallerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.codex_home = self.root / "codex-home"
        self.package = self.root / "source"
        write_valid_package(self.package)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_install_replace_uninstall_and_rollback_are_recoverable(self) -> None:
        first = install_pet(self.package, codex_home=self.codex_home)
        self.assertTrue(first["installed"])
        destination = self.codex_home / "pets" / "kiki-cyber-squirrel"
        self.assertTrue((destination / "pet.json").is_file())

        second = install_pet(self.package, codex_home=self.codex_home)
        self.assertTrue(second["backup"])
        self.assertEqual(1, len(list_backups(self.codex_home, "kiki-cyber-squirrel")))

        removed = uninstall_pet(
            "kiki-cyber-squirrel", codex_home=self.codex_home
        )
        self.assertTrue(removed["uninstalled"])
        self.assertFalse(destination.exists())

        restored = rollback_pet(
            "kiki-cyber-squirrel", codex_home=self.codex_home
        )
        self.assertTrue(restored["restored"])
        self.assertTrue((destination / "spritesheet.webp").is_file())
        self.assertGreaterEqual(
            len(list_backups(self.codex_home, "kiki-cyber-squirrel")), 2
        )

    def test_dry_run_does_not_create_codex_home(self) -> None:
        result = install_pet(
            self.package, codex_home=self.codex_home, dry_run=True
        )
        self.assertTrue(result["dryRun"])
        self.assertFalse(self.codex_home.exists())

    def test_rejects_zip_path_escape(self) -> None:
        unsafe = self.root / "unsafe.zip"
        with ZipFile(unsafe, "w") as archive:
            archive.writestr("../pet.json", "{}")
            archive.writestr("../spritesheet.webp", b"bad")
        with self.assertRaises(InstallError):
            with materialize_source(unsafe):
                pass

    def test_stale_lock_requires_explicit_recovery(self) -> None:
        pets = self.codex_home / "pets"
        pets.mkdir(parents=True)
        lock = pets / ".kiki-petlab.lock"
        lock.write_text("stale", encoding="utf-8")
        with self.assertRaises(InstallError):
            install_pet(self.package, codex_home=self.codex_home)
        with self.assertRaises(InstallError):
            recover_lock(codex_home=self.codex_home, confirmed=False)
        result = recover_lock(codex_home=self.codex_home, confirmed=True)
        self.assertTrue(result["removed"])


if __name__ == "__main__":
    unittest.main()
