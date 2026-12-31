"""Public Customer Reviews & Interactive Star-Rating Component."""

import reflex as rx
from veriforensic_ai.admin_state import AdminState

def _star_picker_button(star_num: int) -> rx.Component:
    star_str = str(star_num)
    is_filled = AdminState.reviewer_rating.to(int) >= star_num
    return rx.button(
        rx.text(rx.cond(is_filled, "★", "☆"), font_size="1.45rem", line_height="1.0"),
        on_click=lambda: AdminState.set_reviewer_rating(star_str),
        variant="ghost",
        color=rx.cond(is_filled, "#F59E0B", "#CBD5E1"),
        padding="0.25rem",
        cursor="pointer",
    )

def review_section() -> rx.Component:
    """Render verified user reviews and interactive star-rating submission form."""
    return rx.box(
        rx.vstack(
            rx.vstack(
                rx.badge("USER FEEDBACK & REVIEWS", color_scheme="blue", variant="soft", radius="full"),
                rx.heading("Trusted by Investigators & Everyday Users", size="6", font_weight="800", color="#0F172A"),
                spacing="1",
                align_items="start",
                width="100%",
            ),
            rx.grid(
                rx.box(
                    rx.vstack(
                        rx.text("Leave a Review", font_size="1.0rem", font_weight="700", color="#0F172A"),
                        rx.input(placeholder="Your Name or Organization", value=AdminState.reviewer_name, on_change=AdminState.set_reviewer_name, on_key_down=lambda k: rx.cond(k == "Enter", AdminState.submit_public_review(), rx.noop()), width="100%"),
                        rx.hstack(
                            rx.text("Your Rating:", font_size="0.84rem", font_weight="600", color="#475569"),
                            _star_picker_button(1),
                            _star_picker_button(2),
                            _star_picker_button(3),
                            _star_picker_button(4),
                            _star_picker_button(5),
                            rx.badge(f"{AdminState.reviewer_rating} / 5 ★", color_scheme="amber", variant="soft"),
                            align_items="center",
                            spacing="1",
                        ),
                        rx.text_area(placeholder="Share your experience with VeriForensic AI...", value=AdminState.reviewer_comment, on_change=AdminState.set_reviewer_comment, width="100%", rows="3"),
                        rx.button("Submit Review", on_click=AdminState.submit_public_review, color_scheme="blue", width="100%", cursor="pointer"),
                        rx.cond(AdminState.review_status != "", rx.text(AdminState.review_status, font_size="0.8rem", color="#2563EB", font_weight="600")),
                        spacing="3",
                        width="100%",
                    ),
                    padding="1.25rem",
                    border_radius="14px",
                    background="#FFFFFF",
                    border="1px solid #E2E8F0",
                ),
                rx.box(
                    rx.cond(
                        AdminState.reviews_list.length() > 0,
                        rx.vstack(
                            rx.foreach(
                                AdminState.reviews_list,
                                lambda r: rx.box(
                                    rx.vstack(
                                        rx.hstack(
                                            rx.text(r["name"], font_weight="700", font_size="0.88rem", color="#0F172A"),
                                            rx.spacer(),
                                            rx.text(r["stars"], color="#F59E0B", font_size="1.0rem", letter_spacing="0.08em"),
                                            width="100%",
                                        ),
                                        rx.text(r["comment"], font_size="0.82rem", color="#334155"),
                                        rx.cond(
                                            r["admin_reply"] != "",
                                            rx.box(
                                                rx.vstack(
                                                    rx.hstack(
                                                        rx.icon(tag="shield-check", size=14, color="#2563EB"),
                                                        rx.text("Verified Admin Response", font_size="0.74rem", font_weight="700", color="#1D4ED8"),
                                                        spacing="1",
                                                        align_items="center",
                                                    ),
                                                    rx.text(r["admin_reply"], font_size="0.8rem", color="#1E3A8A"),
                                                    spacing="1",
                                                    align_items="start",
                                                ),
                                                padding="0.625rem",
                                                border_radius="8px",
                                                background="#EFF6FF",
                                                border="1px solid #BFDBFE",
                                                width="100%",
                                                margin_top="0.25rem",
                                            ),
                                        ),
                                        rx.text(r["timestamp"], font_size="0.7rem", color="#94A3B8"),
                                        spacing="1",
                                        align_items="start",
                                    ),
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
                        rx.center(rx.text("Be the first to share a ★★★★★ review of VeriForensic AI.", color="#64748B", font_size="0.88rem"), padding="2rem"),
                    ),
                    padding="1.25rem",
                    border_radius="14px",
                    background="#FFFFFF",
                    border="1px solid #E2E8F0",
                    max_height="360px",
                    overflow_y="auto",
                ),
                columns=rx.breakpoints(initial="1", md="2"),
                spacing="4",
                width="100%",
            ),
            spacing="4",
            width="100%",
        ),
        width="100%",
    )
