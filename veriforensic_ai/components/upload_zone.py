"""Light SaaS Forensic Image Upload Dropzone Component."""

import reflex as rx
from veriforensic_ai.admin_state import AdminState
from veriforensic_ai.state import ForensicState

UPLOAD_ID = "forensic_image_dropzone"


def _gate_star_btn(num: int) -> rx.Component:
    s_str = str(num)
    filled = ForensicState.gate_reviewer_rating.to(int) >= num
    return rx.button(
        rx.text(rx.cond(filled, "★", "☆"), font_size="1.45rem", line_height="1.0"),
        on_click=lambda: ForensicState.set_gate_rating(s_str),
        variant="ghost",
        color=rx.cond(filled, "#F59E0B", "#CBD5E1"),
        padding="0.25rem",
        cursor="pointer",
    )

def _review_gate_card() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.center(
                    rx.icon(tag="star", size=20, color="#2563EB"),
                    width="40px",
                    height="40px",
                    border_radius="10px",
                    background="#EFF6FF",
                ),
                rx.vstack(
                    rx.text("Enjoying VeriForensic AI? Share a Quick Review to Unlock Unlimited Scans", font_weight="800", font_size="1.0rem", color="#0F172A"),
                    rx.text("Your first scan was on us! Submit a quick review below to unlock unlimited consecutive uploads.", font_size="0.82rem", color="#475569"),
                    spacing="0",
                    align_items="start",
                ),
                spacing="3",
                align_items="center",
            ),
            rx.flex(
                rx.input(placeholder="Your Name", value=ForensicState.gate_reviewer_name, on_change=ForensicState.set_gate_name, flex="1"),
                rx.hstack(
                    _gate_star_btn(1),
                    _gate_star_btn(2),
                    _gate_star_btn(3),
                    _gate_star_btn(4),
                    _gate_star_btn(5),
                    rx.badge(f"{ForensicState.gate_reviewer_rating} ★", color_scheme="amber", variant="soft"),
                    align_items="center",
                    spacing="1",
                ),
                direction=rx.breakpoints(initial="column", sm="row"),
                gap="3",
                align="center",
                width="100%",
            ),
            rx.text_area(placeholder="How accurate and helpful was your first forensic report?", value=ForensicState.gate_reviewer_comment, on_change=ForensicState.set_gate_comment, rows="2", width="100%"),
            rx.cond(ForensicState.gate_error != "", rx.text(ForensicState.gate_error, color="#DC2626", font_size="0.8rem", font_weight="600")),
            rx.button(
                rx.icon(tag="lock-open", size=16),
                "Submit Review & Unlock Unlimited Uploads",
                on_click=ForensicState.submit_gate_review,
                color_scheme="blue",
                size="2",
                width="100%",
                cursor="pointer",
            ),
            spacing="3",
            width="100%",
        ),
        padding="1.25rem",
        border_radius="16px",
        background="#FFFFFF",
        border="2px solid #2563EB",
        box_shadow="0 10px 28px rgba(37, 99, 235, 0.12)",
        width="100%",
    )

