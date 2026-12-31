"""Session Audit Archive Page (/history & /archive)."""

import reflex as rx
from veriforensic_ai.components.navbar import navbar
from veriforensic_ai.state import ForensicState

def _scan_card(item: dict) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.badge(item["verdict"], color_scheme="blue", variant="soft", size="1"),
                rx.spacer(),
                rx.text(item["score"], font_size="0.9rem", font_weight="800", color="#0F172A"),
                width="100%",
                align_items="center",
            ),
            rx.text(item["filename"], font_size="0.92rem", font_weight="700", color="#0F172A", truncate=True),
            rx.text(f"Scan ID: {item['scan_id']}  •  {item['timestamp']}", font_size="0.74rem", color="#64748B"),
            rx.text(f"SHA-256: {item['sha256']}", font_size="0.7rem", font_family="monospace", color="#64748B", word_break="break-all"),
            rx.button(
                rx.icon(tag="external-link", size=14),
                "Open Full Dossier in Lab",
                on_click=lambda: ForensicState.load_saved_scan_and_open_lab(item["scan_id"]),
                variant="soft",
                color_scheme="blue",
                size="1",
                width="100%",
                cursor="pointer",
            ),
            spacing="2",
            align_items="start",
            width="100%",
        ),
        padding="1rem",
        border_radius="14px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        box_shadow="0 2px 10px rgba(15, 23, 42, 0.03)",
        width="100%",
    )

def history_page() -> rx.Component:
    """Render clean centered session archive with full-width search bar."""
    return rx.box(
        navbar(),
        rx.el.div(
            rx.vstack(
                rx.vstack(
                    rx.badge("SESSION AUDIT ARCHIVE", color_scheme="blue", variant="soft"),
                    rx.text("Forensic Audit Archive", font_size="1.6rem", font_weight="800", color="#0F172A"),
                    rx.text("Search your session examinations by filename, Audit ID, or SHA-256 hash.", font_size="0.88rem", color="#64748B"),
                    spacing="2",
                    class_name="vf-hero-center",
                    align_items="center",
                    text_align="center",
                    width="100%",
                ),
                rx.box(
                    rx.input(placeholder="Search by filename, Audit ID, or SHA-256...", value=ForensicState.search_query, on_change=ForensicState.set_search_query, size="3", width="100%"),
                    width="100%",
                    max_width="680px",
                ),
                rx.cond(
                    ForensicState.filtered_scans.length() > 0,
                    rx.grid(rx.foreach(ForensicState.filtered_scans, _scan_card), columns=rx.breakpoints(initial="1", sm="2", lg="3"), spacing="4", width="100%"),
                    rx.center(
                        rx.vstack(
                            rx.text("No matching forensic records found in this session.", font_weight="600", color="#475569"),
                            rx.link(rx.button("Run Your First Scan", color_scheme="blue", size="2", cursor="pointer"), href="/lab"),
                            spacing="3",
                            align_items="center",
                        ),
                        padding="2.5rem",
                        border_radius="16px",
                        background="#FFFFFF",
                        border="1px solid #E2E8F0",
                        width="100%",
                    ),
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
