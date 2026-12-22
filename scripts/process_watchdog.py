"""Windows-native process-tree timeout watchdog for Power of Now OS.

Terminates hanging subprocesses AND all nested child processes (yt-dlp, ffmpeg,
chromium, etc.) via ``taskkill /PID <pid> /T /F`` on Windows or process-group
signals on POSIX so zero orphan processes remain after a timeout.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

_SCRIPTS_DIR = Path(__file__).resolve().parent
_ROOT_DIR = _SCRIPTS_DIR.parent

_SUBPROCESS_RUNNER = """
import importlib, json, sys, traceback
from pathlib import Path

in_path, out_path = sys.argv[1], sys.argv[2]
scripts_dir = str(Path(__file__).resolve().parent) if "__file__" in globals() else sys.argv[3]
if scripts_dir not in sys.path:
    sys.path.insert(0, scripts_dir)

payload = json.loads(Path(in_path).read_text(encoding="utf-8"))
try:
    mod = importlib.import_module(payload["module"])
    fn = getattr(mod, payload["func"])
    res = fn(**(payload.get("kwargs") or {}))
    Path(out_path).write_text(json.dumps({"ok": True, "result": res}, ensure_ascii=False, default=str), encoding="utf-8")
except Exception as exc:
    Path(out_path).write_text(
        json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}", "traceback": traceback.format_exc()[-1200:]}, ensure_ascii=False),
        encoding="utf-8",
    )
"""


def kill_process_tree(pid: int) -> None:
    """Force-terminate a process and all of its descendants cleanly."""
    if not pid or pid <= 0:
        return
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                check=False,
            )
        except Exception:
            pass
    else:
        try:
            pgid = os.getpgid(pid)
            os.killpg(pgid, signal.SIGKILL)
        except Exception:
            try:
                os.kill(pid, signal.SIGKILL)
            except Exception:
                pass


def run_callable_with_watchdog(
    module_name: str,
    func_name: str,
    kwargs: dict[str, Any],
    timeout_s: float,
) -> tuple[bool, Any, str | None]:
    """Run ``module_name.func_name(**kwargs)`` inside an isolated subprocess tree with hard timeout.

    Returns ``(ok, result, error)``. On timeout, kills the full process tree and
    returns ``(False, None, f"timeout_after_{int(timeout_s)}s")``.
    """
    if timeout_s <= 0:
        raise ValueError("timeout_s must be positive")

    in_fd, in_path = tempfile.mkstemp(prefix="pon_wd_in_", suffix=".json")
    out_fd, out_path = tempfile.mkstemp(prefix="pon_wd_out_", suffix=".json")
    os.close(in_fd)
    os.close(out_fd)

    proc: subprocess.Popen[Any] | None = None
    try:
        Path(in_path).write_text(
            json.dumps({"module": module_name, "func": func_name, "kwargs": kwargs}, ensure_ascii=False),
            encoding="utf-8",
        )
        popen_kwargs: dict[str, Any] = {
            "cwd": str(_ROOT_DIR),
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if os.name == "nt":
            popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            popen_kwargs["start_new_session"] = True

        proc = subprocess.Popen(
            [sys.executable, "-c", _SUBPROCESS_RUNNER, in_path, out_path, str(_SCRIPTS_DIR)],
            **popen_kwargs,
        )
        proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        if proc is not None:
            kill_process_tree(proc.pid)
            try:
                proc.kill()
            except Exception:
                pass
            try:
                proc.wait(timeout=5)
            except Exception:
                pass
        return False, None, f"timeout_after_{int(timeout_s)}s"
    except Exception as exc:
        if proc is not None:
            kill_process_tree(proc.pid)
        return False, None, f"watchdog_launch_error: {exc}"
    finally:
        # Read result before deleting out_path
        data: dict[str, Any] | None = None
        try:
            raw = Path(out_path).read_text(encoding="utf-8").strip()
            if raw:
                data = json.loads(raw)
        except Exception:
            data = None
        for tmp_p in (in_path, out_path):
            try:
                Path(tmp_p).unlink(missing_ok=True)
            except OSError:
                pass

    if not isinstance(data, dict):
        return False, None, "watchdog_no_output"
    if data.get("ok"):
        return True, data.get("result"), None
    return False, None, str(data.get("error") or "watchdog_child_error")
