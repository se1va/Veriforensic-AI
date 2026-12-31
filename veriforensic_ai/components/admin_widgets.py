"""Modular Executive Control Cards for the VeriForensic AI Admin Console."""

import reflex as rx
from veriforensic_ai.admin_state import AdminState

def stat_box(label: str, val_var: rx.Var, color_hex: str) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.text(label, font_size="0.75rem", font_weight="700", color="#64748B", text_transform="uppercase"),
            rx.text(val_var, font_size="1.8rem", font_weight="800", color=color_hex),
            spacing="1",
            align_items="start",
        ),
        padding="1rem",
        border_radius="12px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        width="100%",
    )

def system_tuning_card() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(rx.icon(tag="sliders-horizontal", size=18, color="#2563EB"), rx.text("Live Website & AI Engine Tuning", font_weight="800", font_size="1.02rem", color="#0F172A"), spacing="2", align_items="center"),
            rx.flex(
                rx.input(placeholder="Broadcast live banner message to all visitors...", value=AdminState.announcement_input, on_change=AdminState.set_announcement_input, flex="1"),
                rx.button("Publish Banner", on_click=AdminState.publish_announcement, color_scheme="blue"),
                rx.button("Clear", on_click=AdminState.clear_announcement, variant="soft", color_scheme="gray"),
                direction=rx.breakpoints(initial="column", sm="row"),
                gap="2",
                width="100%",
            ),
            rx.hstack(
                rx.text("Max MB:", font_size="0.82rem", font_weight="600", color="#334155"),
                rx.select(["10", "20", "30", "50"], value=AdminState.max_upload_mb_str, on_change=AdminState.set_max_upload_mb_str),
                rx.text("Max Files/Batch:", font_size="0.82rem", font_weight="600", color="#334155"), rx.select(["1", "3", "5", "10", "15", "20"], value=AdminState.max_batch_files_str, on_change=AdminState.set_max_batch_files_str, size="2"), rx.text("Rate/min:", font_size="0.82rem", font_weight="600", color="#334155"),
                rx.select(["3", "8", "15", "30"], value=AdminState.rate_limit_str, on_change=AdminState.set_rate_limit_str),
                rx.text("Fake Threshold %:", font_size="0.82rem", font_weight="600", color="#334155"),
                rx.select(["45", "50", "55", "60", "65"], value=AdminState.fake_threshold_str, on_change=AdminState.set_fake_threshold_str),
                rx.button("Apply Settings", on_click=AdminState.apply_system_tuning, size="2", color_scheme="blue"),
                rx.spacer(),
                rx.button("Purge Temp Files", on_click=AdminState.purge_old_files_now, size="2", variant="soft", color_scheme="amber"),
                rx.button("Clear All Scans", on_click=AdminState.clear_all_scan_history, size="2", variant="soft", color_scheme="red"),
                wrap="wrap",
                align_items="center",
                spacing="2",
                width="100%",
            ),
            spacing="3",
            width="100%",
        ),
        padding="1.25rem",
        border_radius="14px",
        background="#FFFFFF",
        border="1px solid #CBD5E1",
        width="100%",
    )

def password_rotation_card() -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(rx.icon(tag="key-round", size=18, color="#2563EB"), rx.text("Admin Password Rotation", font_weight="800", font_size="1.02rem", color="#0F172A"), spacing="2", align_items="center"),
            rx.grid(
                rx.input(type=rx.cond(AdminState.show_rotate_pass, "text", "password"), placeholder="Current Password", value=AdminState.current_pass_input, on_change=AdminState.set_current_pass_input),
                rx.input(type=rx.cond(AdminState.show_rotate_pass, "text", "password"), placeholder="New Password (min 8 chars)", value=AdminState.new_pass_input, on_change=AdminState.set_new_pass_input),
                rx.input(type=rx.cond(AdminState.show_rotate_pass, "text", "password"), placeholder="Confirm New Password", value=AdminState.confirm_pass_input, on_change=AdminState.set_confirm_pass_input),
                rx.hstack(
                    rx.button(rx.icon(tag=rx.cond(AdminState.show_rotate_pass, "eye-off", "eye"), size=16), on_click=AdminState.toggle_show_rotate_pass, variant="soft", color_scheme="gray", cursor="pointer"),
                    rx.button("Update Password", on_click=AdminState.change_admin_password, color_scheme="blue", flex="1", cursor="pointer"),
                    spacing="2",
                    width="100%",
                ),
                columns=rx.breakpoints(initial="1", md="4"),
                spacing="3",
                width="100%",
            ),
            rx.cond(AdminState.pass_change_msg != "", rx.text(AdminState.pass_change_msg, font_size="0.82rem", font_weight="600", color="#2563EB")),
            spacing="3",
            width="100%",
        ),
        padding="1.25rem",
        border_radius="14px",
        background="#FFFFFF",
        border="1px solid #CBD5E1",
        width="100%",
    )
