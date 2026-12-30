import threading
"""Main Multi-Page Router, Startup Model Warmup & REST API for VeriForensic AI."""

import asyncio
from dataclasses import asdict

import reflex as rx
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.staticfiles import StaticFiles

from veriforensic_ai.analyzers.ai_classifier import EnsembleModelSingleton
from veriforensic_ai.admin_security import SecurityHeadersMiddleware
from veriforensic_ai.admin_state import AdminState
from veriforensic_ai.config import SETTINGS
from veriforensic_ai.database import ForensicRepository, init_database
from veriforensic_ai.orchestrator import run_full_forensic_audit
from veriforensic_ai.pages.history_page import history_page
from veriforensic_ai.pages.lab_page import lab_page
from veriforensic_ai.pages.landing_page import landing_page
from veriforensic_ai.pages.methodology_page import methodology_page
from veriforensic_ai.pages.admin_page import admin_page
from veriforensic_ai.pages.verify_page import verify_page
from veriforensic_ai.report_pdf import generate_court_pdf_report
from veriforensic_ai.security import sanitize_filename, validate_image_binary
from veriforensic_ai.state import ForensicState

async def _health_endpoint(request: Request) -> JSONResponse:
    """Cloud container liveness & readiness probe."""
    return JSONResponse({
        "status": "healthy",
        "service": SETTINGS.APP_NAME,
        "version": SETTINGS.APP_VERSION,
        "models_loaded": EnsembleModelSingleton._instance is not None,
    })

async def _api_verify_endpoint(request: Request) -> JSONResponse:
    """Standalone REST API (POST multipart/form-data with 'file') for external integrations."""
    try:
        form = await request.form()
        upload = form.get("file")
        if upload is None:
            return JSONResponse({"error": "Missing multipart 'file' field."}, status_code=400)
        file_bytes = await upload.read()
        filename = sanitize_filename(getattr(upload, "filename", "api_upload.jpg"))
        ext = f".{filename.rsplit('.', 1)[-1].lower()}" if "." in filename else ".jpg"
        is_ok, msg = validate_image_binary(file_bytes, ext)
        if not is_ok:
            return JSONResponse({"error": msg}, status_code=400)
        report = await run_full_forensic_audit(file_bytes=file_bytes, original_filename=filename)
        pdf_url = generate_court_pdf_report(report)
        ForensicRepository.save_report(report)
        payload = asdict(report)
        payload["pdf_report_url"] = pdf_url
        return JSONResponse(payload)
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, status_code=500)

def _configure_backend_api(api: Starlette) -> Starlette:
    api.add_middleware(SecurityHeadersMiddleware)
    """Mount static artifacts, REST routes, and pre-warm AI brains at server boot."""
    api.mount(f"/{SETTINGS.UPLOAD_SUBDIR}", StaticFiles(directory=str(SETTINGS.OUTPUT_DIR)), name="forensic_artifacts")
    api.routes.extend([
        Route("/health", _health_endpoint, methods=["GET"]),
        Route("/api/v1/verify", _api_verify_endpoint, methods=["POST"]),
    ])

    init_database()

    return api

app = rx.App(
    head_components=[
        rx.el.style("""
            .rx-Spacer { flex: 1 1 0% !important; min-width: 0 !important; }
            [style*="align-items: center"], [style*="align-items:center"] { align-items: center !important; }
            [style*="justify-content: center"], [style*="justify-content:center"] { justify-content: center !important; }
            #forensic_image_dropzone, #forensic_image_dropzone > div, .rx-Upload, .rx-Upload > div, [role="presentation"], [role="presentation"] > div {
                width: 100% !important;
                max-width: 100% !important;
                display: flex !important;
                flex-direction: column !important;
                align-items: center !important;
                justify-content: center !important;
                text-align: center !important;
            }
        """),
        rx.el.link(rel="icon", type="image/png", href="/veriforensic_azure_logo.png"),
    ],
    theme=rx.theme(appearance="light", has_background=True, accent_color="blue", gray_color="slate", radius="large"),
    api_transformer=_configure_backend_api,
)

app.add_page(landing_page, route="/", title=f"{SETTINGS.APP_NAME} | Enterprise Image Forensics", on_load=AdminState.refresh_admin_data)
app.add_page(admin_page, route="/admin", title=f"Admin Console | {SETTINGS.APP_NAME}", on_load=AdminState.refresh_admin_data)
app.add_page(lab_page, route="/lab", title=f"Forensic Lab | {SETTINGS.APP_NAME}", on_load=ForensicState.load_history)
app.add_page(verify_page, route="/verify", title=f"Verify Certificate | {SETTINGS.APP_NAME}", on_load=ForensicState.load_history)
app.add_page(history_page, route="/history", title=f"Audit Archive | {SETTINGS.APP_NAME}", on_load=ForensicState.load_history)
app.add_page(methodology_page, route="/methodology", title=f"Methodology | {SETTINGS.APP_NAME}")
