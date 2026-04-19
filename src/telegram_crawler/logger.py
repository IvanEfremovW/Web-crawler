import logging
import os
from pathlib import Path


def setup_logging() -> None:
    log_dir = Path(os.getenv("LOG_DIR", "/app/logs"))
    fmt = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
    handlers: list[logging.Handler] = [logging.StreamHandler()]

    # In CI/local environments /app may be unavailable or read-only.
    # Fall back to console logging instead of failing on import.
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_dir / "app.log", encoding="utf-8"))
    except OSError:
        pass

    logging.basicConfig(
        level=logging.INFO,
        format=fmt,
        handlers=handlers,
    )
