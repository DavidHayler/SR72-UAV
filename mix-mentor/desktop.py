"""Launch the Intelligent Vocal and Music Mixing Studio as a desktop app.

Starts the app's engine in the background and shows it in its own window
(Microsoft Edge WebView2 on Windows, via pywebview). Closing the window stops everything.
If pywebview is missing, it falls back to opening your normal web browser.
"""
from __future__ import annotations

import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
TITLE = "Intelligent Vocal and Music Mixing Studio"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_until_up(url: str, proc: subprocess.Popen, timeout: float = 90) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url + "/_stcore/health", timeout=2) as r:
                if r.status == 200:
                    return True
        except OSError:
            time.sleep(0.4)
    return False


def start_server(port: int) -> subprocess.Popen:
    python = Path(sys.executable)
    # pythonw.exe has no console; the engine needs a normal python.exe next to it.
    if python.name.lower() == "pythonw.exe":
        python = python.with_name("python.exe")
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    log = open(APP_DIR / "studio.log", "w")
    return subprocess.Popen(
        [str(python), "-m", "streamlit", "run", str(APP_DIR / "app.py"),
         "--server.headless=true", f"--server.port={port}", "--server.address=127.0.0.1"],
        cwd=str(APP_DIR), stdout=log, stderr=subprocess.STDOUT, creationflags=flags,
    )


def main() -> None:
    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    proc = start_server(port)
    try:
        if not _wait_until_up(url, proc):
            print(f"The studio engine did not start. See {APP_DIR / 'studio.log'} for details.")
            sys.exit(1)
        try:
            import webview  # pywebview
        except ImportError:
            webbrowser.open(url)
            print(f"Opened {url} in your browser. Press Ctrl+C here to quit.")
            proc.wait()
            return
        webview.create_window(TITLE, url, width=1440, height=920, min_size=(1000, 700))
        webview.start()  # blocks until the window is closed
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
