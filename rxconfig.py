import os
import reflex as rx

config = rx.Config(
    app_name="veriforensic_ai",
    api_url=os.getenv("PUBLIC_API_URL") or os.getenv("RENDER_EXTERNAL_URL") or "http://localhost:8000",
    show_built_with_reflex=False,
)
