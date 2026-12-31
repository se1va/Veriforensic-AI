"""Forensic Methodology & Evidentiary Standards Page (/methodology)."""

import reflex as rx
from veriforensic_ai.components.navbar import navbar

def _method_section(step: str, title: str, weight: str, detail: str) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.badge(step, color_scheme="blue", variant="solid", radius="full"),
                rx.text(title, font_size="1.02rem", font_weight="700", color="#0F172A"),
                rx.spacer(),
                rx.badge(f"Fusion Weight: {weight}", color_scheme="indigo", variant="soft"),
                wrap="wrap",
                width="100%",
                align_items="center",
            ),
            rx.text(detail, font_size="0.86rem", color="#475569", line_height="1.6"),
            spacing="2",
            align_items="start",
            width="100%",
        ),
        padding="1.25rem",
        border_radius="14px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        box_shadow="0 2px 10px rgba(15, 23, 42, 0.03)",
        width="100%",
    )

def methodology_page() -> rx.Component:
    """Render institutional documentation with centered header and structured cards."""
    return rx.box(
        navbar(),
        rx.el.div(
            rx.vstack(
                rx.vstack(
                    rx.badge("TECHNICAL & EVIDENTIARY SPECIFICATION", color_scheme="blue", variant="soft"),
                    rx.text("6-Layer Digital Image Forensics Pipeline", font_size="1.75rem", font_weight="800", color="#0F172A"),
                    rx.text("VeriForensic AI combines deep neural networks with deterministic signal processing and cryptographic hashing so every verdict is reproducible and explainable.", font_size="0.92rem", color="#475569", max_width="700px"),
                    spacing="2",
                    class_name="vf-hero-center",
                    align_items="center",
                    text_align="center",
                    width="100%",
                ),
                rx.vstack(
                    _method_section("Layer 1", "Vision Transformer (ViT) Synthetic Artifact Detection", "45%", "Evaluates spatial micro-textures, lighting coherence, and diffusion/GAN synthesis fingerprints using a 3-Brain Vision Transformer ensemble."),
                    _method_section("Layer 2", "Visual Saliency & Edge/Texture Mapping", "Visual Proof", "Overlays an edge and texture saliency map for visual review. It is not a model attribution and does not prove tampering."),
                    _method_section("Layer 3", "Error Level Analysis (ELA) Compression Audit", "20%", "Re-compresses submitted imagery at a controlled 90% JPEG baseline and amplifies pixel quantization residuals to expose localized splicing or retouching."),
                    _method_section("Layer 4", "2D Fast Fourier Transform (FFT) Spectral Analysis", "15%", "Applies Hann-windowed 2D FFT to inspect radial frequency fall-off and detect periodic checkerboard spikes caused by neural upsampling."),
                    _method_section("Layer 5", "PRNU Sensor Noise Residual Extraction", "10%", "Extracts high-frequency camera sensor noise across 144 spatial blocks to verify physical sensor grain consistency."),
                    _method_section("Layer 6", "EXIF Provenance & SHA-256 Chain-of-Custody", "10%", "Inspects camera hardware headers, generative AI signatures, and generates tamper-evident SHA-256 PDF dossiers."),
                    spacing="3",
                    width="100%",
                ),
                spacing="5",
                align_items="center",
                padding_y="2rem",
                width="100%",
            ),
            class_name="vf-shell",
        ),
        min_height="100vh",
        background="#F8FAFC",
    )
