"""Public Chain-of-Custody & SHA-256 Certificate Verification Page (/verify)."""

import reflex as rx
from veriforensic_ai.components.navbar import navbar
from veriforensic_ai.state import ForensicState

def _verify_result_card(item: dict) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.badge(item["verdict"], color_scheme="blue", variant="solid", size="2"),
                rx.spacer(),
                rx.text(f"Risk Score: {item['score']}", font_weight="800", color="#0F172A"),
                width="100%",
                align_items="center",
            ),
            rx.text(f"File: {item['filename']}", font_weight="700", font_size="0.95rem", color="#0F172A"),
            rx.text(f"Audit ID: {item['scan_id']}  •  Timestamp: {item['timestamp']}", font_size="0.8rem", color="#475569"),
            rx.text(f"SHA-256: {item['sha256']}", font_size="0.74rem", font_family="monospace", color="#2563EB", word_break="break-all"),
            rx.button(
                rx.icon(tag="external-link", size=14),
                "Inspect Full Report in Lab",
                on_click=lambda: ForensicState.load_saved_scan_and_open_lab(item["scan_id"]),
                color_scheme="blue",
                variant="soft",
                size="2",
                width="100%",
                cursor="pointer",
            ),
            spacing="2",
            align_items="start",
            width="100%",
        ),
        padding="1.25rem",
        border_radius="14px",
        background="#FFFFFF",
        border="1px solid #BFDBFE",
        box_shadow="0 4px 16px rgba(37, 99, 235, 0.06)",
        width="100%",
    )

def verify_page() -> rx.Component:
    """Render public certificate verification portal."""
    return rx.box(
        navbar(),
        rx.el.div(
            rx.vstack(
                rx.vstack(
                    rx.badge("OFFICIAL CERTIFICATE VERIFICATION", color_scheme="blue", variant="soft"),
                    rx.text("Verify Forensic Dossier & SHA-256 Hash", font_size="1.75rem", font_weight="800", color="#0F172A"),
                    rx.text("Enter the exact 12-character Audit ID or 64-character SHA-256 fingerprint printed on any VeriForensic AI PDF certificate.", font_size="0.92rem", color="#475569", max_width="640px"),
                    spacing="2",
                    class_name="vf-hero-center",
                    align_items="center",
                    text_align="center",
                    width="100%",
                ),
                rx.box(
                    rx.input(placeholder="Paste 12-char Audit ID or 64-char SHA-256 Fingerprint...", value=ForensicState.verify_query, on_change=ForensicState.set_verify_query, size="3", width="100%"),
                    padding="1.25rem",
                    border_radius="16px",
                    background="#FFFFFF",
                    border="1px solid #E2E8F0",
                    box_shadow="0 4px 20px rgba(15, 23, 42, 0.04)",
                    width="100%",
                    max_width="760px",
                ),
                rx.cond(
                    ForensicState.verify_query != "",
                    rx.vstack(rx.foreach(ForensicState.verified_certificate_matches, _verify_result_card), spacing="3", width="100%", max_width="760px"),
                ),
                spacing="5",
                align_items="center",
                padding_y="2.5rem",
                width="100%",
            ),
            class_name="vf-shell",
        ),
        min_height="100vh",
        background="#F8FAFC",
    )
