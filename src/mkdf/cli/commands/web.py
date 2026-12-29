import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional, Tuple

import psutil
import typer

from mkdf.utils import find_free_port

web = typer.Typer(invoke_without_command=True)

PID_FILE = Path.home() / ".config" / "mkdf" / "web.pid"
APP = "mkdf.web.server:app"


def _read_state() -> Optional[Tuple[int, Optional[int]]]:
    """Return (pid, port) from the PID file, or None if it is missing or unreadable."""
    try:
        parts = PID_FILE.read_text().split()
        pid = int(parts[0])
        port = int(parts[1]) if len(parts) > 1 else None
        return pid, port
    except (FileNotFoundError, ValueError, IndexError):
        return None


def _write_state(pid: int, port: int) -> None:
    PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    PID_FILE.write_text(f"{pid} {port}\n")


def _is_mkdf_server(pid: int) -> bool:
    """True only when `pid` is alive AND is an MKDF web server.

    The PID file can outlive the server (crash, reboot): the number may then belong to any other
    program, which `mkdf web stop` must never signal and `mkdf web` must not mistake for itself.
    """
    try:
        cmd = psutil.Process(pid).cmdline()
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        return False
    if any(APP in part for part in cmd):  # detached: python -m uvicorn mkdf.web.server:app
        return True
    # --no-detach: the PID is the `mkdf web ...` process itself
    return "web" in cmd and any(os.path.basename(part) in ("mkdf", "mkdf.exe") for part in cmd[:3])


def is_server_running() -> bool:
    state = _read_state()
    if state is None:
        return False
    if _is_mkdf_server(state[0]):
        return True
    PID_FILE.unlink(missing_ok=True)  # stale file: the recorded process is gone or is not ours
    return False


def _default_port() -> int:
    from mkdf.config.config_manager import ConfigManager

    return int(ConfigManager().get("web_port_start", 9500))


def _wait_for_port(port: int, timeout: float = 15.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.3)
    return False


@web.callback()
def web_default(
    ctx: typer.Context,
    port: int = typer.Option(None, "--port", "-p", min=1024, max=65535, help="Port to listen on (same as `mkdf web start`)"),
    detach: bool = typer.Option(True, "--detach/--no-detach", help="Run in the background (default) or in this terminal"),
):
    """Launch the web interface. Without a command, `mkdf web` starts the server (like `mkdf web start`)."""
    if ctx.invoked_subcommand is None:
        start_web_server(port=port, detach=detach)


@web.command("start")
def start_web_server(
    port: int = typer.Option(None, "--port", "-p", min=1024, max=65535, help="Port to listen on (first free port from there; default from config, 9500)"),
    detach: bool = typer.Option(True, "--detach/--no-detach", help="Run in the background (default) or in this terminal"),
):
    """Start the MKDF web interface (pages and API)."""
    if is_server_running():
        pid, running_port = _read_state()
        print(f"Server already running with PID {pid}" + (f" on http://localhost:{running_port}" if running_port else "") + ".")
        raise typer.Exit()

    wanted = port or _default_port()
    chosen = find_free_port(wanted)
    if chosen != wanted:
        print(f"⚠️  Port {wanted} is busy, using {chosen} instead")

    print(f"🚀 MKDF Web: http://localhost:{chosen}")

    if not detach:
        import uvicorn

        _write_state(os.getpid(), chosen)
        try:
            uvicorn.run(APP, host="127.0.0.1", port=chosen)
        finally:
            PID_FILE.unlink(missing_ok=True)
        return

    log_file = PID_FILE.parent / "web.log"
    PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "ab") as log:
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", APP, "--host", "127.0.0.1", "--port", str(chosen)],
            stdout=log,
            stderr=log,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
    _write_state(proc.pid, chosen)

    if _wait_for_port(chosen):
        print(f"Server started in the background (PID {proc.pid}). Stop it with: mkdf web stop")
    else:
        PID_FILE.unlink(missing_ok=True)
        print(f"Server did not start in time, see {log_file}")
        raise typer.Exit(code=1)


@web.command("stop")
def stop_web_server():
    """Stops the MKDF web server."""
    state = _read_state()
    if state is None or not _is_mkdf_server(state[0]):
        PID_FILE.unlink(missing_ok=True)
        print("Server is not running.")
        return

    pid = state[0]
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"Server with PID {pid} stopped.")
    except ProcessLookupError as e:
        print(f"Error stopping server: {e}")
    PID_FILE.unlink(missing_ok=True)


@web.command("status")
def server_status():
    """Checks the status of the MKDF web server."""
    if is_server_running():
        pid, port = _read_state()
        where = f" on http://localhost:{port}" if port else ""
        print(f"Server is running with PID {pid}{where}.")
    else:
        PID_FILE.unlink(missing_ok=True)
        print("Server is not running.")
