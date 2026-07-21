from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any
from urllib.request import urlopen

APP_TITLE = "SEO Audit Suite"
ROOT = Path(__file__).resolve().parent


def _find_free_port(preferred: int = 5000, host: str = "127.0.0.1") -> int:
    if preferred > 0:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, preferred))
                return preferred
            except OSError:
                pass
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, 0))
        return int(s.getsockname()[1])


def _wait_for_http(url: str, timeout: float = 25.0) -> bool:
    started = time.perf_counter()
    while time.perf_counter() - started < timeout:
        try:
            with urlopen(url, timeout=2) as resp:  # nosec: local self-check only
                if 200 <= getattr(resp, "status", 200) < 500:
                    return True
        except Exception:
            time.sleep(0.35)
    return False


def _start_flask_server(host: str, port: int, debug: bool = False) -> threading.Thread:
    # Import here so packaging probes can import this file without loading the full Flask app.
    from web_app import app  # type: ignore

    def run() -> None:
        app.run(host=host, port=port, debug=debug, use_reloader=False, threaded=True)

    thread = threading.Thread(target=run, name="SEOAuditFlaskServer", daemon=True)
    thread.start()
    return thread


def _open_pywebview(url: str, title: str, width: int, height: int, resizable: bool = True) -> bool:
    try:
        import webview  # type: ignore
    except Exception:
        return False
    try:
        webview.create_window(title, url, width=width, height=height, resizable=resizable, text_select=True)
        webview.start(debug=False)
        return True
    except Exception as exc:
        print(f"[desktop-shell] pywebview açılamadı, tarayıcıya düşülüyor: {exc}", file=sys.stderr)
        return False


def launch(
    host: str = "127.0.0.1",
    port: int = 5000,
    mode: str = "auto",
    title: str = APP_TITLE,
    width: int = 1440,
    height: int = 920,
    open_path: str = "/",
    debug: bool = False,
) -> dict[str, Any]:
    actual_port = _find_free_port(port, host)
    base_url = f"http://{host}:{actual_port}"
    path = open_path if open_path.startswith("/") else f"/{open_path}"
    url = base_url + path
    health_url = base_url + "/api/health"
    _start_flask_server(host, actual_port, debug=debug)
    ready = _wait_for_http(health_url, timeout=30)
    if not ready:
        raise RuntimeError(f"Flask uygulaması zamanında başlamadı: {health_url}")

    print(f"[desktop-shell] SEO Audit Suite çalışıyor: {url}")
    opened_webview = False
    if mode in {"auto", "webview"}:
        opened_webview = _open_pywebview(url, title, width, height)
        if mode == "webview" and not opened_webview:
            raise RuntimeError("pywebview kurulamadığı veya açılamadığı için webview modu başlatılamadı.")
    if not opened_webview:
        webbrowser.open(url)
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            pass
    return {"ok": True, "url": url, "port": actual_port, "mode": mode, "webview": opened_webview}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SEO Audit Suite local desktop shell launcher")
    parser.add_argument("--host", default=os.getenv("SEO_AUDIT_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("SEO_AUDIT_PORT", "5000")))
    parser.add_argument("--mode", choices=["auto", "webview", "browser"], default=os.getenv("SEO_AUDIT_SHELL_MODE", "auto"))
    parser.add_argument("--title", default=os.getenv("SEO_AUDIT_WINDOW_TITLE", APP_TITLE))
    parser.add_argument("--width", type=int, default=int(os.getenv("SEO_AUDIT_WINDOW_WIDTH", "1440")))
    parser.add_argument("--height", type=int, default=int(os.getenv("SEO_AUDIT_WINDOW_HEIGHT", "920")))
    parser.add_argument("--open-path", default=os.getenv("SEO_AUDIT_OPEN_PATH", "/"))
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args(argv)
    try:
        launch(**vars(args))
        return 0
    except Exception as exc:
        print(f"[desktop-shell] Hata: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
