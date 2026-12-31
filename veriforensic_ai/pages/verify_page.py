"""Public Court Certificate & SHA-256 Chain-of-Custody Verifier (/verify)."""

import reflex as rx
from veriforensic_ai.components.footer import footer
from veriforensic_ai.components.navbar import navbar
from veriforensic_ai.state import ForensicState

def verify_page() -> rx.Component:
    """Render the public certificate & SHA-256 authenticity verification portal."""
    return rx.box(
        navbar(),
        rx.el.div(
            rx.vstack(
            rx.vstack(
                rx.badge("OFFICIAL CERTIFICATE VERIFICATION", color_scheme="blue", variant="soft", radius="full"),
                rx.heading("Verify Forensic Dossier & SHA-256 Hash", size="7", font_weight="800", color="#0F172A", text_align="center"),
                rx.text(
                    "Enter the Audit ID (e.g., a1b2c3d4e5f6) or 64-character SHA-256 fingerprint printed on any VeriForensic AI PDF certificate to verify that it has not been altered.",
                    font_size="0.92rem",
                    color="#475569",
                    class_name="vf-hero-center", text_align="center",
                    max_width="680px",
                ),
                spacing="3",
                align_items="center",
                width="100%",
            ),
            rx.box(
                rx.vstack(
                    rx.hstack(
                        rx.input(
                            placeholder="Paste Audit ID or SHA-256 Fingerprint...",
                            value=ForensicState.verify_query,
                            on_change=ForensicState.set_verify_query,
                            size="3",
                            width="100%",
                        ),
                        width="100%",
                    ),
                    rx.cond(
                        ForensicState.verify_query != "",
                        rx.cond(
                            ForensicState.verified_certificate_matches.length() > 0,
                            rx.vstack(
                                rx.callout(
                                    "VERIFIED AUTHENTIC RECORD: Matching forensic examination found in official ledger.",
                                    icon="shield-check",
                                    color_scheme="green",
                                    variant="soft",
                                    width="100%",
                                ),
                                rx.foreach(
                                    ForensicState.verified_certificate_matches,
                                    lambda rec: rx.box(
                                        rx.vstack(
                                            rx.hstack(
                                                rx.badge(rec["verdict"], color_scheme="blue", variant="solid"),
                                                rx.spacer(),
                                                rx.text(f"Risk Score: {rec['score']}", font_weight="800", color="#0F172A"),
                                                width="100%",
                                            ),
                                            rx.text(f"Evidence File: {rec['filename']}", font_weight="600", color="#1E293B"),
                                            rx.text(f"Audit ID: {rec['scan_id']}  •  Issued: {rec['timestamp']}", font_size="0.8rem", color="#64748B"),
                                            rx.text(f"SHA-256: {rec['sha256']}", font_size="0.75rem", font_family="monospace", color="#475569", word_break="break-all"),
                                            rx.button(
                                                "Inspect Full Visual Report in Lab",
                                                on_click=lambda: ForensicState.load_saved_scan_and_open_lab(rec["scan_id"]),
                                                color_scheme="blue",
                                                size="2",
                                                cursor="pointer",
                                            ),
                                            spacing="2",
                                            align_items="start",
                                            width="100%",
                                        ),
                                        padding="1rem",
                                        border_radius="12px",
                                        background="#F8FAFC",
                                        border="1px solid #CBD5E1",
                                        width="100%",
                                    ),
                                ),
                                spacing="3",
                                width="100%",
                            ),
                            rx.callout(
                                "NO MATCHING RECORD FOUND: Verify the Audit ID or SHA-256 hash—the certificate may be invalid or altered.",
                                icon="triangle-alert",
                                color_scheme="red",
                                variant="soft",
                                width="100%",
                            ),
                        ),
                    ),
                    spacing="4",
                    width="100%",
                ),
                padding="1.5rem",
                border_radius="16px",
                background="#FFFFFF",
                border="1px solid #E2E8F0",
                box_shadow="0 6px 24px rgba(15, 23, 42, 0.05)",
                max_width="760px",
                width="100%",
            ),
            width="100%",
            max_width="1100px",
            padding_y="2.5rem",
            spacing="6",
            align_items="center",
        ),
            class_name="vf-shell",
        ),
        footer(),
        display="flex",
        flex_direction="column",
        min_height="100vh",
        background="#F8FAFC",
    )
