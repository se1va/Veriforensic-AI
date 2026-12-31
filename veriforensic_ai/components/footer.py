"""Institutional Legal, Privacy & Data-Retention Footer Component."""

import reflex as rx
from veriforensic_ai.config import SETTINGS

def footer() -> rx.Component:
    """Render the persistent SaaS footer with privacy and evidentiary notices."""
    return rx.box(
        rx.vstack(
            rx.divider(color_scheme="gray"),
            rx.flex(
                rx.vstack(
                    rx.hstack(
                        rx.icon(tag="shield-check", size=16, color="#2563EB"),
                        rx.text(f"{SETTINGS.APP_NAME} v{SETTINGS.APP_VERSION}", font_weight="700", font_size="0.88rem", color="#0F172A"),
                        spacing="2",
                        align_items="center",
                    ),
                    rx.text(
                        "Privacy & Retention: Uploaded images are hashed via SHA-256, analyzed in isolated memory, and automatically purged from disk after 24 hours.",
                        font_size="0.76rem",
                        color="#64748B",
                        max_width="620px",
                    ),
                    spacing="1",
                    align_items="start",
                ),
                rx.hstack(
                    rx.link("Forensic Lab", href="/lab", font_size="0.8rem", color="#475569"),
                    rx.link("Verify Certificate", href="/verify", font_size="0.8rem", color="#2563EB", font_weight="600"),
                    rx.link("Audit Archive", href="/history", font_size="0.8rem", color="#475569"),
                    rx.link("Methodology", href="/methodology", font_size="0.8rem", color="#475569"),
                    spacing="4",
                    wrap="wrap",
                ),
                direction=rx.breakpoints(initial="column", md="row"),
                justify="between",
                align="center",
                gap="4",
                width="100%",
            ),
            rx.text(
                "Evidentiary Disclaimer: Probabilistic neural and signal forensics assist qualified human review and should be interpreted alongside chain-of-custody records.",
                font_size="0.72rem",
                color="#94A3B8",
            ),
            spacing="3",
            width="100%",
            max_width="1320px",
            margin="0 auto",
            padding_x="1.5rem",
            padding_y="1.5rem",
        ),
        width="100%",
        background="#FFFFFF",
        margin_top="auto",
    )
