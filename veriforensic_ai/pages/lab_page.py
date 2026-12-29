"""Interactive Forensic Verification Lab Page (/lab) for VeriForensic AI."""

import reflex as rx
from veriforensic_ai.components.evidence_tabs import evidence_tabs
from veriforensic_ai.components.metadata_table import metadata_table
from veriforensic_ai.components.navbar import navbar
from veriforensic_ai.components.upload_zone import upload_zone
from veriforensic_ai.components.verdict_banner import verdict_banner
from veriforensic_ai.state import ForensicState


def lab_page() -> rx.Component:
    """Render the active 6-layer forensic analysis workspace."""
    return rx.box(
        navbar(),
        rx.vstack(
            rx.hstack(
                rx.vstack(
                    rx.text("Forensic Verification Lab", font_size="1.45rem", font_weight="800", color="#0F172A"),
                    rx.text("Upload an image to execute all 6 forensic engines and generate an official court PDF report.", font_size="0.88rem", color="#64748B"),
                    spacing="1",
                    align_items="start",
                ),
                rx.spacer(),
                rx.link(
                    rx.button(rx.icon(tag="database", size=15), "View Audit Archive", variant="soft", color_scheme="blue", size="2", cursor="pointer"),
                    href="/history",
                ),
                width="100%",
                align_items="center",
            ),
            upload_zone(),
            rx.cond(
                ForensicState.has_report,
                rx.vstack(
                    verdict_banner(),
                    evidence_tabs(),
                    metadata_table(),
                    spacing="6",
                    width="100%",
                ),
            ),
            width="100%",
            max_width="1320px",
            margin="0 auto",
            padding_x="6",
            padding_y="6",
            spacing="6",
        ),
        min_height="100vh",
        background="#F8FAFC",
    )
