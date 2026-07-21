from __future__ import annotations

import os
import threading
import webbrowser

from web_app import APP_TITLE, APP_VERSION, app


def _open_browser(host: str, port: int) -> None:
    if os.getenv("SEO_AUDIT_AUTO_OPEN_BROWSER", "1").strip().lower() in {"0", "false", "no", "off"}:
        return
    try:
        webbrowser.open(f"http://{host}:{port}")
    except Exception:
        pass


if __name__ == "__main__":
    host = os.getenv("SEO_AUDIT_HOST", "127.0.0.1")
    port = int(os.getenv("SEO_AUDIT_PORT", "5000"))
    threading.Timer(1.2, _open_browser, args=(host, port)).start()
    print(f"{APP_TITLE} {APP_VERSION} -> http://{host}:{port}")
    app.run(host=host, port=port, debug=False, threaded=True)
