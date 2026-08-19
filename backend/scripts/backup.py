"""
Backup & Restore Utility — P10.3.2

Backs up the PostgreSQL database using pg_dump (custom format) together with
key configuration files. Requires PostgreSQL client tools (pg_dump /
pg_restore) to be available on PATH.
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BACKUP_DIR = REPO_ROOT / ".backups"

DEFAULT_DATABASE_URL = (
    "postgresql+asyncpg://postgres:postgres@localhost:5432/migration_intelligence"
)


def _load_env() -> None:
    if load_dotenv is not None:
        load_dotenv(REPO_ROOT / ".env")


class DatabaseConfig:
    """Connection settings parsed from a SQLAlchemy-style DATABASE_URL."""

    def __init__(self, database_url: str) -> None:
        parsed = urlparse(database_url)
        self.user = unquote(parsed.username or "postgres")
        self.password = unquote(parsed.password or "")
        self.host = parsed.hostname or "localhost"
        self.port = parsed.port or 5432
        self.dbname = parsed.path.lstrip("/") or "migration_intelligence"

    def env(self) -> dict[str, str]:
        env = os.environ.copy()
        if self.password:
            env["PGPASSWORD"] = self.password
        return env

    def args(self) -> list[str]:
        return [
            "-U",
            self.user,
            "-h",
            self.host,
            "-p",
            str(self.port),
            "-d",
            self.dbname,
        ]


def resolve_database_url() -> str:
    _load_env()
    return os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)


def ensure_backup_dir() -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    return BACKUP_DIR


def require_binary(name: str) -> None:
    if shutil.which(name) is None:
        print(f"'{name}' not found on PATH. Install the PostgreSQL client tools.")
        sys.exit(1)


def run(cmd: list[str], env: dict[str, str]) -> None:
    try:
        result = subprocess.run(
            cmd, env=env, check=True, capture_output=True, text=True
        )
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.strip() or exc.stdout.strip() or str(exc)
        print(f"Command failed ({cmd[0]}): {detail}")
        sys.exit(1)
    if result.stderr.strip():
        print(result.stderr.strip())


def backup_database(database_url: str | None = None) -> Path:
    cfg = DatabaseConfig(database_url or resolve_database_url())
    require_binary("pg_dump")
    ensure_backup_dir()
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"pg_db_{timestamp}.dump"
    cmd = ["pg_dump", "-Fc"] + cfg.args() + ["-f", str(backup_path)]
    print(f"Backing up database '{cfg.dbname}' ...")
    run(cmd, cfg.env())
    print(f"Database backed up to {backup_path}")
    return backup_path


def backup_env() -> Path | None:
    env_path = REPO_ROOT / ".env"
    if not env_path.exists():
        print("No .env file found to back up")
        return None
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"env_{timestamp}"
    shutil.copy2(env_path, backup_path)
    print(f"Environment backed up to {backup_path}")
    return backup_path


def list_backups() -> list[Path]:
    if not BACKUP_DIR.exists():
        return []
    return sorted(BACKUP_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)


def restore_database(
    backup_name: str,
    database_url: str | None = None,
    assume_yes: bool = False,
) -> None:
    backup_path = BACKUP_DIR / backup_name
    if not backup_path.exists():
        print(f"Backup not found: {backup_path}")
        sys.exit(1)
    cfg = DatabaseConfig(database_url or resolve_database_url())
    require_binary("pg_restore")
    if not assume_yes:
        answer = input(
            f"Restore will drop all objects in database '{cfg.dbname}' and "
            f"replace them from '{backup_path.name}'. Continue? [y/N] "
        )
        if answer.strip().lower() not in ("y", "yes"):
            print("Restore cancelled")
            return
    cmd = (
        ["pg_restore", "--clean", "--if-exists", "--no-owner"]
        + cfg.args()
        + [str(backup_path)]
    )
    print(f"Restoring database '{cfg.dbname}' ...")
    run(cmd, cfg.env())
    print(f"Database restored from {backup_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Backup and restore utility")
    parser.add_argument(
        "--database-url",
        default=None,
        help="Override DATABASE_URL (defaults to DATABASE_URL env or .env)",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("backup", help="Create a new backup")
    sub.add_parser("list", help="List available backups")

    restore_parser = sub.add_parser("restore", help="Restore from a backup")
    restore_parser.add_argument("backup_name", help="Backup filename to restore from")
    restore_parser.add_argument(
        "-y", "--yes", action="store_true", help="Skip confirmation prompt"
    )

    args = parser.parse_args()

    if args.command == "backup":
        ensure_backup_dir()
        backup_database(args.database_url)
        backup_env()
    elif args.command == "list":
        backups = list_backups()
        if backups:
            print("Available backups:")
            for b in backups:
                print(f"  {b.name}")
        else:
            print("No backups found")
    elif args.command == "restore":
        restore_database(args.backup_name, args.database_url, args.yes)
    else:
        parser.print_help()
