"""Light SaaS EXIF Hardware Telemetry & Header Table Component."""

import reflex as rx
from veriforensic_ai.state import ForensicState


def _telemetry_pill(label: str, value_var: rx.Var) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.text(label, font_size="0.68rem", font_weight="700", text_transform="uppercase", letter_spacing="0.06em", color="#64748B"),
            rx.text(value_var, font_size="0.86rem", font_weight="700", color="#0F172A"),
            spacing="1",
            align_items="start",
        ),
        padding="0.75rem",
        border_radius="10px",
        background="#F8FAFC",
        border="1px solid #E2E8F0",
        width="100%",
    )


def metadata_table() -> rx.Component:
    """Render light SaaS camera hardware pills and raw EXIF/XMP table."""
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.icon(tag="file-search", size=18, color="#2563EB"),
                rx.text("EXIF Hardware Telemetry & Software Provenance", font_size="1.05rem", font_weight="800", color="#0F172A"),
                spacing="2",
                align_items="center",
            ),
            rx.grid(
                _telemetry_pill("Camera Make", ForensicState.camera_make),
                _telemetry_pill("Camera Model", ForensicState.camera_model),
                _telemetry_pill("Software / Generator", ForensicState.software_tag),
                _telemetry_pill("Capture Timestamp", ForensicState.capture_timestamp),
                _telemetry_pill("Resolution", ForensicState.image_dimensions),
                _telemetry_pill("Color Space", ForensicState.color_space),
                columns=rx.breakpoints(initial="2", md="3", lg="6"),
                spacing="3",
                width="100%",
            ),
            rx.vstack(
                rx.foreach(
                    ForensicState.meta_findings,
                    lambda flag: rx.callout(flag, icon="info", color_scheme="blue", variant="soft", size="1", width="100%"),
                ),
                spacing="2",
                width="100%",
            ),
            rx.cond(
                ForensicState.raw_exif_rows.length() > 0,
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            rx.table.column_header_cell("Header Tag"),
                            rx.table.column_header_cell("Extracted Value"),
                        ),
                    ),
                    rx.table.body(
                        rx.foreach(
                            ForensicState.raw_exif_rows,
                            lambda row: rx.table.row(
                                rx.table.cell(rx.text(row[0], font_family="monospace", font_size="0.78rem", color="#475569")),
                                rx.table.cell(rx.text(row[1], font_size="0.8rem", color="#0F172A")),
                            ),
                        ),
                    ),
                    variant="surface",
                    size="1",
                    width="100%",
                ),
            ),
            spacing="4",
            width="100%",
        ),
        padding="1.5rem",
        border_radius="16px",
        background="#FFFFFF",
        border="1px solid #E2E8F0",
        box_shadow="0 4px 20px rgba(15, 23, 42, 0.04)",
        width="100%",
    )
