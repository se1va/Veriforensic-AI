import os
import reflex as rx

_URL = os.getenv("PUBLIC_API_URL") or os.getenv("RENDER_EXTERNAL_URL")

config = rx.Config(
    app_name="veriforensic_ai",
    api_url=_URL or "http://localhost:8000",
    deploy_url=os.getenv("REFLEX_DEPLOY_URL") or _URL or "http://localhost:3000",
    show_built_with_reflex=False,
)
