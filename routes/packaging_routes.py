from __future__ import annotations

"""Masaüstü / EXE / shell paketleme route'ları."""

from flask import Blueprint, jsonify, request, send_file
from pathlib import Path
from ops.pyinstaller_builder import build_pyinstaller_package
from ops.pyinstaller_builder import clean_pyinstaller_artifacts
from ops.desktop_packaging import create_portable_source_bundle
from ops.desktop_shell_packaging import create_shell_bundle
from ops.desktop_packaging import desktop_environment_status
from ops.desktop_shell_packaging import desktop_shell_status
from ops.desktop_packaging import latest_desktop_packages
from ops.pyinstaller_builder import latest_exe_packages
from ops.desktop_shell_packaging import latest_shell_packages
from ops.pyinstaller_builder import pyinstaller_status
from core.audit_helpers import safe_int


def create_packaging_routes(*, DESKTOP_PACKAGE_DIR, EXE_BUILD_DIR, SHELL_PACKAGE_DIR, parse_bool) -> Blueprint:
    bp = Blueprint("packaging_routes", __name__)

    @bp.route("/api/desktop/status")
    def api_desktop_status():
        probe = parse_bool(request.args.get("probe_playwright"), False)
        return jsonify(desktop_environment_status(include_playwright_probe=probe))

    @bp.route("/api/desktop/build-package", methods=["POST"])
    def api_desktop_build_package():
        payload = request.get_json(silent=True) or {}
        include_probe = parse_bool(payload.get("probe_playwright"), False)
        try:
            result = create_portable_source_bundle(output_dir=DESKTOP_PACKAGE_DIR, include_playwright_probe=include_probe)
            return jsonify(result)
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500

    @bp.route("/api/desktop/packages")
    def api_desktop_packages():
        return jsonify({"packages": latest_desktop_packages(safe_int(request.args.get("limit"), 20))})

    @bp.route("/api/desktop/packages/<path:filename>")
    def api_desktop_package_download(filename: str):
        safe_name = Path(filename).name
        path = DESKTOP_PACKAGE_DIR / safe_name
        if not path.exists() or path.suffix.lower() != ".zip":
            return jsonify({"error": "Desktop package bulunamadı."}), 404
        return send_file(path, as_attachment=True, download_name=safe_name)

    @bp.route("/api/exe/status")
    def api_exe_status():
        probe = parse_bool(request.args.get("probe_playwright"), False)
        return jsonify(pyinstaller_status(include_browser_probe=probe))

    @bp.route("/api/exe/build", methods=["POST"])
    def api_exe_build():
        payload = request.get_json(silent=True) or {}
        try:
            result = build_pyinstaller_package(
                app_name=(payload.get("app_name") or "SEOAuditSuite"),
                mode=(payload.get("mode") or "onedir"),
                console=parse_bool(payload.get("console"), True),
                clean=parse_bool(payload.get("clean"), False),
                run_build=parse_bool(payload.get("run_build"), True),
                include_browser_probe=parse_bool(payload.get("probe_playwright"), False),
                timeout=safe_int(payload.get("timeout"), 900),
            )
            return jsonify(result), (200 if result.get("ok", True) else 500)
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500

    @bp.route("/api/exe/clean", methods=["POST"])
    def api_exe_clean():
        return jsonify(clean_pyinstaller_artifacts())

    @bp.route("/api/exe/builds")
    def api_exe_builds():
        return jsonify({"packages": latest_exe_packages(safe_int(request.args.get("limit"), 20))})

    @bp.route("/api/exe/builds/<path:filename>")
    def api_exe_build_download(filename: str):
        safe_name = Path(filename).name
        path = EXE_BUILD_DIR / safe_name
        if not path.exists() or path.suffix.lower() != ".zip":
            return jsonify({"error": "EXE build paketi bulunamadı."}), 404
        return send_file(path, as_attachment=True, download_name=safe_name)

    @bp.route("/api/shell/status")
    def api_shell_status():
        probe = parse_bool(request.args.get("probe_webview"), False)
        return jsonify(desktop_shell_status(probe_webview=probe))

    @bp.route("/api/shell/build-package", methods=["POST"])
    def api_shell_build_package():
        payload = request.get_json(silent=True) or {}
        try:
            result = create_shell_bundle(output_dir=SHELL_PACKAGE_DIR, probe_webview=parse_bool(payload.get("probe_webview"), False))
            return jsonify(result), (200 if result.get("ok", True) else 500)
        except Exception as exc:
            return jsonify({"ok": False, "error": str(exc)}), 500

    @bp.route("/api/shell/packages")
    def api_shell_packages():
        return jsonify({"packages": latest_shell_packages(safe_int(request.args.get("limit"), 20))})

    @bp.route("/api/shell/packages/<path:filename>")
    def api_shell_package_download(filename: str):
        safe_name = Path(filename).name
        path = SHELL_PACKAGE_DIR / safe_name
        if not path.exists() or path.suffix.lower() != ".zip":
            return jsonify({"error": "Shell paketi bulunamadı."}), 404
        return send_file(path, as_attachment=True, download_name=safe_name)

    return bp
