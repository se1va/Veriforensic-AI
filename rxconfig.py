import os
import reflex as rx

config = rx.Config(
    app_name="veriforensic_ai",
    api_url=os.getenv("PUBLIC_API_URL", "http://localhost:8000"),
)
