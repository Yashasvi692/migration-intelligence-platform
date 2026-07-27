import os


def main() -> None:
    environment = os.getenv("APP_ENV", "development")
    debug = os.getenv("APP_DEBUG", "true")
    host = os.getenv("APP_HOST", "0.0.0.0")
    port = os.getenv("APP_PORT", "8000")

    print(f"[backend] Environment: {environment}")
    print(f"[backend] Debug: {debug}")
    print(f"[backend] Host: {host}")
    print(f"[backend] Port: {port}")
    print("[backend] Backend environment ready.")


if __name__ == "__main__":
    main()
