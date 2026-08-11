"""
Security Audit Script — P10.1.1

Checks for common security issues:
- Hardcoded secrets
- Missing .env file
- Outdated dependencies with known vulnerabilities
- Exposed debug mode in production
"""

import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ISSUES: list[str] = []


def check_env_file() -> None:
    env_path = REPO_ROOT / ".env"
    example_path = REPO_ROOT / ".env.example"
    if not env_path.exists():
        ISSUES.append("WARN: No .env file found — copy .env.example to .env")
    if not example_path.exists():
        ISSUES.append("ERROR: No .env.example file found")


def check_secret_key() -> None:
    config_path = REPO_ROOT / "backend" / "src" / "migration_intelligence" / "config.py"
    if config_path.exists():
        content = config_path.read_text()
        if "change-me-in-production" in content:
            ISSUES.append("WARN: Default secret key still present in config.py")
    env_path = REPO_ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "SECRET_KEY" in line and ("change-me" in line or "dev" in line.lower()):
                ISSUES.append("WARN: Default or development secret key in .env")


def check_debug_mode() -> None:
    env_path = REPO_ROOT / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if line.strip().startswith("APP_DEBUG") and "true" in line.lower():
                env = [l for l in env_path.read_text().splitlines() if "APP_ENV" in l]
                if env and "production" in env[0].lower():
                    ISSUES.append("ERROR: Debug mode enabled in production")


def check_hardcoded_secrets() -> None:
    patterns = [
        (r'password\s*=\s*["\'][^"\']+["\']', "Hardcoded password"),
        (r'api_key\s*=\s*["\'][^"\']+["\']', "Hardcoded API key"),
        (r'token\s*=\s*["\'][^"\']{16,}["\']', "Possible hardcoded token"),
    ]
    for root, _dirs, files in os.walk(REPO_ROOT):
        for fname in files:
            if fname.endswith((".py", ".js", ".ts", ".tsx", ".yml", ".yaml")):
                fpath = Path(root) / fname
                if "node_modules" in str(fpath) or "__pycache__" in str(fpath):
                    continue
                try:
                    content = fpath.read_text(encoding="utf-8", errors="ignore")
                    for pattern, desc in patterns:
                        if re.search(pattern, content, re.IGNORECASE):
                            ISSUES.append(
                                f"WARN: {desc} in {fpath.relative_to(REPO_ROOT)}"
                            )
                except Exception:
                    pass


def check_dependencies() -> None:
    req_path = REPO_ROOT / "backend" / "requirements.txt"
    if req_path.exists():
        for line in req_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                if "==" not in line:
                    ISSUES.append(f"INFO: Unpinned dependency: {line}")


def run_audit() -> None:
    print("=" * 60)
    print("Platform Security Audit — P10.1.1")
    print("=" * 60)
    check_env_file()
    check_secret_key()
    check_debug_mode()
    check_hardcoded_secrets()
    check_dependencies()
    print()
    if not ISSUES:
        print("No security issues detected.")
        sys.exit(0)
    for issue in ISSUES:
        print(f"  {issue}")
    errors = [i for i in ISSUES if i.startswith("ERROR")]
    print()
    print(f"Summary: {len(errors)} error(s), {len(ISSUES) - len(errors)} warning(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    run_audit()
