#!/usr/bin/env python3
"""Assemble the dependency-free Pet Lab and the real pet into one static site."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def build_site(output: Path) -> dict[str, object]:
    output = output.resolve()
    if output == output.anchor or len(output.parts) < 3:
        raise ValueError(f"refusing unsafe output path: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = output.parent / f".kiki-site-stage-{uuid.uuid4().hex}"
    stage.mkdir()
    try:
        for source, relative in (
            (ROOT / "web" / "index.html", Path("index.html")),
            (ROOT / "web" / "favicon.svg", Path("favicon.svg")),
            (ROOT / "web" / "styles.css", Path("styles.css")),
            (ROOT / "web" / "app.mjs", Path("app.mjs")),
            (ROOT / "web" / "pet-runtime.mjs", Path("pet-runtime.mjs")),
            (ROOT / "pet" / "pet.json", Path("pet/pet.json")),
            (ROOT / "pet" / "spritesheet.webp", Path("pet/spritesheet.webp")),
            (
                ROOT / "examples" / "scenarios.json",
                Path("examples/scenarios.json"),
            ),
        ):
            if not source.is_file():
                raise FileNotFoundError(source)
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        files = {
            str(path.relative_to(stage)).replace(os.sep, "/"): {
                "bytes": path.stat().st_size,
                "sha256": digest(path),
            }
            for path in sorted(item for item in stage.rglob("*") if item.is_file())
        }
        build_info = {
            "schemaVersion": 1,
            "petFormatVersion": 2,
            "files": files,
        }
        (stage / "build-info.json").write_text(
            json.dumps(build_info, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        if output.exists():
            shutil.rmtree(output)
        os.replace(stage, output)
        return {
            "ok": True,
            "output": str(output),
            "files": len(files) + 1,
            "buildInfo": str(output / "build-info.json"),
        }
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "site")
    args = parser.parse_args()
    result = build_site(args.output)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
