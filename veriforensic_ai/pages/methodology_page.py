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
            class_name="vf-hero-center", align_items="center", text_align="center",
        ),
        padding="1.25rem",
        border_radius="14px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        box_shadow="0 2px 10px rgba(15, 23, 42, 0.03)",
        width="100%",
    )


def methodology_page() -> rx.Component:
    """Render institutional documentation for legal and technical reviewers."""
    return rx.box(
        navbar(),
        rx.el.div(
            rx.vstack(
            rx.vstack(
                rx.badge("TECHNICAL & EVIDENTIARY SPECIFICATION", color_scheme="blue", variant="soft"),
                rx.heading("6-Layer Digital Image Forensics Pipeline", size="7", font_weight="800", color="#0F172A"),
                rx.text(
                    "VeriForensic AI combines deep neural networks with deterministic signal processing and cryptographic hashing so every verdict is reproducible and explainable.",
                    font_size="0.95rem",
                    color="#475569",
                    max_width="820px",
                ),
                spacing="2",
                align_items="start",
                width="100%",
            ),
            rx.vstack(
                _method_section("Layer 1", "Vision Transformer (ViT) Synthetic Artifact Detection", "45%", "Evaluates spatial micro-textures, lighting coherence, and diffusion/GAN synthesis fingerprints using a fine-tuned Hugging Face Vision Transformer backbone."),
                _method_section("Layer 2", "Grad-CAM Visual Saliency Mapping", "Visual Proof", "Overlays an edge and texture saliency map for visual review. It is not a model attribution and does not prove tampering."),
                _method_section("Layer 3", "Error Level Analysis (ELA) Compression Audit", "20%", "Re-compresses submitted imagery at a controlled 90% JPEG baseline and amplifies pixel quantization residuals to expose localized splicing or Photoshop retouching."),
                _method_section("Layer 4", "2D Fast Fourier Transform (FFT) Spectral Analysis", "15%", "Applies Hann-windowed 2D FFT to inspect radial frequency fall-off and detect periodic checkerboard spikes caused by neural upsampling layers."),
                _method_section("Layer 5", "Sensor Noise Residual & PRNU Consistency", "10%", "Extracts high-pass Gaussian noise residuals across 64 spatial blocks to verify authentic CMOS/CCD sensor grain uniformity."),
                _method_section("Layer 6", "EXIF Telemetry & SHA-256 Chain of Custody", "10% + Hard Override", "Audits binary EXIF/XMP headers for camera hardware telemetry or generative AI software signatures while binding the evidence to a SHA-256 digest."),
                spacing="4",
                width="100%",
            ),
            width="100%",
            max_width="1100px",
            padding_y="1.5rem",
            spacing="6",
        ),
            class_name="vf-shell",
        ),
        min_height="100vh",
        background="#F8FAFC",
    )
