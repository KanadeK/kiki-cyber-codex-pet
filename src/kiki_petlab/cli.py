"""Command line interface for validation, packaging, and safe local installs."""

from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path

from .atlas import validate_package
from .installer import (
    InstallError,
    default_codex_home,
    install_pet,
    list_backups,
    recover_lock,
    rollback_pet,
    uninstall_pet,
)
from .packaging import build_release, write_release_metadata


def _add_output_flag(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kiki-pet",
        description="Validate, package, install, and recover the Kiki Codex pet.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="validate a pet package")
    validate.add_argument("package", nargs="?", default="pet", type=Path)
    validate.add_argument("--strict", action="store_true", help="treat warnings as failures")
    _add_output_flag(validate)

    package = subparsers.add_parser("package", help="build a deterministic release zip")
    package.add_argument("package", nargs="?", default="pet", type=Path)
    package.add_argument("--output", type=Path, required=True)
    package.add_argument("--version", default="0.1.0")
    package.add_argument("--manifest", type=Path)
    package.add_argument("--checksums", type=Path)
    _add_output_flag(package)

    install = subparsers.add_parser("install", help="install after strict validation")
    install.add_argument("--source", type=Path, required=True)
    install.add_argument("--codex-home", type=Path, default=default_codex_home())
    install.add_argument("--dry-run", action="store_true")
    _add_output_flag(install)

    uninstall = subparsers.add_parser(
        "uninstall", help="move an installed pet into recoverable backup storage"
    )
    uninstall.add_argument("--id", default="kiki-cyber-squirrel")
    uninstall.add_argument("--codex-home", type=Path, default=default_codex_home())
    uninstall.add_argument("--dry-run", action="store_true")
    _add_output_flag(uninstall)

    rollback = subparsers.add_parser(
        "rollback", help="restore a validated backup without consuming it"
    )
    rollback.add_argument("--id", default="kiki-cyber-squirrel")
    rollback.add_argument("--backup")
    rollback.add_argument("--codex-home", type=Path, default=default_codex_home())
    rollback.add_argument("--dry-run", action="store_true")
    _add_output_flag(rollback)

    backups = subparsers.add_parser("backups", help="list recoverable backups")
    backups.add_argument("--id", default="kiki-cyber-squirrel")
    backups.add_argument("--codex-home", type=Path, default=default_codex_home())
    _add_output_flag(backups)

    doctor = subparsers.add_parser(
        "doctor", help="inspect the source package and local install state"
    )
    doctor.add_argument("--source", type=Path, default=Path("pet"))
    doctor.add_argument("--codex-home", type=Path, default=default_codex_home())
    _add_output_flag(doctor)

    unlock = subparsers.add_parser(
        "recover-lock", help="remove a stale installer lock after manual verification"
    )
    unlock.add_argument("--codex-home", type=Path, default=default_codex_home())
    unlock.add_argument("--yes", action="store_true")
    _add_output_flag(unlock)
    return parser


def _human(data: dict[str, object]) -> str:
    if "diagnostics" in data:
        status = "PASS" if data.get("ok") else "FAIL"
        lines = [f"{status}: {data.get('package', 'pet')}"]
        for item in data.get("diagnostics", []):
            if isinstance(item, dict):
                lines.append(
                    f"  {str(item.get('severity', 'error')).upper()} "
                    f"{item.get('code')}: {item.get('message')}"
                )
                if item.get("repair"):
                    lines.append(f"    repair: {item['repair']}")
        return "\n".join(lines)
    return json.dumps(data, indent=2, ensure_ascii=False)


def _emit(data: dict[str, object], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(_human(data))


def run(args: argparse.Namespace) -> int:
    if args.command == "validate":
        report = validate_package(args.package, strict=args.strict)
        _emit(report.to_dict(), as_json=args.json)
        return 0 if report.ok else 1
    if args.command == "package":
        metadata = build_release(args.package, args.output, version=args.version)
        manifest_path = args.manifest or args.output.with_suffix(".json")
        checksums_path = args.checksums or args.output.parent / "SHA256SUMS"
        write_release_metadata(
            metadata,
            manifest_path=manifest_path,
            checksums_path=checksums_path,
        )
        _emit(metadata, as_json=args.json)
        return 0
    if args.command == "install":
        result = install_pet(
            args.source, codex_home=args.codex_home, dry_run=args.dry_run
        )
        _emit(result, as_json=args.json)
        return 0
    if args.command == "uninstall":
        result = uninstall_pet(
            args.id, codex_home=args.codex_home, dry_run=args.dry_run
        )
        _emit(result, as_json=args.json)
        return 0
    if args.command == "rollback":
        result = rollback_pet(
            args.id,
            codex_home=args.codex_home,
            backup_name=args.backup,
            dry_run=args.dry_run,
        )
        _emit(result, as_json=args.json)
        return 0
    if args.command == "backups":
        paths = list_backups(args.codex_home, args.id)
        _emit(
            {"petId": args.id, "backups": [str(path) for path in paths]},
            as_json=args.json,
        )
        return 0
    if args.command == "doctor":
        source = validate_package(args.source, strict=True)
        install_dir = args.codex_home.expanduser().resolve() / "pets" / "kiki-cyber-squirrel"
        installed = (
            validate_package(install_dir, strict=True).to_dict()
            if install_dir.is_dir()
            else None
        )
        result = {
            "ok": source.ok and (installed is None or bool(installed["ok"])),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "codexHome": str(args.codex_home.expanduser().resolve()),
            "source": source.to_dict(),
            "installed": installed,
            "backups": [
                str(path)
                for path in list_backups(args.codex_home, "kiki-cyber-squirrel")
            ],
        }
        _emit(result, as_json=args.json)
        return 0 if result["ok"] else 1
    if args.command == "recover-lock":
        result = recover_lock(codex_home=args.codex_home, confirmed=args.yes)
        _emit(result, as_json=args.json)
        return 0
    raise AssertionError(f"unhandled command: {args.command}")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (InstallError, ValueError, OSError) as exc:
        data = {
            "ok": False,
            "error": type(exc).__name__,
            "message": str(exc),
            "repair": "Run kiki-pet doctor --json, then follow docs/REPAIR.md.",
        }
        _emit(data, as_json=getattr(args, "json", False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
