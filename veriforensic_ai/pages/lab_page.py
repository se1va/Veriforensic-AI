"""Interactive Forensic Verification Lab Page (/lab) for VeriForensic AI."""

import reflex as rx
from veriforensic_ai.components.evidence_tabs import evidence_tabs
from veriforensic_ai.components.metadata_table import metadata_table
from veriforensic_ai.components.navbar import navbar
from veriforensic_ai.components.upload_zone import upload_zone
from veriforensic_ai.components.verdict_banner import verdict_banner
from veriforensic_ai.state import ForensicState

def _mobile_score_row(label: str, score_var: rx.Var, summary_var: rx.Var) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.text(label, font_size="0.82rem", font_weight="700", color="#0F172A"),
                rx.spacer(),
                rx.badge(f"{score_var}%", color_scheme="blue", variant="soft"),
                width="100%",
            ),
            rx.text(summary_var, font_size="0.75rem", color="#475569"),
            spacing="1",
            align_items="start",
        ),
        padding="0.75rem",
        border_radius="10px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        width="100%",
    )

def lab_page() -> rx.Component:
    """Render Desktop command center and organized 3-tab Mobile explorer."""
    return rx.box(
        navbar(),
        rx.el.div(
            rx.vstack(
            rx.hstack(
                rx.box(),
                rx.vstack(
                    rx.text("Forensic Verification Lab", font_size="1.35rem", font_weight="800", color="#0F172A"),
                    rx.text("Upload an image to run 6 forensic engines and generate a Court PDF.", font_size="0.84rem", color="#64748B", class_name="vf-desktop-only"),
                    spacing="1",
                    class_name="vf-hero-center",
                    align_items="center",
                    text_align="center",
                ),
                rx.link(
                    rx.button(rx.icon(tag="database", size=15), "Archive", variant="soft", color_scheme="blue", size="2", cursor="pointer"),
                    href="/history",
                ),
                class_name="vf-nav-row",
                width="100%",
            ),
            upload_zone(),
            rx.cond(
                ForensicState.has_report,
                rx.vstack(
                    verdict_banner(),
                    rx.vstack(
                        evidence_tabs(),
                        metadata_table(),
                        spacing="6",
                        class_name="vf-desktop-only",
                        width="100%",
                    ),
                    rx.tabs.root(
                        rx.tabs.list(
                            rx.tabs.trigger("1. AI Findings", value="m_ai", cursor="pointer"),
                            rx.tabs.trigger("2. Heatmaps", value="m_map", cursor="pointer"),
                            rx.tabs.trigger("3. 6-Layer & EXIF", value="m_tech", cursor="pointer"),
                        ),
                        rx.tabs.content(
                            rx.box(
                                rx.vstack(
                                    rx.text("Groq Direct Vision & 5-Point Findings", font_weight="800", font_size="0.95rem", color="#0F172A"),
                                    rx.foreach(
                                        ForensicState.ai_findings,
                                        lambda pt: rx.callout(pt, icon="circle-check", color_scheme="blue", variant="soft", size="1", width="100%"),
                                    ),
                                    spacing="2",
                                    width="100%",
                                ),
                                padding="1rem",
                                border_radius="14px",
                                background="#FFFFFF",
                                border="1px solid #E2E8F0",
                                margin_top="0.75rem",
                            ),
                            value="m_ai",
                        ),
                        rx.tabs.content(
                            rx.box(evidence_tabs(), margin_top="0.75rem", width="100%"),
                            value="m_map",
                        ),
                        rx.tabs.content(
                            rx.vstack(
                                _mobile_score_row("Brain 1: Swin-384-HiRes", ForensicState.brain1_score, ForensicState.brain1_detail),
                                _mobile_score_row("Brain 2: SMOGY-Photoreal-AI", ForensicState.brain2_score, ForensicState.brain2_detail),
                                _mobile_score_row("Brain 3: SigLIP-GenAI-v2", ForensicState.brain3_score, ForensicState.brain3_detail),
                                _mobile_score_row("Error Level (ELA)", ForensicState.ela_score, ForensicState.ela_summary),
                                _mobile_score_row("FFT Frequency", ForensicState.fft_score, ForensicState.fft_summary),
                                _mobile_score_row("Sensor Noise", ForensicState.noise_score, ForensicState.noise_summary),
                                metadata_table(),
                                spacing="3",
                                margin_top="0.75rem",
                                width="100%",
                            ),
                            value="m_tech",
                        ),
                        default_value="m_ai",
                        class_name="vf-mobile-only",
                        width="100%",
                    ),
                    spacing="5",
                    width="100%",
                ),
            ),
            width="100%",
            max_width="1320px",
            padding_y={"base": "1rem", "md": "1.5rem"},
            spacing="5",
        ),
            class_name="vf-shell",
        ),
        min_height="100vh",
        background="#F8FAFC",
    )
