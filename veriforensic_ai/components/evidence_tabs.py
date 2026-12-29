"""Light SaaS Interactive Visual Evidence Workbench Component."""

import reflex as rx
from veriforensic_ai.state import ForensicState


def _tab_button(label: str, tab_key: str, icon_tag: str) -> rx.Component:
    is_active = ForensicState.active_evidence_tab == tab_key
    return rx.button(
        rx.hstack(rx.icon(tag=icon_tag, size=15), rx.text(label, font_size="0.82rem", font_weight="600"), spacing="2", align_items="center"),
        on_click=lambda: ForensicState.set_evidence_tab(tab_key),
        variant=rx.cond(is_active, "solid", "soft"),
        color_scheme=rx.cond(is_active, "blue", "gray"),
        size="2",
        cursor="pointer",
    )


def _findings_group(title: str, items_var: rx.Var, badge_color: str) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.badge(title, color_scheme=badge_color, variant="soft", size="2"),
            rx.foreach(
                items_var,
                lambda item: rx.hstack(
                    rx.icon(tag="chevron-right", size=14, color="#2563EB"),
                    rx.text(item, font_size="0.8rem", color="#334155", line_height="1.4"),
                    spacing="2",
                    align_items="start",
                ),
            ),
            spacing="2",
            align_items="start",
            width="100%",
        ),
        padding="4",
        border_radius="12px",
        background="#F8FAFC",
        border="1px solid #E2E8F0",
        width="100%",
    )


def evidence_tabs() -> rx.Component:
    """Render the light SaaS side-by-side visual evidence workbench."""
    return rx.box(
        rx.vstack(
            rx.flex(
                rx.vstack(
                    rx.text("Visual Forensic Workbench", font_size="1.08rem", font_weight="800", color="#0F172A"),
                    rx.text("Compare original pixel structure against neural attention, compression, spectral, and noise layers", font_size="0.82rem", color="#64748B"),
                    spacing="0",
                    align_items="start",
                ),
                rx.hstack(
                    _tab_button("Marked Zones", "marked", "scan"),
                    _tab_button("Grad-CAM AI", "gradcam", "flame"),
                    _tab_button("ELA Tamper", "ela", "layers"),
                    _tab_button("FFT Spectrum", "fft", "activity"),
                    _tab_button("Noise Map", "noise", "sparkles"),
                    _tab_button("Original", "original", "image"),
                    wrap="wrap",
                    spacing="2",
                ),
                direction=rx.breakpoints(initial="column", lg="row"),
                justify="between",
                align="center",
                gap="3",
                width="100%",
            ),
            rx.grid(
                rx.box(
                    rx.vstack(
                        rx.badge("REFERENCE SOURCE", color_scheme="gray", variant="soft"),
                        rx.center(
                            rx.image(src=ForensicState.original_web_path, max_height="370px", width="auto", object_fit="contain", border_radius="10px"),
                            width="100%",
                            min_height="310px",
                            background="#F1F5F9",
                            border_radius="12px",
                            padding="2",
                        ),
                        rx.text("Unmodified evidence baseline for visual cross-referencing.", font_size="0.78rem", color="#64748B"),
                        spacing="2",
                        align_items="start",
                    ),
                    padding="4",
                    border_radius="14px",
                    background="#F8FAFC",
                    border="1px solid #E2E8F0",
                ),
                rx.box(
                    rx.vstack(
                        rx.badge("ACTIVE FORENSIC LAYER", color_scheme="blue", variant="soft"),
                        rx.center(
                            rx.image(src=ForensicState.active_evidence_image, max_height="370px", width="auto", object_fit="contain", border_radius="10px"),
                            width="100%",
                            min_height="310px",
                            background="#F1F5F9",
                            border_radius="12px",
                            padding="2",
                        ),
                        rx.text(ForensicState.active_evidence_caption, font_size="0.78rem", font_weight="500", color="#1D4ED8"),
                        spacing="2",
                        align_items="start",
                    ),
                    padding="4",
                    border_radius="14px",
                    background="#EFF6FF",
                    border="1px solid #BFDBFE",
                ),
                columns=rx.breakpoints(initial="1", md="2"),
                spacing="4",
                width="100%",
            ),
            rx.grid(
                _findings_group("ViT Neural Findings", ForensicState.ai_findings, "blue"),
                _findings_group("Grad-CAM Explainability", ForensicState.gradcam_findings, "indigo"),
                _findings_group("ELA Compression Audit", ForensicState.ela_findings, "amber"),
                _findings_group("FFT & Sensor Noise", ForensicState.fft_findings, "purple"),
                columns=rx.breakpoints(initial="1", md="2"),
                spacing="3",
                width="100%",
            ),
            spacing="4",
            width="100%",
        ),
        padding="6",
        border_radius="16px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        box_shadow="0 4px 20px rgba(15, 23, 42, 0.04)",
        width="100%",
    )
