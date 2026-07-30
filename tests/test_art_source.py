from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATOR_PATH = ROOT / "artwork" / "source" / "generate_kiki.py"


def _load_generator():
    spec = importlib.util.spec_from_file_location("kiki_art_source", GENERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load art generator: {GENERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class ArtSourceTests(unittest.TestCase):
    def test_generator_is_byte_deterministic(self) -> None:
        generator = _load_generator()
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            first_summary = generator.generate(Path(first))
            second_summary = generator.generate(Path(second))

        self.assertEqual(first_summary["outputs"], second_summary["outputs"])
        self.assertEqual(first_summary["poseExamples"], second_summary["poseExamples"])
        self.assertEqual(16, len(first_summary["lookDirections"]))
        self.assertEqual(14, len(first_summary["outputs"]))


if __name__ == "__main__":
    unittest.main()
