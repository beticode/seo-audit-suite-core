from __future__ import annotations

"""reportpack route'ları."""

from flask import Blueprint, Response, jsonify, request
from reports.server_pdf_exporter import PdfExportError
from reports.client_bundle_builder import build_client_delivery_bundle
from reports.client_bundle_builder import build_client_html_report
from reports.report_pack_builder import build_report_pack
from reports.server_pdf_exporter import build_report_pack_pdf
from reports.white_label_report import build_white_label_bundle
from reports.white_label_report import build_white_label_html_report
from reports.server_pdf_exporter import build_white_label_pdf
from reports.client_bundle_builder import safe_slug as bundle_safe_slug
from reports.report_pack_builder import csv_text
from core.audit_helpers import domain_key
import json
from reports.server_pdf_exporter import normalise_pdf_options
from reports.white_label_report import normalise_theme
from reports.report_pack_builder import rows_for_kind


def create_reportpack_routes(*, PDF_EXPORT_DIR, REPORT_BUNDLE_DIR, REPORT_PACK_STORE, WHITE_LABEL_BUNDLE_DIR, _snapshots_for_report_pack) -> Blueprint:
    bp = Blueprint("reportpack_routes", __name__)

    @bp.route("/api/report-packs", methods=["GET", "POST"])
    def api_report_packs():
        if request.method == "GET":
            return jsonify({"packs": REPORT_PACK_STORE.list()})
        data = request.get_json(force=True, silent=True) or {}
        snapshots, metas, missing = _snapshots_for_report_pack(data)
        if not snapshots:
            return jsonify({"error": "Report pack için tamamlanmış en az bir job sonucu gerekli.", "missing": missing}), 400
        pack = build_report_pack(data.get("name") or "Report Pack", snapshots, {
            "source_type": "batch" if data.get("batch_id") else "jobs",
            "batch_id": data.get("batch_id") or "",
            "job_ids": [m.get("job_id") for m in metas],
            "snapshot_meta": metas,
            "missing": missing,
        })
        REPORT_PACK_STORE.save(pack)
        return jsonify({"ok": True, "pack": pack, "missing": missing})

    @bp.route("/api/report-packs/<pack_id>", methods=["GET", "DELETE"])
    def api_report_pack_detail(pack_id: str):
        if request.method == "DELETE":
            ok = REPORT_PACK_STORE.delete(pack_id)
            return jsonify({"ok": ok}) if ok else (jsonify({"error": "Report pack bulunamadı."}), 404)
        pack = REPORT_PACK_STORE.get(pack_id)
        if not pack:
            return jsonify({"error": "Report pack bulunamadı."}), 404
        return jsonify({"pack": pack})

    @bp.route("/api/report-packs/<pack_id>/export")
    def api_report_pack_export(pack_id: str):
        pack = REPORT_PACK_STORE.get(pack_id)
        if not pack:
            return jsonify({"error": "Report pack bulunamadı."}), 404
        export_format = (request.args.get("format") or "json").strip().lower()
        export_kind = (request.args.get("kind") or "full").strip().lower()
        safe_id = domain_key(pack.get("name") or pack_id)
        if export_format == "csv":
            kind = export_kind if export_kind != "full" else "sites"
            return Response(
                csv_text(rows_for_kind(pack, kind)),
                mimetype="text/csv; charset=utf-8",
                headers={"Content-Disposition": f"attachment; filename=seo-audit-report-pack-{safe_id}-{kind}.csv"},
            )
        if export_format in {"md", "markdown"}:
            return Response(
                pack.get("markdown") or "",
                mimetype="text/markdown; charset=utf-8",
                headers={"Content-Disposition": f"attachment; filename=seo-audit-report-pack-{safe_id}.md"},
            )
        if export_format in {"html", "report_html"}:
            html_report = build_client_html_report(pack)
            return Response(
                html_report,
                mimetype="text/html; charset=utf-8",
                headers={"Content-Disposition": f"attachment; filename=seo-audit-report-pack-{safe_id}.html"},
            )
        if export_format == "pdf":
            bundle_name = bundle_safe_slug(pack.get("name") or pack_id)
            try:
                pdf_bytes = build_report_pack_pdf(pack, normalise_pdf_options(dict(request.args)))
                try:
                    (PDF_EXPORT_DIR / f"{bundle_name}.pdf").write_bytes(pdf_bytes)
                except Exception:
                    pass
                return Response(
                    pdf_bytes,
                    mimetype="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename=seo-audit-report-pack-{bundle_name}.pdf"},
                )
            except PdfExportError as exc:
                return jsonify({"error": str(exc), "hint": "PDF export için python -m playwright install chromium komutunu çalıştırın."}), 503
        if export_format in {"zip", "bundle"}:
            bundle_name = bundle_safe_slug(pack.get("name") or pack_id)
            zip_bytes = build_client_delivery_bundle(pack)
            bundle_path = REPORT_BUNDLE_DIR / f"{bundle_name}.zip"
            try:
                bundle_path.write_bytes(zip_bytes)
            except Exception:
                pass
            return Response(
                zip_bytes,
                mimetype="application/zip",
                headers={"Content-Disposition": f"attachment; filename=seo-audit-client-delivery-pack-{bundle_name}.zip"},
            )
        return Response(
            json.dumps(pack, ensure_ascii=False, indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": f"attachment; filename=seo-audit-report-pack-{safe_id}.json"},
        )

    @bp.route("/api/report-packs/<pack_id>/bundle")
    def api_report_pack_bundle(pack_id: str):
        pack = REPORT_PACK_STORE.get(pack_id)
        if not pack:
            return jsonify({"error": "Report pack bulunamadı."}), 404
        bundle_name = bundle_safe_slug(pack.get("name") or pack_id)
        zip_bytes = build_client_delivery_bundle(pack)
        bundle_path = REPORT_BUNDLE_DIR / f"{bundle_name}.zip"
        try:
            bundle_path.write_bytes(zip_bytes)
        except Exception:
            pass
        return Response(
            zip_bytes,
            mimetype="application/zip",
            headers={"Content-Disposition": f"attachment; filename=seo-audit-client-delivery-pack-{bundle_name}.zip"},
        )

    @bp.route("/api/report-packs/<pack_id>/white-label/export", methods=["GET", "POST"])
    def api_report_pack_white_label_export(pack_id: str):
        pack = REPORT_PACK_STORE.get(pack_id)
        if not pack:
            return jsonify({"error": "Report pack bulunamadı."}), 404
        if request.method == "POST":
            payload = request.get_json(force=True, silent=True) or {}
            export_format = str(payload.get("format") or "html").strip().lower()
            theme = normalise_theme(payload.get("theme") or payload)
        else:
            export_format = (request.args.get("format") or "html").strip().lower()
            theme = normalise_theme(dict(request.args))
        bundle_name = bundle_safe_slug(pack.get("name") or pack_id)
        if export_format == "pdf":
            pdf_options = {}
            if request.method == "POST":
                pdf_options = payload.get("pdf_options") or payload.get("pdf") or {}
            else:
                pdf_options = dict(request.args)
            try:
                pdf_bytes = build_white_label_pdf(pack, theme, normalise_pdf_options(pdf_options))
                try:
                    (PDF_EXPORT_DIR / f"{bundle_name}-white-label.pdf").write_bytes(pdf_bytes)
                except Exception:
                    pass
                return Response(
                    pdf_bytes,
                    mimetype="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename=seo-audit-white-label-report-{bundle_name}.pdf"},
                )
            except PdfExportError as exc:
                return jsonify({"error": str(exc), "hint": "PDF export için python -m playwright install chromium komutunu çalıştırın."}), 503
        if export_format in {"zip", "bundle"}:
            zip_bytes = build_white_label_bundle(pack, theme)
            bundle_path = WHITE_LABEL_BUNDLE_DIR / f"{bundle_name}-white-label.zip"
            try:
                bundle_path.write_bytes(zip_bytes)
            except Exception:
                pass
            return Response(
                zip_bytes,
                mimetype="application/zip",
                headers={"Content-Disposition": f"attachment; filename=seo-audit-white-label-pack-{bundle_name}.zip"},
            )
        html_report = build_white_label_html_report(pack, theme)
        return Response(
            html_report,
            mimetype="text/html; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=seo-audit-white-label-report-{bundle_name}.html"},
        )

    @bp.route("/api/report-packs/<pack_id>/white-label/preview", methods=["POST"])
    def api_report_pack_white_label_preview(pack_id: str):
        pack = REPORT_PACK_STORE.get(pack_id)
        if not pack:
            return jsonify({"error": "Report pack bulunamadı."}), 404
        payload = request.get_json(force=True, silent=True) or {}
        theme = normalise_theme(payload.get("theme") or payload)
        return Response(build_white_label_html_report(pack, theme), mimetype="text/html; charset=utf-8")

    return bp
