"""
Backup & Restore Utility — P10.3.2

Supports backing up the SQLite database and key configuration files.
"""

import shutil
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BACKUP_DIR = REPO_ROOT / ".backups"


def ensure_backup_dir() -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    return BACKUP_DIR


def backup_database() -> Path:
    db_path = REPO_ROOT / "local.db"
    if not db_path.exists():
        print(f"Database not found at {db_path}")
        sys.exit(1)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"local_db_{timestamp}.db"
    shutil.copy2(db_path, backup_path)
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
    backups = sorted(
        BACKUP_DIR.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True
    )
    return backups


def restore_database(backup_name: str) -> None:
    backup_path = BACKUP_DIR / backup_name
    if not backup_path.exists():
        print(f"Backup not found: {backup_path}")
        sys.exit(1)
    db_path = REPO_ROOT / "local.db"
    shutil.copy2(backup_path, db_path)
    print(f"Database restored from {backup_path}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Backup and restore utility")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("backup", help="Create a new backup")
    sub.add_parser("list", help="List available backups")

    restore_parser = sub.add_parser("restore", help="Restore from a backup")
    restore_parser.add_argument("backup_name", help="Backup filename to restore from")

    args = parser.parse_args()

    if args.command == "backup":
        ensure_backup_dir()
        backup_database()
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
        restore_database(args.backup_name)
    else:
        parser.print_help()
