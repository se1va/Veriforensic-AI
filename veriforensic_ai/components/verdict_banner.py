"""Executive Verdict Banner & Court PDF Download Component."""

import reflex as rx
from veriforensic_ai.state import ForensicState


def _signal_card(title: str, score_var: rx.Var, summary_var: rx.Var, icon_tag: str) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.icon(tag=icon_tag, size=16, color="#2563EB"),
                rx.text(title, font_size="0.8rem", font_weight="700", color="#1E293B"),
                rx.spacer(),
                rx.text(f"{score_var}%", font_size="0.9rem", font_weight="800", color="#0F172A"),
                width="100%",
                align_items="center",
            ),
            rx.progress(
                value=score_var.to(int),
                max=100,
                width="100%",
                height="6px",
                color_scheme=rx.cond(score_var >= 65.0, "red", rx.cond(score_var >= 38.0, "amber", "green")),
            ),
            rx.text(summary_var, font_size="0.75rem", color="#475569", line_height="1.4"),
            spacing="2",
            align_items="start",
            width="100%",
        ),
        padding="1rem",
        border_radius="12px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        box_shadow="0 2px 8px rgba(15, 23, 42, 0.03)",
        width="100%",
    )


def verdict_banner() -> rx.Component:
    """Render the light SaaS verdict card with Court PDF download CTA."""
    return rx.vstack(
        rx.box(
            rx.flex(
                rx.vstack(
                    rx.hstack(
                        rx.badge(ForensicState.verdict_label, color_scheme=ForensicState.verdict_tone, variant="solid", size="3", radius="full"),
                        rx.badge(f"Audit ID: {ForensicState.scan_id}", variant="outline", color_scheme="blue"),
                        rx.badge(f"{ForensicState.total_processing_ms} ms", variant="soft", color_scheme="gray"),
                        wrap="wrap",
                        spacing="2",
                        align_items="center",
                    ),
                    rx.text(ForensicState.executive_summary, font_size="0.98rem", color="#1E293B", line_height="1.55"),
                    rx.text(f"Evidence: {ForensicState.original_filename} ({ForensicState.file_size_kb} KB)  •  SHA-256: {ForensicState.sha256_hash}", font_size="0.74rem", font_family="monospace", color="#64748B", word_break="break-all"),
                    rx.button(
                        rx.icon(tag="file-down", size=16),
                        "Download Official Court PDF Dossier",
                        on_click=ForensicState.download_current_pdf,
                        color_scheme="blue",
                        size="2",
                        cursor="pointer",
                    ),
                    spacing="3",
                    align_items="start",
                    flex="1",
                ),
                rx.center(
                    rx.vstack(
                        rx.text("SYNTHETIC RISK", font_size="0.7rem", font_weight="700", letter_spacing="0.08em", color="#64748B"),
                        rx.text(
                            f"{ForensicState.overall_fake_score}%",
                            font_size="2.4rem",
                            font_weight="800",
                            color=rx.cond(ForensicState.verdict_tone == "red", "#DC2626", rx.cond(ForensicState.verdict_tone == "amber", "#D97706", "#16A34A")),
                            line_height="1.0",
                        ),
                        rx.text(ForensicState.created_at_utc, font_size="0.7rem", color="#64748B"),
                        spacing="1",
                        align_items="center",
                    ),
                    padding="1.25rem",
                    border_radius="14px",
                    background="#F8FAFC",
                    border="1px solid #CBD5E1",
                    min_width="180px",
                ),
                direction=rx.breakpoints(initial="column", md="row"),
                justify="between",
                align="center",
                gap="5",
                width="100%",
            ),
            padding="1.5rem",
            border_radius="16px",
            background="#FFFFFF",
            border="1px solid #CBD5E1",
            box_shadow="0 6px 24px rgba(15, 23, 42, 0.05)",
            width="100%",
        ),
        rx.box(
            rx.vstack(
                rx.hstack(
                    rx.icon(tag="brain", size=17, color="#2563EB"),
                    rx.text("3-Brain Neural Network Breakdown (Individual Models → Combined AI Score)", font_size="0.92rem", font_weight="800", color="#0F172A"),
                    rx.spacer(),
                    rx.badge(f"Combined AI Ensemble: {ForensicState.ai_score}%", color_scheme="blue", variant="solid"),
                    width="100%",
                    align_items="center",
                ),
                rx.grid(
                    _signal_card("Brain 1: Swin-384-HiRes", ForensicState.brain1_score, ForensicState.brain1_detail, "user-check"),
                    _signal_card("Brain 2: SMOGY-Photoreal-AI", ForensicState.brain2_score, ForensicState.brain2_detail, "cpu"),
                    _signal_card("Brain 3: SigLIP-GenAI-v2", ForensicState.brain3_score, ForensicState.brain3_detail, "sparkles"),
                    columns=rx.breakpoints(initial="1", md="3"),
                    spacing="3",
                    width="100%",
                ),
                spacing="3",
                width="100%",
            ),
            padding="1rem",
            border_radius="14px",
            background="#EFF6FF",
            border="1px solid #BFDBFE",
            class_name="vf-desktop-only",
            width="100%",
        ),
        rx.grid(
            _signal_card("Combined 3-Brain AI", ForensicState.ai_score, ForensicState.ai_summary, "brain"),
            _signal_card("Error Level (ELA)", ForensicState.ela_score, ForensicState.ela_summary, "layers"),
            _signal_card("FFT Frequency", ForensicState.fft_score, ForensicState.fft_summary, "activity"),
            _signal_card("Sensor Noise", ForensicState.noise_score, ForensicState.noise_summary, "sparkles"),
            _signal_card("EXIF Provenance", ForensicState.meta_score, ForensicState.meta_summary, "file-code"),
            columns=rx.breakpoints(initial="1", sm="2", lg="5"),
            spacing="3",
            class_name="vf-desktop-only",
            width="100%",
        ),
        spacing="4",
        width="100%",
    )
