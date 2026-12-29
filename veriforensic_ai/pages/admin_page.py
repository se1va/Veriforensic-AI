"""Privileged Admin Control Center (/admin) with Password Rotation."""

import reflex as rx
from veriforensic_ai.admin_state import AdminState
from veriforensic_ai.components.navbar import navbar

def _stat_box(label: str, val_var: rx.Var, color_hex: str) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.text(label, font_size="0.75rem", font_weight="700", color="#64748B", text_transform="uppercase"),
            rx.text(val_var, font_size="1.8rem", font_weight="800", color=color_hex),
            spacing="1",
            align_items="start",
        ),
        padding="4",
        border_radius="12px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        width="100%",
    )

def admin_page() -> rx.Component:
    """Render username + password protected Admin Dashboard with live password rotation."""
    return rx.box(
        navbar(),
        rx.cond(
            AdminState.is_authenticated,
            rx.vstack(
                rx.flex(
                    rx.vstack(
                        rx.badge("PRIVILEGED ADMIN CONSOLE • ANAMAHT", color_scheme="blue", variant="solid"),
                        rx.heading("VeriForensic AI Control Center", size="7", font_weight="800", color="#0F172A"),
                        spacing="1",
                        align_items="start",
                    ),
                    rx.hstack(
                        rx.button(
                            rx.cond(AdminState.uploads_enabled, "Pause Public Uploads", "Resume Public Uploads"),
                            on_click=AdminState.toggle_uploads_lockdown,
                            color_scheme=rx.cond(AdminState.uploads_enabled, "amber", "green"),
                            size="2",
                        ),
                        rx.button("Purge Temp Disk Files", on_click=AdminState.purge_old_files_now, variant="soft", color_scheme="red", size="2"),
                        rx.button("Lock Console", on_click=AdminState.logout_admin, variant="outline", color_scheme="gray", size="2"),
                        wrap="wrap",
                        spacing="2",
                    ),
                    direction=rx.breakpoints(initial="column", md="row"),
                    justify="between",
                    align="center",
                    gap="4",
                    width="100%",
                ),
                rx.cond(AdminState.admin_notice != "", rx.callout(AdminState.admin_notice, color_scheme="blue", variant="soft", width="100%")),
                rx.grid(
                    _stat_box("Total Scans", AdminState.total_scans, "#0F172A"),
                    _stat_box("Fake / Edited Flagged", AdminState.fake_scans, "#DC2626"),
                    _stat_box("Authentic Verified", AdminState.real_scans, "#16A34A"),
                    _stat_box("Customer Reviews", AdminState.total_reviews, "#2563EB"),
                    columns=rx.breakpoints(initial="2", md="4"),
                    spacing="4",
                    width="100%",
                ),
                # Security & Password Rotation Panel
                rx.box(
                    rx.vstack(
                        rx.hstack(
                            rx.icon(tag="key-round", size=18, color="#2563EB"),
                            rx.text("Admin Security & Password Rotation", font_weight="800", font_size="1.02rem", color="#0F172A"),
                            spacing="2",
                            align_items="center",
                        ),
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
                    padding="5",
                    border_radius="14px",
                    background="#FFFFFF",
                    border="1px solid #CBD5E1",
                    width="100%",
                ),
                rx.grid(
                    rx.box(
                        rx.vstack(
                            rx.text("Customer Reviews Moderation", font_weight="800", font_size="1.05rem", color="#0F172A"),
                            rx.foreach(
                                AdminState.reviews_list,
                                lambda r: rx.hstack(
                                    rx.vstack(
                                        rx.text(f"{r['name']} ({r['stars']})", font_weight="700", font_size="0.85rem", color="#0F172A"),
                                        rx.text(r["comment"], font_size="0.8rem", color="#475569"),
                                        spacing="0",
                                        align_items="start",
                                        flex="1",
                                    ),
                                    rx.button("Delete", on_click=lambda: AdminState.delete_customer_review(r["id"]), color_scheme="red", variant="soft", size="1"),
                                    padding="3",
                                    border_radius="10px",
                                    background="#F8FAFC",
                                    border="1px solid #E2E8F0",
                                    width="100%",
                                    align_items="center",
                                ),
                            ),
                            spacing="3",
                            width="100%",
                        ),
                        padding="5",
                        border_radius="14px",
                        background="#FFFFFF",
                        border="1px solid #E2E8F0",
                    ),
                    rx.box(
                        rx.vstack(
                            rx.text("Recent Scan Audit Log Control", font_weight="800", font_size="1.05rem", color="#0F172A"),
                            rx.foreach(
                                AdminState.admin_scans_list,
                                lambda s: rx.hstack(
                                    rx.vstack(
                                        rx.text(f"{s['filename']} ({s['score']})", font_weight="700", font_size="0.84rem", color="#0F172A"),
                                        rx.text(f"{s['verdict']} • {s['scan_id']}", font_size="0.74rem", color="#64748B"),
                                        spacing="0",
                                        align_items="start",
                                        flex="1",
                                    ),
                                    rx.button("Remove", on_click=lambda: AdminState.delete_forensic_scan(s["scan_id"]), color_scheme="red", variant="soft", size="1"),
                                    padding="3",
                                    border_radius="10px",
                                    background="#F8FAFC",
                                    border="1px solid #E2E8F0",
                                    width="100%",
                                    align_items="center",
                                ),
                            ),
                            spacing="3",
                            width="100%",
                        ),
                        padding="5",
                        border_radius="14px",
                        background="#FFFFFF",
                        border="1px solid #E2E8F0",
                    ),
                    columns=rx.breakpoints(initial="1", lg="2"),
                    spacing="4",
                    width="100%",
                ),
                width="100%",
                max_width="1320px",
                margin="0 auto",
                padding="6",
                spacing="6",
            ),
            rx.center(
                rx.box(
                    rx.vstack(
                        rx.icon(tag="lock", size=28, color="#2563EB"),
                        rx.heading("Admin Login", size="5", color="#0F172A"),
                        rx.text("Restricted administrative console. Brute-force attempts are locked out automatically.", font_size="0.82rem", color="#64748B", text_align="center"),
                        rx.input(placeholder="Admin Username", value=AdminState.username_input, on_change=AdminState.set_username_input, width="100%"),
                        rx.hstack(
    rx.input(type=rx.cond(AdminState.show_login_pass, "text", "password"), placeholder="Admin Password", value=AdminState.password_input, on_change=AdminState.set_password_input, width="100%"),
    rx.button(rx.icon(tag=rx.cond(AdminState.show_login_pass, "eye-off", "eye"), size=16), on_click=AdminState.toggle_show_login_pass, variant="soft", color_scheme="gray", cursor="pointer"),
    width="100%",
    spacing="2",
),
                        rx.button("Sign In to Admin Console", on_click=AdminState.login_admin, color_scheme="blue", width="100%", cursor="pointer"),
                        rx.cond(AdminState.auth_error != "", rx.callout(AdminState.auth_error, color_scheme="red", variant="soft", width="100%")),
                        spacing="3",
                        align_items="center",
                    ),
                    padding="7",
border_radius="16px",
background="#FFFFFF",
border="1px solid #CBD5E1",
box_shadow="0 8px 30px rgba(15, 23, 42, 0.08)",
max_width="420px",
width="100%",
),
padding_y="16",
padding_x="4",
width="100%",
),
),
min_height="100vh",
background="#F8FAFC",
)