def upload_zone() -> rx.Component:
    """Render upload dropzone, hiding it during active scans and swapping to Review Gate on 2nd upload."""
    return rx.vstack(
        rx.cond(
            ForensicState.is_analyzing,
            rx.box(
                rx.vstack(
                    rx.hstack(
                        rx.spinner(size="3", color="blue"),
                        rx.text(ForensicState.progress_message, font_size="0.98rem", font_weight="800", color="#0F172A"),
                        spacing="3",
                        align_items="center",
                    ),
                    rx.callout(
                        "Scan in progress: Uploads are temporarily locked until the current forensic report completes.",
                        icon="triangle-alert",
                        color_scheme="amber",
                        variant="soft",
                        width="100%",
                    ),
                    spacing="3",
                    width="100%",
                ),
                padding="1.5rem",
                border_radius="16px",
                background="#FFFFFF",
                border="2px solid #93C5FD",
                box_shadow="0 4px 20px rgba(15, 23, 42, 0.04)",
                width="100%",
            ),
            rx.cond(
                ForensicState.show_review_gate,
                _review_gate_card(),
                rx.vstack(
                    rx.box(
                        rx.upload(
                        rx.center(
                            rx.vstack(
                                rx.center(
                                    rx.icon(tag="cloud-upload", size=30, color="#2563EB"),
                                    width="58px",
                                    height="58px",
                                    border_radius="14px",
                                    background="#EFF6FF",
                                    border="1px solid #BFDBFE",
                                ),
                                rx.text("Drop suspicious or original image here, or click to browse", font_size="1.05rem", font_weight="700", color="#0F172A", text_align="center"),
                                rx.text("Supports single or batch uploads (up to 10 JPG, PNG, WEBP files) • Automatic SHA-256 chain-of-custody hashing", font_size="0.82rem", color="#64748B", text_align="center"),
                                rx.button(rx.icon(tag="folder-open", size=15), "Choose Image File", color_scheme="blue", variant="solid", size="2", cursor="pointer"),
                                rx.hstack(
                                    rx.badge("ViT Neural Detector", variant="soft", color_scheme="blue"),
                                    rx.badge("Grad-CAM Heatmap", variant="soft", color_scheme="indigo"),
                                    rx.badge("ELA Tamper Map", variant="soft", color_scheme="amber"),
                                    rx.badge("2D FFT Spectrum", variant="soft", color_scheme="purple"),
                                    rx.badge("Sensor Noise", variant="soft", color_scheme="teal"),
                                    rx.badge("EXIF Telemetry", variant="soft", color_scheme="gray"),
                                    wrap="wrap",
                                    justify="center",
                                    spacing="2",
                                    padding_top="0.5rem",
                                ),
                                spacing="3",
                                align="center",
                                justify="center",
                                align_items="center",
                                margin_x="auto",
                                width="100%",
                                padding_y={"base": "1.25rem", "md": "1.75rem"},
                                padding_x="1rem",
                            ),
                            width="100%",
                        ),
                        id=UPLOAD_ID,
                        on_mount=rx.clear_selected_files(UPLOAD_ID),
                        accept={"image/jpeg": [".jpg", ".jpeg"], "image/png": [".png"], "image/webp": [".webp"]},
                        max_files=AdminState.max_batch_files_str.to(int),
                        on_drop=ForensicState.handle_image_upload(rx.upload_files(upload_id=UPLOAD_ID)),
                        border="2px dashed #93C5FD",
                        border_radius="16px",
                        background="#FFFFFF",
                        _hover={"border_color": "#2563EB", "background": "#F8FAFC"},
                        box_shadow="0 4px 20px rgba(15, 23, 42, 0.04)",
                        cursor="pointer",
                        width="100%",
                    ),
                        key=ForensicState.upload_generation.to(str),
                        width="100%",
                    ),
                    rx.cond(
                        rx.selected_files(UPLOAD_ID).length() > 0,
                        rx.hstack(
                            rx.icon(tag="file-check", size=16, color="#2563EB"),
                            rx.text(rx.selected_files(UPLOAD_ID).join(", "), font_size="0.82rem", font_weight="600", color="#0F172A", truncate=True, flex="1"),
                            rx.button(
                                rx.icon(tag="play", size=14),
                                "Analyze Now",
                                on_click=ForensicState.handle_image_upload(rx.upload_files(upload_id=UPLOAD_ID)),
                                color_scheme="blue",
                                size="2",
                                cursor="pointer",
                            ),
                            width="100%",
                            padding="0.75rem 1rem",
                            border_radius="12px",
                            background="#EFF6FF",
                            border="1px solid #93C5FD",
                            align_items="center",
                            spacing="3",
                        ),
                    ),
                    rx.hstack(
                        rx.text("No image handy? Try instant sample evidence:", font_size="0.8rem", font_weight="600", color="#475569"),
                        rx.button(rx.icon(tag="camera", size=14), "Sample Real Photo", on_click=lambda: ForensicState.run_sample_demo("real"), variant="soft", color_scheme="green", size="1", cursor="pointer"),
                        rx.button(rx.icon(tag="sparkles", size=14), "Sample AI Image", on_click=lambda: ForensicState.run_sample_demo("ai"), variant="soft", color_scheme="red", size="1", cursor="pointer"),
                        rx.button(rx.icon(tag="receipt", size=14), "Sample Edited Receipt", on_click=lambda: ForensicState.run_sample_demo("screenshot"), variant="soft", color_scheme="amber", size="1", cursor="pointer"),
                        wrap="wrap",
                        align_items="center",
                        justify="center",
                        spacing="2",
                        width="100%",
                    ),
                    spacing="4",
                    width="100%",
                ),
            ),
        ),
        rx.cond(
            ForensicState.error_message != "",
            rx.callout(ForensicState.error_message, icon="triangle-alert", color_scheme="red", variant="soft", width="100%"),
        ),
        rx.callout(
            rx.vstack(
                rx.text("For Highest Accuracy: Upload clear, original, uncropped images (avoid WhatsApp forwards or screenshots when possible).", font_size="0.8rem", font_weight="700", color="#1E3A8A"),
                rx.text("Forensic Advisory: While VeriForensic AI combines 3 neural brains, 6 signal layers, and Groq 120B visual verification, no automated detector is 100% infallible—use these findings as high-confidence investigative support alongside human review.", font_size="0.77rem", color="#334155"),
                spacing="1",
                align_items="start",
            ),
            icon="info",
            color_scheme="blue",
            variant="soft",
            width="100%",
        ),
        spacing="4",
        width="100%",
    )
