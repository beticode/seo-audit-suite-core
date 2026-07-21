from __future__ import annotations

"""integration route'ları."""

from flask import Blueprint, jsonify, request
from services.integration_services import build_google_oauth_url
from services.integration_services import exchange_google_code
from services.integration_services import google_token_status
from services.integration_services import integration_status
from services.integration_services import refresh_google_token
from services.integration_services import test_integration


def create_integration_routes() -> Blueprint:
    bp = Blueprint("integration_routes", __name__)

    @bp.route("/api/integrations/status")
    def api_integrations_status():
        return jsonify(integration_status())

    @bp.route("/api/integrations/test", methods=["POST"])
    def api_integrations_test():
        data = request.get_json(force=True, silent=True) or {}
        provider = (data.get("provider") or "").strip().lower()
        result = test_integration(provider, data)
        return jsonify(result.to_dict())

    @bp.route("/api/google/oauth/start")
    def api_google_oauth_start():
        scopes_raw = (request.args.get("scopes") or "").strip()
        scopes = [s.strip() for s in scopes_raw.replace(",", " ").split() if s.strip()] if scopes_raw else None
        return jsonify(build_google_oauth_url(request.args.get("redirect_uri") or None, scopes))

    @bp.route("/api/google/oauth/callback")
    def api_google_oauth_callback():
        code = (request.args.get("code") or "").strip()
        state = (request.args.get("state") or "").strip()
        error = (request.args.get("error") or "").strip()
        if error:
            return f"<h1>Google OAuth hata</h1><p>{error}</p>", 400
        result = exchange_google_code(code, None, state or None)
        status = "başarılı" if result.ok else "başarısız"
        return f"<h1>Google OAuth {status}</h1><p>{result.message}</p><p>Bu pencereyi kapatıp SEO Audit Suite Settings > Integrations ekranından token durumunu veya GSC/GA4 testini kontrol edebilirsiniz.</p>", (200 if result.ok else 400)

    @bp.route("/api/google/oauth/exchange", methods=["POST"])
    def api_google_oauth_exchange():
        data = request.get_json(force=True, silent=True) or {}
        result = exchange_google_code(str(data.get("code") or "").strip(), data.get("redirect_uri") or None, data.get("state") or None)
        return jsonify(result.to_dict())

    @bp.route("/api/google/oauth/refresh", methods=["POST"])
    def api_google_oauth_refresh():
        result = refresh_google_token()
        return jsonify(result.to_dict())

    @bp.route("/api/google/oauth/token-status")
    def api_google_oauth_token_status():
        return jsonify(google_token_status())

    return bp
