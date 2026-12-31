"""Enterprise SaaS Landing Page (/) for VeriForensic AI."""

import reflex as rx
from veriforensic_ai.components.footer import footer
from veriforensic_ai.components.navbar import navbar
from veriforensic_ai.components.review_section import review_section


def _feature_card(icon_tag: str, title: str, desc: str) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.center(
                rx.icon(tag=icon_tag, size=20, color="#2563EB"),
                width="42px",
                height="42px",
                border_radius="10px",
                background="#EFF6FF",
                border="1px solid #BFDBFE",
            ),
            rx.text(title, font_size="0.98rem", font_weight="700", color="#0F172A"),
            rx.text(desc, font_size="0.82rem", color="#475569", line_height="1.5"),
            spacing="2",
            align_items="start",
        ),
        padding="1.25rem",
        border_radius="14px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        box_shadow="0 4px 16px rgba(15, 23, 42, 0.04)",
    )


def landing_page() -> rx.Component:
    """Render the institutional Light SaaS Blue overview & landing page."""
    return rx.box(
        navbar(),
        rx.el.div(
            rx.vstack(
            rx.vstack(
                rx.badge("ENTERPRISE DIGITAL MEDIA FORENSICS", color_scheme="blue", variant="soft", size="2", radius="full"),
                rx.heading(
                    "Court-Ready Image Authenticity & Deepfake Forensics",
                    size="8",
                    font_weight="800",
                    color="#0F172A",
                    class_name="vf-hero-center", text_align="center",
                    max_width="820px",
                    letter_spacing="-0.03em",
                ),
                rx.text(
                    "Verify whether digital photographs are authentic camera captures, AI-generated synthesis, or localized Photoshop manipulations using six parallel forensic engines and SHA-256 chain-of-custody PDF dossiers.",
                    font_size="1.05rem",
                    color="#475569",
                    class_name="vf-hero-center", text_align="center",
                    max_width="700px",
                    line_height="1.6",
                ),
                rx.hstack(
                    rx.link(
                        rx.button(rx.icon(tag="scan-search", size=17), "Launch Forensic Lab", color_scheme="blue", size="3", cursor="pointer"),
                        href="/lab",
                    ),
                    rx.link(
                        rx.button(rx.icon(tag="book-open", size=17), "Explore 6-Layer Methodology", variant="outline", color_scheme="blue", size="3", cursor="pointer"),
                        href="/methodology",
                    ),
                    spacing="3",
                    padding_top="0.5rem",
                    wrap="wrap",
                    justify="center",
                ),
                spacing="4",
                align_items="center",
                padding_y="2.5rem",
                width="100%",
            ),
            rx.grid(
                _feature_card("cpu", "1. Vision Transformer AI Detector", "Detects diffusion and GAN micro-textures across Midjourney, Flux, DALL-E, and Stable Diffusion."),
                _feature_card("flame", "2. Grad-CAM Saliency Overlays", "Highlights edge and texture detail for visual review."),
                _feature_card("layers", "3. Error Level Analysis (ELA)", "Exposes JPEG quantization mismatches caused by object splicing, face swaps, and retouching."),
                _feature_card("activity", "4. 2D FFT Frequency Spectrum", "Uncovers periodic checkerboard harmonics left by neural upsampling layers."),
                _feature_card("sparkles", "5. Sensor Noise Residual Map", "Evaluates physical CMOS/CCD camera grain uniformity across 64 spatial image blocks."),
                _feature_card("file-check", "6. EXIF & Court PDF Dossier", "Audits camera hardware headers, computes SHA-256 hashes, and exports court-ready PDF certificates."),
                columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                spacing="4",
                width="100%",
            ),
            review_section(),
            width="100%",
            max_width="1260px",
            padding_bottom="3rem",
            spacing="6",
        ),
            class_name="vf-shell",
        ),
        footer(),
        min_height="100vh",
        background="linear-gradient(180deg, #EFF6FF 0%, #F8FAFC 45%, #F8FAFC 100%)",
    )
