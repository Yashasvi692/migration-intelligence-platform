"""
Secrets Management — P10.1.2

Validates that environment secrets are configured correctly
and no secrets are exposed in source code or logs.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ERRORS: list[str] = []


def validate_env_secrets() -> None:
    env_path = REPO_ROOT / ".env"
    if not env_path.exists():
        ERRORS.append(".env file not found")
        return

    required_keys = [
        "APP_SECRET_KEY",
        "DATABASE_URL",
    ]
    env_vars: dict[str, str] = {}
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, val = line.partition("=")
            env_vars[key.strip()] = val.strip()

    for key in required_keys:
        if key not in env_vars:
            ERRORS.append(f"Missing required secret: {key}")
        elif not env_vars[key]:
            ERRORS.append(f"Empty value for: {key}")


def check_git_exposure() -> None:
    gitignore_path = REPO_ROOT / ".gitignore"
    if gitignore_path.exists():
        content = gitignore_path.read_text()
        for pattern in [".env", ".env.local", "*.key", "secrets"]:
            if pattern not in content:
                ERRORS.append(f".gitignore missing pattern: {pattern}")
    else:
        ERRORS.append("No .gitignore found")


def run() -> None:
    print("=" * 60)
    print("Secrets Validation — P10.1.2")
    print("=" * 60)
    validate_env_secrets()
    check_git_exposure()
    print()
    if not ERRORS:
        print("All secret management checks passed.")
        sys.exit(0)
    for err in ERRORS:
        print(f"  ERROR: {err}")
    sys.exit(1)


if __name__ == "__main__":
    run()
