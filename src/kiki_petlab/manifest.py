"""Strict loading and validation for the tiny Codex pet manifest."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from .diagnostics import Diagnostic
from .spec import PET_FORMAT_VERSION

_PET_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_REQUIRED_FIELDS = {
    "id",
    "displayName",
    "description",
    "spriteVersionNumber",
    "spritesheetPath",
}
MAX_MANIFEST_BYTES = 64 * 1024


@dataclass(frozen=True)
class PetManifest:
    id: str
    display_name: str
    description: str
    sprite_version_number: int
    spritesheet_path: str

    def to_dict(self) -> dict[str, str | int]:
        return {
            "id": self.id,
            "displayName": self.display_name,
            "description": self.description,
            "spriteVersionNumber": self.sprite_version_number,
            "spritesheetPath": self.spritesheet_path,
        }


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _safe_relative_path(value: str) -> bool:
    if "\\" in value or "\x00" in value:
        return False
    path = PurePosixPath(value)
    return (
        bool(value)
        and not path.is_absolute()
        and ".." not in path.parts
        and path.parts[0] not in {".", ""}
    )


def load_manifest(package_dir: Path) -> tuple[PetManifest | None, list[Diagnostic]]:
    path = package_dir / "pet.json"
    issues: list[Diagnostic] = []
    if not path.is_file():
        return None, [
            Diagnostic(
                "manifest.missing",
                "pet.json is missing.",
                location=str(path),
                repair="Restore pet.json from the release bundle, then rerun validate.",
            )
        ]
    if path.stat().st_size > MAX_MANIFEST_BYTES:
        return None, [
            Diagnostic(
                "manifest.too_large",
                f"pet.json exceeds {MAX_MANIFEST_BYTES} bytes.",
                location=str(path),
                repair="Replace it with the documented five-field manifest.",
            )
        ]

    try:
        raw = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        return None, [
            Diagnostic(
                "manifest.invalid_json",
                f"pet.json could not be parsed: {exc}",
                location=str(path),
                repair="Replace pet.json with the documented five-field manifest.",
            )
        ]

    if not isinstance(raw, dict):
        return None, [
            Diagnostic(
                "manifest.not_object",
                "pet.json must contain one JSON object.",
                location=str(path),
                repair="Wrap the required manifest fields in a JSON object.",
            )
        ]

    missing = sorted(_REQUIRED_FIELDS - raw.keys())
    for field in missing:
        issues.append(
            Diagnostic(
                "manifest.missing_field",
                f"Required field {field!r} is missing.",
                location=f"{path}:{field}",
                repair=f"Add {field!r} using the example in docs/ARCHITECTURE.md.",
            )
        )
    for field in sorted(raw.keys() - _REQUIRED_FIELDS):
        issues.append(
            Diagnostic(
                "manifest.unknown_field",
                f"Unknown field {field!r} may be a typo.",
                severity="warning",
                location=f"{path}:{field}",
                repair="Remove the field or document why the target Codex build needs it.",
            )
        )
    if missing:
        return None, issues

    pet_id = raw["id"]
    display_name = raw["displayName"]
    description = raw["description"]
    version = raw["spriteVersionNumber"]
    spritesheet = raw["spritesheetPath"]

    if not isinstance(pet_id, str) or not _PET_ID.fullmatch(pet_id):
        issues.append(
            Diagnostic(
                "manifest.bad_id",
                "id must be lowercase kebab-case.",
                location=f"{path}:id",
                repair="Use kiki-cyber-squirrel.",
            )
        )
    if not isinstance(display_name, str) or not display_name.strip():
        issues.append(
            Diagnostic(
                "manifest.bad_display_name",
                "displayName must be a non-empty string.",
                location=f"{path}:displayName",
                repair="Use a short human-readable pet name.",
            )
        )
    if not isinstance(description, str) or not description.strip():
        issues.append(
            Diagnostic(
                "manifest.bad_description",
                "description must be a non-empty string.",
                location=f"{path}:description",
                repair="Add one short sentence that identifies the pet.",
            )
        )
    elif len(description) > 240:
        issues.append(
            Diagnostic(
                "manifest.long_description",
                "description is longer than 240 characters.",
                severity="warning",
                location=f"{path}:description",
                repair="Shorten the description so it remains readable in pet pickers.",
            )
        )
    if type(version) is not int or version != PET_FORMAT_VERSION:
        issues.append(
            Diagnostic(
                "manifest.bad_version",
                f"spriteVersionNumber must be {PET_FORMAT_VERSION}.",
                location=f"{path}:spriteVersionNumber",
                repair="Set spriteVersionNumber to 2 for the 8 by 11 atlas.",
            )
        )
    if not isinstance(spritesheet, str) or not _safe_relative_path(spritesheet):
        issues.append(
            Diagnostic(
                "manifest.unsafe_spritesheet_path",
                "spritesheetPath must be a safe forward-slash relative path.",
                location=f"{path}:spritesheetPath",
                repair="Use spritesheet.webp.",
            )
        )
    elif spritesheet != "spritesheet.webp":
        issues.append(
            Diagnostic(
                "manifest.nonstandard_spritesheet_path",
                "This project packages the atlas as spritesheet.webp.",
                severity="warning",
                location=f"{path}:spritesheetPath",
                repair="Rename the file and set spritesheetPath to spritesheet.webp.",
            )
        )

    if any(issue.severity == "error" for issue in issues):
        return None, issues

    return (
        PetManifest(
            id=pet_id,
            display_name=display_name.strip(),
            description=description.strip(),
            sprite_version_number=version,
            spritesheet_path=spritesheet,
        ),
        issues,
    )
