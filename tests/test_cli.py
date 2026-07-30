from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from kiki_petlab.cli import main
from tests.helpers import write_valid_package


class CliTests(unittest.TestCase):
    def test_validate_json_has_stable_success_shape(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            package = Path(temporary) / "pet"
            write_valid_package(package)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["validate", str(package), "--strict", "--json"])
            result = json.loads(output.getvalue())
            self.assertEqual(0, code)
            self.assertTrue(result["ok"])
            self.assertEqual("kiki-cyber-squirrel", result["manifest"]["id"])

    def test_validate_failure_returns_one(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["validate", temporary, "--strict", "--json"])
            result = json.loads(output.getvalue())
            self.assertEqual(1, code)
            self.assertFalse(result["ok"])
            self.assertEqual("manifest.missing", result["diagnostics"][0]["code"])

    def test_install_dry_run_is_non_mutating(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package = root / "pet"
            codex_home = root / "codex"
            write_valid_package(package)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(
                    [
                        "install",
                        "--source",
                        str(package),
                        "--codex-home",
                        str(codex_home),
                        "--dry-run",
                        "--json",
                    ]
                )
            result = json.loads(output.getvalue())
            self.assertEqual(0, code)
            self.assertTrue(result["dryRun"])
            self.assertFalse(codex_home.exists())


if __name__ == "__main__":
    unittest.main()
