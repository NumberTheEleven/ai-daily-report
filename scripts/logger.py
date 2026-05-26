"""Custom step logger for daily report pipeline.

Every key step records: start time, end time, status, and context for failures.
Future troubleshooting reads this log, not system-level logs.
"""

import sys
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Optional


class StepLogger:
    """Logs pipeline steps with timing, status, and failure context."""

    def __init__(self, log_path: Path):
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(log_path, "w", encoding="utf-8")
        self._step_count = 0
        self._fail_count = 0
        self._start_time = time.time()

    def _write(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        self._file.write(line + "\n")
        self._file.flush()
        print(line, file=sys.stderr)

    def step_start(self, name: str, context: str = ""):
        self._step_count += 1
        ctx = f" | {context}" if context else ""
        self._write(f"STEP#{self._step_count} START  {name}{ctx}")

    def step_ok(self, detail: str = ""):
        d = f" — {detail}" if detail else ""
        self._write(f"          OK{d}")

    def step_fail(self, reason: str, context: Optional[dict] = None):
        self._fail_count += 1
        self._write(f"          FAIL  {reason}")
        if context:
            for k, v in context.items():
                self._write(f"          CTX   {k}: {v}")

    def step_error(self, exc: Exception, context: Optional[dict] = None):
        self._fail_count += 1
        self._write(f"          ERROR {type(exc).__name__}: {exc}")
        if context:
            for k, v in context.items():
                self._write(f"          CTX   {k}: {v}")
        tb = traceback.format_exc()
        # Only log last 3 frames of traceback to avoid noise
        for line in tb.strip().split("\n")[-6:]:
            self._write(f"          TRACE {line}")

    def summary(self):
        elapsed = time.time() - self._start_time
        status = "OK" if self._fail_count == 0 else f"FAILED ({self._fail_count} errors)"
        self._write(f"SUMMARY {self._step_count} steps, {elapsed:.1f}s, {status}")

    def close(self):
        self.summary()
        self._file.close()

    def path(self) -> Path:
        return self.log_path
