"""Recoverable, validate-before-write installation for local Codex pets."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Iterator
from zipfile import ZipFile

from .atlas import MAX_ATLAS_BYTES, validate_package
from .manifest import MAX_MANIFEST_BYTES


class InstallError(RuntimeError):
    """Raised when a safe install operation cannot continue."""


def default_codex_home() -> Path:
    configured = os.environ.get("CODEX_HOME")
    return Path(configured).expanduser() if configured else Path.home() / ".codex"


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")


def _within(path: Path, root: Path) -> Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        raise InstallError(f"unsafe path outside {root}: {resolved}") from exc
    return resolved


def _copy_package(source: Path, destination: Path) -> None:
    if source.is_symlink():
        raise InstallError("package directory must not be a symbolic link")
    destination.mkdir(parents=True, exist_ok=False)
    for name in ("pet.json", "spritesheet.webp"):
        item = source / name
        if not item.is_file() or item.is_symlink():
            raise InstallError(f"required regular file is missing: {item}")
        shutil.copy2(item, destination / name)


def _safe_member(name: str) -> bool:
    path = PurePosixPath(name)
    return (
        not path.is_absolute()
        and ".." not in path.parts
        and len(path.parts) == 2
        and path.parts[0] not in {"", "."}
        and path.parts[1] in {"pet.json", "spritesheet.webp"}
    )


@contextmanager
def materialize_source(source: Path) -> Iterator[Path]:
    source = source.resolve()
    if source.is_dir():
        yield source
        return
    if not source.is_file() or source.suffix.lower() != ".zip":
        raise InstallError("source must be a pet directory or a release .zip")

    with tempfile.TemporaryDirectory(prefix="kiki-pet-source-") as temporary:
        root = Path(temporary)
        with ZipFile(source) as archive:
            files = [item for item in archive.infolist() if not item.is_dir()]
            if len(files) != 2 or any(not _safe_member(item.filename) for item in files):
                raise InstallError(
                    "release zip must contain exactly <pet-id>/pet.json and "
                    "<pet-id>/spritesheet.webp"
                )
            for item in files:
                leaf = PurePosixPath(item.filename).parts[1]
                limit = (
                    MAX_MANIFEST_BYTES
                    if leaf == "pet.json"
                    else MAX_ATLAS_BYTES
                )
                if item.file_size > limit:
                    raise InstallError(
                        f"{leaf} exceeds the safe uncompressed size limit"
                    )
                if item.flag_bits & 0x1:
                    raise InstallError("encrypted release zip entries are not accepted")
            roots = {PurePosixPath(item.filename).parts[0] for item in files}
            leaves = {PurePosixPath(item.filename).parts[1] for item in files}
            if len(roots) != 1 or leaves != {"pet.json", "spritesheet.webp"}:
                raise InstallError("release zip entries do not form one complete pet package")
            package = root / next(iter(roots))
            package.mkdir()
            for item in files:
                unix_mode = (item.external_attr >> 16) & 0o170000
                if unix_mode == 0o120000:
                    raise InstallError("symbolic links are not accepted in release zips")
                leaf = PurePosixPath(item.filename).parts[1]
                (package / leaf).write_bytes(archive.read(item))
        yield package


@contextmanager
def _install_lock(pets_root: Path) -> Iterator[None]:
    pets_root.mkdir(parents=True, exist_ok=True)
    lock = pets_root / ".kiki-petlab.lock"
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise InstallError(
            f"another operation may be active: {lock}. "
            "If no installer is running, use recover-lock --yes."
        ) from exc
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(
                {
                    "pid": os.getpid(),
                    "createdAt": datetime.now(timezone.utc).isoformat(),
                },
                handle,
            )
            handle.write("\n")
        yield
    finally:
        lock.unlink(missing_ok=True)


def _backup_root(pets_root: Path, pet_id: str) -> Path:
    return _within(pets_root / ".kiki-backups" / pet_id, pets_root)


def list_backups(codex_home: Path, pet_id: str) -> list[Path]:
    pets_root = codex_home.resolve() / "pets"
    root = _backup_root(pets_root, pet_id)
    if not root.is_dir():
        return []
    return sorted((path for path in root.iterdir() if path.is_dir()), reverse=True)


def _move_current_to_backup(
    destination: Path,
    pets_root: Path,
    pet_id: str,
    reason: str,
) -> Path | None:
    if not destination.exists():
        return None
    root = _backup_root(pets_root, pet_id)
    root.mkdir(parents=True, exist_ok=True)
    backup = root / f"{_timestamp()}-{reason}"
    os.replace(destination, backup)
    return backup


def install_pet(
    source: Path,
    *,
    codex_home: Path,
    dry_run: bool = False,
) -> dict[str, object]:
    codex_home = codex_home.expanduser().resolve()
    pets_root = codex_home / "pets"
    with materialize_source(source) as package:
        report = validate_package(package, strict=True)
        if not report.ok or report.manifest is None:
            codes = ", ".join(item.code for item in report.diagnostics) or "unknown"
            raise InstallError(f"source package failed strict validation: {codes}")
        pet_id = str(report.manifest["id"])
        destination = _within(pets_root / pet_id, pets_root)
        plan = {
            "operation": "install",
            "petId": pet_id,
            "source": str(source.resolve()),
            "destination": str(destination),
            "wouldBackupExisting": destination.exists(),
            "dryRun": dry_run,
        }
        if dry_run:
            return plan

        with _install_lock(pets_root):
            stage = _within(pets_root / f".kiki-stage-{uuid.uuid4().hex}", pets_root)
            backup: Path | None = None
            try:
                _copy_package(package, stage)
                staged_report = validate_package(stage, strict=True)
                if not staged_report.ok:
                    raise InstallError("staged copy failed validation")
                backup = _move_current_to_backup(
                    destination, pets_root, pet_id, "replaced"
                )
                os.replace(stage, destination)
            except Exception:
                if stage.exists():
                    shutil.rmtree(stage)
                if backup is not None and backup.exists() and not destination.exists():
                    os.replace(backup, destination)
                raise

        return {
            **plan,
            "installed": True,
            "backup": str(backup) if backup else None,
        }


def uninstall_pet(
    pet_id: str,
    *,
    codex_home: Path,
    dry_run: bool = False,
) -> dict[str, object]:
    codex_home = codex_home.expanduser().resolve()
    pets_root = codex_home / "pets"
    destination = _within(pets_root / pet_id, pets_root)
    plan = {
        "operation": "uninstall",
        "petId": pet_id,
        "destination": str(destination),
        "present": destination.is_dir(),
        "dryRun": dry_run,
    }
    if dry_run or not destination.is_dir():
        return plan
    with _install_lock(pets_root):
        backup = _move_current_to_backup(destination, pets_root, pet_id, "uninstalled")
    return {**plan, "uninstalled": True, "backup": str(backup)}


def rollback_pet(
    pet_id: str,
    *,
    codex_home: Path,
    backup_name: str | None = None,
    dry_run: bool = False,
) -> dict[str, object]:
    codex_home = codex_home.expanduser().resolve()
    pets_root = codex_home / "pets"
    backups = list_backups(codex_home, pet_id)
    if backup_name:
        candidates = [path for path in backups if path.name == backup_name]
    else:
        candidates = backups[:1]
    if not candidates:
        raise InstallError(f"no matching backup found for {pet_id}")
    selected = candidates[0]
    report = validate_package(selected, strict=True)
    if not report.ok:
        codes = ", ".join(item.code for item in report.diagnostics) or "unknown"
        raise InstallError(f"selected backup failed strict validation: {codes}")

    destination = _within(pets_root / pet_id, pets_root)
    plan = {
        "operation": "rollback",
        "petId": pet_id,
        "backup": str(selected),
        "destination": str(destination),
        "wouldBackupExisting": destination.is_dir(),
        "dryRun": dry_run,
    }
    if dry_run:
        return plan

    with _install_lock(pets_root):
        stage = _within(pets_root / f".kiki-stage-{uuid.uuid4().hex}", pets_root)
        current_backup: Path | None = None
        try:
            _copy_package(selected, stage)
            current_backup = _move_current_to_backup(
                destination, pets_root, pet_id, "pre-rollback"
            )
            os.replace(stage, destination)
        except Exception:
            if stage.exists():
                shutil.rmtree(stage)
            if (
                current_backup is not None
                and current_backup.exists()
                and not destination.exists()
            ):
                os.replace(current_backup, destination)
            raise
    return {
        **plan,
        "restored": True,
        "currentBackup": str(current_backup) if current_backup else None,
    }


def recover_lock(*, codex_home: Path, confirmed: bool) -> dict[str, object]:
    pets_root = codex_home.expanduser().resolve() / "pets"
    lock = _within(pets_root / ".kiki-petlab.lock", pets_root)
    if not confirmed:
        raise InstallError("recover-lock requires --yes after checking for active installers")
    existed = lock.is_file()
    lock.unlink(missing_ok=True)
    return {"operation": "recover-lock", "lock": str(lock), "removed": existed}
