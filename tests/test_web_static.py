from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WebStaticTests(unittest.TestCase):
    def test_visible_page_avoids_em_and_en_dashes(self) -> None:
        page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("—", page)
        self.assertNotIn("–", page)

    def test_examples_reference_only_real_states(self) -> None:
        valid = {
            "idle",
            "running-right",
            "running-left",
            "waving",
            "jumping",
            "failed",
            "waiting",
            "running",
            "review",
        }
        scenarios = json.loads(
            (ROOT / "examples" / "scenarios.json").read_text(encoding="utf-8")
        )
        self.assertGreaterEqual(len(scenarios), 3)
        for scenario in scenarios:
            self.assertTrue(scenario["steps"])
            for step in scenario["steps"]:
                self.assertIn(step["state"], valid)
                self.assertGreater(step["durationMs"], 0)

    def test_page_has_loading_error_and_live_regions(self) -> None:
        page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        for marker in (
            'id="loading-state"',
            'id="error-state"',
            'aria-live="polite"',
            'id="pet-canvas"',
        ):
            self.assertIn(marker, page)

    def test_loaded_scenarios_replace_the_loading_placeholder(self) -> None:
        app = (ROOT / "web" / "app.mjs").read_text(encoding="utf-8")
        self.assertIn("scenarioList.replaceChildren();", app)

    def test_state_buttons_emit_explicit_aria_pressed_values(self) -> None:
        app = (ROOT / "web" / "app.mjs").read_text(encoding="utf-8")
        self.assertIn('button.setAttribute(', app)
        self.assertIn('"aria-pressed"', app)
        self.assertNotIn('button.toggleAttribute("aria-pressed"', app)

    def test_static_entrypoints_use_the_release_version_as_cache_key(self) -> None:
        page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertIn(f"./favicon.svg?v={version}", page)
        self.assertIn(f"./styles.css?v={version}", page)
        self.assertIn(f"./app.mjs?v={version}", page)

    def test_mobile_decorations_cannot_create_horizontal_scrolling(self) -> None:
        styles = (ROOT / "web" / "styles.css").read_text(encoding="utf-8")
        self.assertIn("overflow-x: clip;", styles)


if __name__ == "__main__":
    unittest.main()
