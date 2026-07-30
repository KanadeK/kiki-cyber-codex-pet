"""Reproducible release packaging for the two-file Codex pet."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .atlas import validate_package

_ZIP_TIME = (1980, 1, 1, 0, 0, 0)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _zip_entry(name: str, content: bytes) -> tuple[ZipInfo, bytes]:
    info = ZipInfo(name, date_time=_ZIP_TIME)
    info.compress_type = ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    info.flag_bits = 0x800
    return info, content


def build_release(
    package_dir: Path,
    output: Path,
    *,
    version: str,
) -> dict[str, object]:
    package_dir = package_dir.resolve()
    report = validate_package(package_dir, strict=True)
    if not report.ok or report.manifest is None:
        codes = ", ".join(item.code for item in report.diagnostics) or "unknown"
        raise ValueError(f"package validation failed: {codes}")

    pet_id = str(report.manifest["id"])
    files = ("pet.json", str(report.manifest["spritesheetPath"]))
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for relative in files:
            content = (package_dir / relative).read_bytes()
            info, data = _zip_entry(f"{pet_id}/{relative}", content)
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)

    digest = sha256_file(output)
    return {
        "schemaVersion": 1,
        "petId": pet_id,
        "version": version,
        "artifact": output.name,
        "bytes": output.stat().st_size,
        "sha256": digest,
        "entries": [f"{pet_id}/{relative}" for relative in files],
    }


def write_release_metadata(
    metadata: dict[str, object],
    *,
    manifest_path: Path,
    checksums_path: Path,
) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    checksums_path.write_text(
        f"{metadata['sha256']}  {metadata['artifact']}\n",
        encoding="utf-8",
        newline="\n",
    )
