from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .config import LOGS_DIR, RUNS_LEDGER, ensure_dirs

UiLogFn = Callable[[str], None]


class PipelineLogger:
    """Writes timestamped entries to both a persistent log file and an optional UI callback."""

    def __init__(self, run_name: str = "pipeline", ui_callback: UiLogFn | None = None) -> None:
        ensure_dirs()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_path: Path = LOGS_DIR / f"{run_name}_{stamp}.log"
        self.ui_callback = ui_callback

    def __call__(self, message: str) -> None:
        self.info(message)

    def info(self, message: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {message}"
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass
        if self.ui_callback:
            self.ui_callback(line)


def load_run_history() -> list[dict[str, Any]]:
    ensure_dirs()
    if not RUNS_LEDGER.exists():
        return []
    try:
        data = json.loads(RUNS_LEDGER.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def record_run(entry: dict[str, Any]) -> None:
    history = load_run_history()
    history.insert(0, entry)
    history = history[:100]
    RUNS_LEDGER.write_text(json.dumps(history, indent=2), encoding="utf-8")
