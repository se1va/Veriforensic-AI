"""Executive Privileged Admin Command Center (/admin) for VeriForensic AI."""

import reflex as rx
from veriforensic_ai.admin_state import AdminState
from veriforensic_ai.components.admin_widgets import password_rotation_card, stat_box, system_tuning_card
from veriforensic_ai.components.navbar import navbar

def admin_page() -> rx.Component:
    """Render full-control Admin Command Center with hidden passwords + eye toggles."""
    return rx.box(
        navbar(),
        rx.el.div(
            rx.cond(
            AdminState.is_authenticated,
            rx.vstack(
                rx.flex(
                    rx.vstack(
                        rx.badge("PRIVILEGED ADMIN CONSOLE", color_scheme="blue", variant="solid"),
                        rx.heading("VeriForensic AI Command Center", size="7", font_weight="800", color="#0F172A"),
                        spacing="1",
                        align_items="start",
                    ),
                    rx.hstack(
                        rx.button(rx.cond(AdminState.maintenance_mode, "Exit Maintenance", "Maintenance Mode"), on_click=AdminState.toggle_maintenance_mode, color_scheme=rx.cond(AdminState.maintenance_mode, "red", "gray"), variant="soft", size="2"),
                        rx.button(rx.cond(AdminState.uploads_enabled, "Pause Uploads", "Resume Uploads"), on_click=AdminState.toggle_uploads_lockdown, color_scheme=rx.cond(AdminState.uploads_enabled, "amber", "green"), size="2"),
                        rx.button(rx.cond(AdminState.review_gate_enabled, "Disable Review Gate", "Enable Review Gate"), on_click=AdminState.toggle_review_gate, color_scheme="blue", variant="soft", size="2"),
                        rx.button("Export CSV", on_click=AdminState.export_scans_csv, variant="soft", color_scheme="green", size="2"),
                        rx.button("Lock", on_click=AdminState.logout_admin, variant="outline", color_scheme="gray", size="2"),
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
                    stat_box("Total Scans", AdminState.total_scans, "#0F172A"),
                    stat_box("Fake / Edited Flagged", AdminState.fake_scans, "#DC2626"),
                    stat_box("Authentic Verified", AdminState.real_scans, "#16A34A"),
                    stat_box("Customer Reviews", AdminState.total_reviews, "#2563EB"),
                    columns=rx.breakpoints(initial="2", md="4"),
                    spacing="4",
                    width="100%",
                ),
                rx.tabs.root(
                    rx.tabs.list(
                        rx.tabs.trigger(rx.hstack(rx.icon(tag="sliders-horizontal", size=15), rx.text("Site & Engine Tuning"), spacing="2", align_items="center"), value="tuning", cursor="pointer"),
                        rx.tabs.trigger(rx.hstack(rx.icon(tag="images", size=15), rx.text("Sample Images"), spacing="2", align_items="center"), value="samples", cursor="pointer"),
                        rx.tabs.trigger(rx.hstack(rx.icon(tag="message-square", size=15), rx.text("Reviews & Replies"), spacing="2", align_items="center"), value="reviews", cursor="pointer"),
                        rx.tabs.trigger(rx.hstack(rx.icon(tag="shield-check", size=15), rx.text("Logs & Security"), spacing="2", align_items="center"), value="security", cursor="pointer"),
                        wrap="wrap",
                    ),
                    rx.tabs.content(
                        rx.vstack(system_tuning_card(), padding_top="1rem", width="100%"),
                        value="tuning",
                    ),
                    rx.tabs.content(
                        rx.vstack(rx.box(
                    rx.vstack(
                        rx.hstack(
                            rx.icon(tag="images", size=20, color="#2563EB"),
                            rx.text("Sample Evidence Image Manager (Live Lab Demo Buttons)", font_weight="800", font_size="1.05rem", color="#0F172A"),
                            rx.spacer(),
                            rx.cond(AdminState.sample_status_msg != "", rx.badge(AdminState.sample_status_msg, color_scheme="green", variant="soft")),
                            width="100%",
                            align_items="center",
                            wrap="wrap",
                        ),
                        rx.text("Upload custom images to replace the 3 instant demo buttons on /lab (Sample Real Photo, Sample AI Image, Sample Edited Receipt).", font_size="0.82rem", color="#64748B"),
                        rx.grid(
                            *[
                                rx.box(
                                    rx.vstack(
                                        rx.text(title, font_weight="700", font_size="0.88rem", color="#0F172A"),
                                        rx.upload(
                                            rx.button(f"Choose {title}", size="2", variant="soft", color_scheme="blue", width="100%", cursor="pointer"),
                                            id=f"admin_sample_{slot}",
                                            accept={"image/png": [".png"], "image/jpeg": [".jpg", ".jpeg"], "image/webp": [".webp"]},
                                            max_files=1,
                                            width="100%",
                                        ),
                                        rx.hstack(
                                            rx.button("Save Image", size="2", color_scheme="blue", on_click=AdminState.upload_custom_sample(slot, rx.upload_files(upload_id=f"admin_sample_{slot}")), flex="1", cursor="pointer"),
                                            rx.button("Reset", size="2", variant="outline", color_scheme="gray", on_click=AdminState.reset_custom_sample(slot), cursor="pointer"),
                                            width="100%",
                                            spacing="2",
                                        ),
                                        spacing="2",
                                        width="100%",
                                    ),
                                    padding="1rem",
                                    border_radius="12px",
                                    background="#F8FAFC",
                                    border="1px solid #E2E8F0",
                                )
                                for slot, title in [("real", "Sample Real Photo"), ("ai", "Sample AI Image"), ("edited", "Sample Edited Receipt")]
                            ],
                            columns=rx.breakpoints(initial="1", md="3"),
                            spacing="3",
                            width="100%",
                        ),
                        spacing="3",
                        width="100%",
                    ),
                    padding="1.25rem",
                    border_radius="14px",
                    background="#FFFFFF",
                    border="1px solid #E2E8F0",
                    width="100%",
                ), padding_top="1rem", width="100%"),
                        value="samples",
                    ),
                    rx.tabs.content(
                        rx.vstack(rx.grid(
                    rx.box(
                        rx.vstack(
                            rx.text("Customer Reviews Moderation", font_weight="800", font_size="1.05rem", color="#0F172A"),
                            rx.foreach(
                                AdminState.reviews_list,
                                lambda r: rx.vstack(
                                    rx.hstack(
                                        rx.vstack(
                                            rx.text(f"{r['name']} ({r['stars']})", font_weight="700", font_size="0.85rem", color="#0F172A"),
                                            rx.text(r["comment"], font_size="0.8rem", color="#475569"),
                                            spacing="0",
                                            align_items="start",
                                            flex="1",
                                        ),
                                        rx.button("Delete", on_click=lambda: AdminState.delete_customer_review(r["id"]), color_scheme="red", variant="soft", size="1", cursor="pointer"),
                                        width="100%",
                                        align_items="center",
                                    ),
                                    rx.cond(
                                        r["admin_reply"] != "",
                                        rx.box(
                                            rx.text(f"Admin Reply: {r['admin_reply']}", font_size="0.78rem", color="#1E3A8A", font_weight="600"),
                                            padding="0.5rem",
                                            border_radius="8px",
                                            background="#EFF6FF",
                                            border="1px solid #BFDBFE",
                                            width="100%",
                                        ),
                                    ),
                                    rx.hstack(
                                        rx.input(
                                            placeholder="Write an official Admin reply...",
                                            value=AdminState.reply_inputs.get(r["id"], ""),
                                            on_change=lambda val: AdminState.set_reply_input(r["id"], val), on_key_down=lambda k: rx.cond(k == "Enter", AdminState.submit_review_reply(r["id"]), rx.noop()),
                                            size="1",
                                            flex="1",
                                        ),
                                        rx.button("Reply", on_click=lambda: AdminState.submit_review_reply(r["id"]), color_scheme="blue", size="1", cursor="pointer"),
                                        width="100%",
                                        spacing="2",
                                    ),
                                    spacing="2",
                                    padding="0.75rem",
                                    border_radius="10px",
                                    background="#F8FAFC",
                                    border="1px solid #E2E8F0",
                                    width="100%",
                                ),
                            ),
                            spacing="3",
                            width="100%",
                        ),
                        padding="1.25rem",
                        border_radius="14px",
                        background="#FFFFFF",
                        border="1px solid #E2E8F0",
                    ),
                    rx.box(
                        rx.vstack(
                            rx.text("Recent Scan Audit Log Control", font_weight="800", font_size="1.05rem", color="#0F172A"),
                            rx.foreach(AdminState.admin_scans_list, lambda s: rx.hstack(rx.vstack(rx.text(f"{s['filename']} ({s['score']})", font_weight="700", font_size="0.84rem", color="#0F172A"), rx.text(f"{s['verdict']} • {s['scan_id']}", font_size="0.74rem", color="#64748B"), spacing="0", align_items="start", flex="1"), rx.button("Remove", on_click=lambda: AdminState.delete_forensic_scan(s["scan_id"]), color_scheme="red", variant="soft", size="1"), padding="0.75rem", border_radius="10px", background="#F8FAFC", border="1px solid #E2E8F0", width="100%", align_items="center")),
                            spacing="3",
                            width="100%",
                        ),
                        padding="1.25rem",
                        border_radius="14px",
                        background="#FFFFFF",
                        border="1px solid #E2E8F0",
                    ),
                    columns=rx.breakpoints(initial="1", lg="2"),
                    spacing="4",
                    width="100%",
                ), padding_top="1rem", width="100%"),
                        value="reviews",
                    ),
                    rx.tabs.content(
                        rx.vstack(password_rotation_card(), padding_top="1rem", width="100%"),
                        value="security",
                    ),
                    default_value="tuning",
                    width="100%",
                ),
                width="100%",
                max_width="1320px",
                
                padding_y="1.5rem",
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
                            rx.input(type=rx.cond(AdminState.show_login_pass, "text", "password"), placeholder="Admin Password", value=AdminState.password_input, on_change=AdminState.set_password_input, on_key_down=lambda k: rx.cond(k == "Enter", AdminState.login_admin(), rx.noop()), width="100%"),
                            rx.button(rx.icon(tag=rx.cond(AdminState.show_login_pass, "eye-off", "eye"), size=16), on_click=AdminState.toggle_show_login_pass, variant="soft", color_scheme="gray", cursor="pointer"),
                            width="100%",
                            spacing="2",
                        ),
                        rx.button("Sign In to Admin Console", on_click=AdminState.login_admin, color_scheme="blue", width="100%", cursor="pointer"),
                        rx.cond(AdminState.auth_error != "", rx.callout(AdminState.auth_error, color_scheme="red", variant="soft", width="100%")),
                        spacing="3",
                        align_items="center",
                    ),
                    padding="1.75rem",
                    border_radius="16px",
                    background="#FFFFFF",
                    border="1px solid #CBD5E1",
                    box_shadow="0 8px 30px rgba(15, 23, 42, 0.08)",
                    max_width="420px",
                    width="100%",
                ),
                padding_y="4rem",
                padding_x="1rem",
                width="100%",
            ),
        ),
            class_name="vf-shell",
        ),
        min_height="100vh",
        background="#F8FAFC",
    )
