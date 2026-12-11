"""Run PDF parsing in a separate, resource-limited process.

The parent never parses untrusted PDFs in-process. The child:
* gets the bytes on stdin, returns JSON on stdout,
* on Linux runs with RLIMIT_AS (memory), RLIMIT_CPU and RLIMIT_FSIZE limits,
* is killed after a wall-clock timeout.

Production should additionally run workers in a container with no network egress and a read-only
filesystem (see docs/security.md). On Windows dev machines the rlimits are unavailable; the timeout still applies.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from app.core.config import get_settings


BACKEND_ROOT = str(Path(__file__).resolve().parents[3])


class IsolatedParseError(RuntimeError):
    pass


def _limits(mem_mb: int, cpu_s: int):
    def apply() -> None:
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (mem_mb * 1024 * 1024, mem_mb * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))  # child may not write files
    return apply


def run_isolated(module: str, data: bytes, args: list[str] | None = None, timeout: int | None = None) -> dict[str, Any]:
    s = get_settings()
    timeout = timeout or s.parser_timeout_seconds
    kwargs: dict[str, Any] = {}
    if sys.platform.startswith("linux"):
        kwargs["preexec_fn"] = _limits(s.parser_memory_limit_mb, timeout)
    try:
        proc = subprocess.run([sys.executable, "-m", module, *(args or [])], input=data, capture_output=True,
                              timeout=timeout, check=False, cwd=BACKEND_ROOT, **kwargs)
    except subprocess.TimeoutExpired as exc:
        raise IsolatedParseError("Processing took too long and was stopped") from exc
    if proc.returncode != 0:
        raise IsolatedParseError("The document could not be parsed safely")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise IsolatedParseError("Parser returned invalid output") from exc
