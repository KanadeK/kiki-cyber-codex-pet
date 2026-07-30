"""Pixel-level validation for a Codex v2 pet package."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .diagnostics import Diagnostic, has_failures
from .manifest import PetManifest, load_manifest
from .spec import (
    ANIMATION_STATES,
    ATLAS_COLUMNS,
    ATLAS_HEIGHT,
    ATLAS_WIDTH,
    CELL_HEIGHT,
    CELL_WIDTH,
    LOOK_ROWS,
    NEUTRAL_CELL,
)

MAX_ATLAS_BYTES = 40 * 1024 * 1024


@dataclass(frozen=True)
class ValidationReport:
    package: str
    ok: bool
    strict: bool
    manifest: dict[str, str | int] | None
    atlas: dict[str, object] | None
    diagnostics: tuple[Diagnostic, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "package": self.package,
            "ok": self.ok,
            "strict": self.strict,
            "manifest": self.manifest,
            "atlas": self.atlas,
            "diagnostics": [item.to_dict() for item in self.diagnostics],
        }


def _cell_box(row: int, column: int) -> tuple[int, int, int, int]:
    left = column * CELL_WIDTH
    top = row * CELL_HEIGHT
    return left, top, left + CELL_WIDTH, top + CELL_HEIGHT


def _used_cells() -> set[tuple[int, int]]:
    result = {
        (state.row, column)
        for state in ANIMATION_STATES
        for column in range(state.frames)
    }
    result.update((row, column) for row in LOOK_ROWS for column in range(ATLAS_COLUMNS))
    result.add(NEUTRAL_CELL)
    return result


def _inspect_pixels(image: Image.Image) -> tuple[int, int]:
    transparent_rgb_residue = 0
    chroma_pixels = 0
    pixels = (
        image.get_flattened_data()
        if hasattr(image, "get_flattened_data")
        else image.getdata()
    )
    for red, green, blue, alpha in pixels:
        if alpha == 0 and (red or green or blue):
            transparent_rgb_residue += 1
        if alpha > 0 and green >= 235 and red <= 45 and blue <= 45:
            chroma_pixels += 1
    return transparent_rgb_residue, chroma_pixels


def _validate_atlas(
    path: Path, manifest: PetManifest
) -> tuple[dict[str, object] | None, list[Diagnostic]]:
    issues: list[Diagnostic] = []
    if not path.is_file():
        return None, [
            Diagnostic(
                "atlas.missing",
                f"{manifest.spritesheet_path} is missing.",
                location=str(path),
                repair="Restore spritesheet.webp from the release bundle or rebuild the atlas.",
            )
        ]
    if path.stat().st_size > MAX_ATLAS_BYTES:
        return None, [
            Diagnostic(
                "atlas.too_large",
                f"The compressed atlas exceeds {MAX_ATLAS_BYTES} bytes.",
                location=str(path),
                repair="Re-encode the approved atlas as lossless WebP without metadata.",
            )
        ]

    try:
        with Image.open(path) as opened:
            source_format = opened.format
            opened.load()
            image = opened.convert("RGBA")
    except (OSError, UnidentifiedImageError) as exc:
        return None, [
            Diagnostic(
                "atlas.unreadable",
                f"The atlas could not be decoded: {exc}",
                location=str(path),
                repair="Rebuild spritesheet.webp from the approved lossless atlas.",
            )
        ]

    if source_format not in {"WEBP", "PNG"}:
        issues.append(
            Diagnostic(
                "atlas.bad_format",
                f"Atlas format is {source_format or 'unknown'}; expected WebP or PNG.",
                location=str(path),
                repair="Encode the final atlas as lossless WebP.",
            )
        )
    if image.size != (ATLAS_WIDTH, ATLAS_HEIGHT):
        issues.append(
            Diagnostic(
                "atlas.bad_dimensions",
                f"Atlas is {image.width}x{image.height}; expected {ATLAS_WIDTH}x{ATLAS_HEIGHT}.",
                location=str(path),
                repair="Reassemble the approved 8 by 11 grid using 192 by 208 cells.",
            )
        )
        return (
            {
                "format": source_format,
                "width": image.width,
                "height": image.height,
                "bytes": path.stat().st_size,
            },
            issues,
        )

    used = _used_cells()
    empty_used: list[str] = []
    occupied_unused: list[str] = []
    edge_clipped: list[str] = []
    for row in range(11):
        for column in range(ATLAS_COLUMNS):
            alpha = image.crop(_cell_box(row, column)).getchannel("A")
            bounds = alpha.getbbox()
            label = f"r{row}c{column}"
            if (row, column) in used:
                if bounds is None:
                    empty_used.append(label)
                elif bounds[0] == 0 or bounds[1] == 0 or bounds[2] == CELL_WIDTH or bounds[3] == CELL_HEIGHT:
                    edge_clipped.append(label)
            elif bounds is not None:
                occupied_unused.append(label)

    if empty_used:
        issues.append(
            Diagnostic(
                "atlas.empty_used_cells",
                "Required cells are transparent: " + ", ".join(empty_used),
                location=str(path),
                repair="Regenerate or re-register only the affected animation row.",
            )
        )
    if occupied_unused:
        issues.append(
            Diagnostic(
                "atlas.occupied_unused_cells",
                "Unused standard-row cells contain pixels: " + ", ".join(occupied_unused),
                location=str(path),
                repair="Clear all cells after each row's documented frame count.",
            )
        )
    if edge_clipped:
        issues.append(
            Diagnostic(
                "atlas.edge_contact",
                "Opaque pixels touch a cell edge: " + ", ".join(edge_clipped),
                location=str(path),
                repair="Re-register that row with a safe margin so motion is not clipped.",
            )
        )

    transparent_rgb_residue, chroma_pixels = _inspect_pixels(image)
    if transparent_rgb_residue:
        issues.append(
            Diagnostic(
                "atlas.transparent_rgb_residue",
                f"{transparent_rgb_residue} fully transparent pixels retain RGB color.",
                location=str(path),
                repair="Run the deterministic despill pass once, then re-encode losslessly.",
            )
        )
    if chroma_pixels:
        issues.append(
            Diagnostic(
                "atlas.chroma_residue",
                f"{chroma_pixels} visible pixels still resemble the green chroma key.",
                location=str(path),
                repair="Rebuild from the pre-despill PNG and run one chroma despill pass.",
            )
        )

    alpha_extrema = image.getchannel("A").getextrema()
    if alpha_extrema == (255, 255):
        issues.append(
            Diagnostic(
                "atlas.no_transparency",
                "The atlas has no transparent pixels.",
                location=str(path),
                repair="Export with alpha transparency instead of a solid background.",
            )
        )

    return (
        {
            "format": source_format,
            "width": image.width,
            "height": image.height,
            "bytes": path.stat().st_size,
            "cellWidth": CELL_WIDTH,
            "cellHeight": CELL_HEIGHT,
            "usedCells": len(used),
            "unusedCells": 11 * ATLAS_COLUMNS - len(used),
            "transparentRgbResidue": transparent_rgb_residue,
            "chromaPixels": chroma_pixels,
            "alphaExtrema": list(alpha_extrema),
        },
        issues,
    )


def validate_package(package_dir: Path, *, strict: bool = False) -> ValidationReport:
    package_dir = package_dir.resolve()
    manifest, issues = load_manifest(package_dir)
    atlas_info: dict[str, object] | None = None
    if manifest is not None:
        atlas_path = (package_dir / manifest.spritesheet_path).resolve()
        try:
            atlas_path.relative_to(package_dir)
        except ValueError:
            issues.append(
                Diagnostic(
                    "atlas.path_escape",
                    "spritesheetPath resolves outside the package.",
                    location=str(atlas_path),
                    repair="Use spritesheet.webp inside the package directory.",
                )
            )
        else:
            atlas_info, atlas_issues = _validate_atlas(atlas_path, manifest)
            issues.extend(atlas_issues)

    return ValidationReport(
        package=str(package_dir),
        ok=not has_failures(issues, strict=strict),
        strict=strict,
        manifest=manifest.to_dict() if manifest else None,
        atlas=atlas_info,
        diagnostics=tuple(issues),
    )
