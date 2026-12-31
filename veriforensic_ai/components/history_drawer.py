"""
Database Audit History Panel Component for VeriForensic AI.
"""

import reflex as rx

from veriforensic_ai.state import ForensicState


def history_panel() -> rx.Component:
    """Render recent forensic audits stored in the SQLite/PostgreSQL database."""
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.icon(tag="database", size=18, color="#38bdf8"),
                rx.text(
                    "Recent Forensic Audit Log",
                    font_size="1.0rem",
                    font_weight="700",
                    color="#f8fafc",
                ),
                rx.spacer(),
                rx.badge(
                    "Persistent DB Storage",
                    variant="soft",
                    color_scheme="blue",
                    size="1",
                ),
                width="100%",
                align_items="center",
            ),
            rx.cond(
                ForensicState.recent_scans.length() > 0,
                rx.grid(
                    rx.foreach(
                        ForensicState.recent_scans,
                        lambda item: rx.box(
                            rx.vstack(
                                rx.hstack(
                                    rx.text(
                                        item["filename"],
                                        font_size="0.82rem",
                                        font_weight="600",
                                        color="#f1f5f9",
                                        truncate=True,
                                    ),
                                    rx.spacer(),
                                    rx.badge(
                                        item["score"],
                                        color_scheme="cyan",
                                        variant="soft",
                                        size="1",
                                    ),
                                    width="100%",
                                ),
                                rx.text(
                                    item["verdict"],
                                    font_size="0.72rem",
                                    font_weight="600",
                                    color="#38bdf8",
                                ),
                                rx.text(
                                    item["timestamp"],
                                    font_size="0.68rem",
                                    color="#64748b",
                                ),
                                spacing="1",
                                align_items="start",
                            ),
                            on_click=lambda: ForensicState.load_saved_scan(item["scan_id"]),
                            padding="0.75rem",
                            border_radius="10px",
                            background="rgba(2, 6, 23, 0.6)",
                            border="1px solid rgba(148, 163, 184, 0.14)",
                            _hover={
                                "border_color": "#38bdf8",
                                "background": "rgba(30, 41, 59, 0.8)",
                            },
                            cursor="pointer",
                        ),
                    ),
                    columns=rx.breakpoints(initial="1", sm="2", md="3", lg="4"),
                    spacing="3",
                    width="100%",
                ),
                rx.text(
                    "No forensic scans recorded yet. Upload an image above to generate your first audit report.",
                    font_size="0.82rem",
                    color="#64748b",
                ),
            ),
            spacing="3",
            width="100%",
        ),
        padding="1.25rem",
        border_radius="16px",
        background="rgba(15, 23, 42, 0.7)",
        border="1px solid rgba(148, 163, 184, 0.15)",
        width="100%",
    )
