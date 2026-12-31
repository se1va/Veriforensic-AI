"""Responsive Enterprise Navigation Header for VeriForensic AI."""

import reflex as rx
from veriforensic_ai.admin_state import AdminState
from veriforensic_ai.config import SETTINGS

def _nav_link(label: str, href: str, icon_tag: str) -> rx.Component:
    return rx.link(
        rx.hstack(
            rx.icon(tag=icon_tag, size=15),
            rx.text(label, font_size="0.85rem", font_weight="600"),
            spacing="2",
            align_items="center",
            padding_x="0.75rem",
            padding_y="0.5rem",
            border_radius="8px",
            color="#334155",
            _hover={"background": "#EFF6FF", "color": "#2563EB"},
        ),
        href=href,
        underline="none",
    )

def navbar() -> rx.Component:
    """Render deterministic desktop and mobile navigation bars."""
    return rx.box(
        rx.cond(
            AdminState.active_announcement != "",
            rx.center(
                rx.text(AdminState.active_announcement, font_size="0.82rem", font_weight="700", color="#FFFFFF"),
                background="#2563EB",
                padding_y="0.5rem",
                padding_x="1rem",
                width="100%",
            ),
        ),
        rx.cond(
            AdminState.maintenance_mode,
            rx.center(
                rx.text("SYSTEM NOTICE: VeriForensic AI is currently undergoing scheduled maintenance. Please check back shortly.", font_size="0.82rem", font_weight="700", color="#991B1B"),
                background="#FEE2E2",
                padding_y="0.5rem",
                padding_x="1rem",
                width="100%",
            ),
        ),
        rx.vstack(
            rx.hstack(
                rx.link(
                    rx.hstack(
                        rx.center(
                            rx.image(src="/veriforensic_azure_logo.png", width="38px", height="38px", object_fit="contain"),
                            width="36px",
                            height="36px",
                            border_radius="10px",
                            background="transparent",
                        ),
                        rx.vstack(
                            rx.text(SETTINGS.APP_NAME, font_size="1.1rem", font_weight="800", color="#0F172A"),
                            rx.text("Digital Media Forensics", font_size="0.7rem", color="#64748B", display={"base": "none", "sm": "block"}),
                            spacing="0",
                            align_items="start",
                        ),
                        spacing="3",
                        align_items="center",
                    ),
                    href="/",
                    underline="none",
                    flex="1",
                ),
                rx.hstack(
                    _nav_link("Overview", "/", "home"),
                    _nav_link("Forensic Lab", "/lab", "scan-search"),
                    _nav_link("Verify PDF", "/verify", "badge-check"),
                    _nav_link("Archive", "/history", "database"),
                    _nav_link("Methodology", "/methodology", "book-open"),
                    class_name="vf-desktop-nav",
                    margin_x="auto",
                    spacing="1",
                ),
                rx.flex(
                    rx.link(
                        rx.button(rx.icon(tag="upload", size=15), "Scan Image", color_scheme="blue", size="2", cursor="pointer"),
                        href="/lab",
                    ),
                    justify="end",
                    flex="1",
                ),
                class_name="vf-nav-row",
                justify="between",
                width="100%",
                align_items="center",
            ),
            rx.hstack(
                _nav_link("Home", "/", "home"),
                _nav_link("Lab", "/lab", "scan-search"),
                _nav_link("Verify", "/verify", "badge-check"),
                _nav_link("Archive", "/history", "database"),
                _nav_link("Guide", "/methodology", "book-open"),
                class_name="vf-mobile-nav",
                wrap="wrap",
                justify="center",
                spacing="1",
                width="100%",
            ),
            width="100%",
            max_width="1320px",
            margin="0 auto",
            padding_x={"base": "0.75rem", "md": "1.5rem"},
            padding_y="0.75rem",
            spacing="2",
        ),
        width="100%",
        background="rgba(255, 255, 255, 0.95)",
        backdrop_filter="blur(12px)",
        border_bottom="1px solid #E2E8F0",
        position="sticky",
        top="0",
        z_index="50",
    )
