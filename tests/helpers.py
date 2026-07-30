from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

from kiki_petlab.spec import (
    ANIMATION_STATES,
    ATLAS_COLUMNS,
    ATLAS_HEIGHT,
    ATLAS_WIDTH,
    CELL_HEIGHT,
    CELL_WIDTH,
    LOOK_ROWS,
    NEUTRAL_CELL,
)


def write_valid_package(package: Path, *, description: str = "Test pet.") -> None:
    package.mkdir(parents=True, exist_ok=True)
    manifest = {
        "id": "kiki-cyber-squirrel",
        "displayName": "Kiki Cyber Squirrel",
        "description": description,
        "spriteVersionNumber": 2,
        "spritesheetPath": "spritesheet.webp",
    }
    (package / "pet.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    image = Image.new("RGBA", (ATLAS_WIDTH, ATLAS_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    used = {
        (state.row, column)
        for state in ANIMATION_STATES
        for column in range(state.frames)
    }
    used.update((row, column) for row in LOOK_ROWS for column in range(ATLAS_COLUMNS))
    used.add(NEUTRAL_CELL)
    for row, column in used:
        left = column * CELL_WIDTH + 48
        top = row * CELL_HEIGHT + 44
        draw.rectangle((left, top, left + 95, top + 119), fill=(10, 120, 170, 255))
    image.save(package / "spritesheet.webp", "WEBP", lossless=True, exact=True)
