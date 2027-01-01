"""Interactive Side-by-Side Visual Forensic Workbench Component."""

import reflex as rx
from veriforensic_ai.state import ForensicState


def _layer_tab_btn(label: str, tab_key: str, icon_name: str) -> rx.Component:
    is_active = ForensicState.active_evidence_tab == tab_key
    return rx.button(
        rx.icon(tag=icon_name, size=14),
        label,
        on_click=lambda: ForensicState.select_evidence_tab_manual(tab_key),
        variant=rx.cond(is_active, "solid", "outline"),
        color_scheme=rx.cond(is_active, "blue", "gray"),
        size="2",
        cursor="pointer",
    )


def evidence_tabs() -> rx.Component:
    """Render side-by-side original vs active forensic overlay with auto-cycling tabs."""
    return rx.box(
        rx.vstack(
            rx.flex(
                rx.vstack(
                    rx.text("Visual Forensic Workbench", font_size="1.15rem", font_weight="800", color="#0F172A"),
                    rx.text("Starts with Original baseline, then automatically cycles through all 4 forensic signal layers.", font_size="0.82rem", color="#64748B"),
                    spacing="1",
                    align_items="start",
                ),
                rx.spacer(),
                rx.hstack(
                    _layer_tab_btn("Original", "original", "image"),
                    _layer_tab_btn("ELA Zones", "marked", "scan"),
                    _layer_tab_btn("Saliency", "gradcam", "flame"),
                    _layer_tab_btn("ELA Tamper", "ela", "layers"),
                    _layer_tab_btn("FFT Spectrum", "fft", "activity"),
                    _layer_tab_btn("Noise Map", "noise", "sparkles"),
                    rx.button(
                        rx.icon(tag=rx.cond(ForensicState.auto_cycle_tabs, "pause", "play"), size=14),
                        rx.cond(ForensicState.auto_cycle_tabs, "Auto", "Paused"),
                        on_click=ForensicState.toggle_auto_cycle_tabs,
                        variant="soft",
                        color_scheme=rx.cond(ForensicState.auto_cycle_tabs, "green", "gray"),
                        size="2",
                        cursor="pointer",
                    ),
                    wrap="wrap",
                    spacing="2",
                ),
                direction=rx.breakpoints(initial="column", md="row"),
                align="center",
                gap="3",
                width="100%",
            ),
            rx.grid(
                rx.box(
                    rx.vstack(
                        rx.badge("REFERENCE SOURCE", color_scheme="gray", variant="soft"),
                        rx.image(
                            src=ForensicState.original_web_path,
                            width="100%",
                            max_height="430px",
                            object_fit="contain",
                            border_radius="10px",
                            background="#F1F5F9",
                        ),
                        rx.text("Unmodified evidence baseline for visual cross-referencing.", font_size="0.78rem", color="#64748B"),
                        spacing="2",
                        align_items="start",
                    ),
                    padding="1rem",
                    border_radius="12px",
                    background="#F8FAFC",
                    border="1px solid #E2E8F0",
                ),
                rx.box(
                    rx.vstack(
                        rx.badge("ACTIVE FORENSIC LAYER", color_scheme="blue", variant="soft"),
                        rx.image(
                            src=rx.match(
                                ForensicState.active_evidence_tab,
                                ("marked", ForensicState.marked_web_path),
                                ("gradcam", ForensicState.gradcam_web_path),
                                ("ela", ForensicState.ela_web_path),
                                ("fft", ForensicState.fft_web_path),
                                ("noise", ForensicState.noise_web_path),
                                ForensicState.original_web_path,
                            ),
                            width="100%",
                            max_height="430px",
                            object_fit="contain",
                            border_radius="10px",
                            background="#F1F5F9",
                        ),
                        rx.text(ForensicState.active_evidence_caption, font_size="0.78rem", color="#2563EB", font_weight="600"),
                        spacing="2",
                        align_items="start",
                    ),
                    padding="1rem",
                    border_radius="12px",
                    background="#F8FAFC",
                    border="1px solid #BFDBFE",
                ),
                columns=rx.breakpoints(initial="1", md="2"),
                spacing="4",
                width="100%",
            ),
            spacing="4",
            width="100%",
        ),
        padding="1.5rem",
        border_radius="16px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        box_shadow="0 4px 20px rgba(15, 23, 42, 0.04)",
        width="100%",
    )
