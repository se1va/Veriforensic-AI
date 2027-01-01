"""Light SaaS Forensic Image Upload Dropzone Component."""

import reflex as rx
from veriforensic_ai.admin_state import AdminState
from veriforensic_ai.state import ForensicState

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

def _dropzone(slot: int) -> rx.Component:
    uid = f"vf_upload_{slot}"
    return rx.upload(
        rx.vstack(
            rx.icon(tag="cloud-upload", size=30, color="#2563EB"),
            rx.text("Drop suspicious or original image here, or click to browse", font_weight="700", color="#0F172A", text_align="center"),
            rx.text("Up to 10 JPG, PNG or WEBP files • SHA-256 chain-of-custody hashing", font_size="0.82rem", color="#64748B", text_align="center"),
            rx.button(rx.icon(tag="folder-open", size=15), "Choose Image File", size="2", cursor="pointer"),
            spacing="3", align="center", width="100%", padding="1.75rem 1rem",
        ),
        id=uid, key=uid, class_name="vf-dropzone",
        accept={"image/jpeg": [".jpg", ".jpeg"], "image/png": [".png"], "image/webp": [".webp"]},
        max_files=AdminState.max_batch_files_str.to(int),
        on_drop=ForensicState.handle_image_upload(rx.upload_files(upload_id=uid)),
        border="2px dashed #93C5FD", border_radius="16px", background="#FFFFFF", cursor="pointer", width="100%",
    )

def _sample(label: str, kind: str, icon: str, tone: str) -> rx.Component:
    return rx.button(rx.icon(tag=icon, size=14), label, on_click=ForensicState.run_sample_demo(kind), variant="soft", color_scheme=tone, size="1", cursor="pointer")

def _upload_panel() -> rx.Component:
    return rx.vstack(
        rx.match(ForensicState.upload_slot, (0, _dropzone(0)), (1, _dropzone(1)), (2, _dropzone(2)), _dropzone(3)),
        rx.hstack(
            rx.text("No image handy? Try sample evidence:", font_size="0.8rem", font_weight="600", color="#475569"),
            _sample("Sample Real Photo", "real", "camera", "green"),
            _sample("Sample AI Image", "ai", "sparkles", "red"),
            _sample("Sample Edited Receipt", "screenshot", "receipt", "amber"),
            wrap="wrap", justify="center", align_items="center", spacing="2", width="100%",
        ),
        spacing="4", width="100%",
    )

def _scan_lock() -> rx.Component:
    return rx.vstack(
        rx.hstack(rx.spinner(size="3"), rx.text(ForensicState.progress_message, font_weight="800", color="#0F172A"), align_items="center", spacing="3"),
        rx.callout("Scan in progress: please wait until the current forensic report completes.", icon="triangle-alert", color_scheme="amber", width="100%"),
        spacing="3", width="100%", padding="1.5rem", border_radius="16px", background="#FFFFFF", border="2px solid #93C5FD",
    )

def _dropzone(slot: int) -> rx.Component:
    uid = f"vf_upload_{slot}"
    return rx.upload(
        rx.vstack(
            rx.icon(tag="cloud-upload", size=30, color="#2563EB"),
            rx.text("Drop suspicious or original image here, or click to browse", font_weight="700", color="#0F172A", text_align="center"),
            rx.text("Up to 10 JPG, PNG or WEBP files • SHA-256 chain-of-custody hashing", font_size="0.82rem", color="#64748B", text_align="center"),
            rx.button(rx.icon(tag="folder-open", size=15), "Choose Image File", size="2", cursor="pointer"),
            spacing="3", align="center", width="100%", padding="1.75rem 1rem",
        ),
        id=uid, key=uid, class_name="vf-dropzone",
        accept={"image/jpeg": [".jpg", ".jpeg"], "image/png": [".png"], "image/webp": [".webp"]},
        max_files=AdminState.max_batch_files_str.to(int),
        on_drop=ForensicState.handle_image_upload(rx.upload_files(upload_id=uid)),
        border="2px dashed #93C5FD", border_radius="16px", background="#FFFFFF", cursor="pointer", width="100%",
    )

def _sample(label: str, kind: str, icon: str, tone: str) -> rx.Component:
    return rx.button(rx.icon(tag=icon, size=14), label, on_click=ForensicState.run_sample_demo(kind), variant="soft", color_scheme=tone, size="1", cursor="pointer")

def _upload_panel() -> rx.Component:
    return rx.vstack(
        rx.match(ForensicState.upload_slot, (0, _dropzone(0)), (1, _dropzone(1)), (2, _dropzone(2)), _dropzone(3)),
        rx.hstack(
            rx.text("No image handy? Try sample evidence:", font_size="0.8rem", font_weight="600", color="#475569"),
            _sample("Sample Real Photo", "real", "camera", "green"),
            _sample("Sample AI Image", "ai", "sparkles", "red"),
            _sample("Sample Edited Receipt", "screenshot", "receipt", "amber"),
            wrap="wrap", justify="center", align_items="center", spacing="2", width="100%",
        ),
        spacing="4", width="100%",
    )

def _scan_lock() -> rx.Component:
    return rx.vstack(
        rx.hstack(rx.spinner(size="3"), rx.text(ForensicState.progress_message, font_weight="800", color="#0F172A"), align_items="center", spacing="3"),
        rx.callout("Scan in progress: please wait until the current forensic report completes.", icon="triangle-alert", color_scheme="amber", width="100%"),
        spacing="3", width="100%", padding="1.5rem", border_radius="16px", background="#FFFFFF", border="2px solid #93C5FD",
    )

def upload_zone() -> rx.Component:
    """Exactly one of: scan lock, review gate, fresh upload panel."""
    return rx.vstack(
        rx.cond(ForensicState.is_analyzing, _scan_lock(),
                rx.cond(ForensicState.show_review_gate & AdminState.review_gate_enabled, _review_gate_card(), _upload_panel())),
        rx.cond(ForensicState.error_message != "", rx.callout(ForensicState.error_message, icon="triangle-alert", color_scheme="red", width="100%")),
        rx.callout(
            rx.vstack(
                rx.text("For Highest Accuracy: Upload original, uncropped camera files — do not upload WhatsApp/social compressed, forwarded images, or screenshots.", font_size="0.82rem", font_weight="700", color="#1E3A8A"),
                rx.text("Forensic Advisory: Re-compression and messaging apps strip camera EXIF telemetry and alter JPEG quantization grids. Automated scores are probabilistic and should be paired with human review.", font_size="0.77rem", color="#334155"),
                spacing="1",
                align_items="start",
            ),
            icon="info",
            color_scheme="blue",
            variant="soft",
            width="100%",
        ),
        spacing="4", width="100%",
    )
