"""Main Application Entry Point for VeriForensic AI."""

import reflex as rx
from veriforensic_ai.admin_state import AdminState
from veriforensic_ai.database import init_database
from veriforensic_ai.pages.admin_page import admin_page
from veriforensic_ai.pages.history_page import history_page
from veriforensic_ai.pages.lab_page import lab_page
from veriforensic_ai.pages.landing_page import landing_page
from veriforensic_ai.pages.methodology_page import methodology_page
from veriforensic_ai.pages.verify_page import verify_page
from veriforensic_ai.state import ForensicState

init_database()

app = rx.App(
    theme=rx.theme(
        appearance="light",
        has_background=True,
        radius="medium",
        accent_color="blue",
    ),
    stylesheets=["/responsive.css"],
    head_components=[
        rx.script("document.addEventListener('pointerdown', function(e){ var dz = e.target && e.target.closest && e.target.closest('#forensic_image_dropzone'); if(dz){ var inp = dz.querySelector('input[type=file]'); if(inp){ inp.value = ''; } } }, true);"),
        rx.el.link(rel="icon", type="image/png", href="/veriforensic_azure_logo.png"),
    ],
)

app.add_page(landing_page, route="/", title="VeriForensic AI | Enterprise Digital Media Forensics", on_load=[ForensicState.load_history, AdminState.refresh_admin_data])
app.add_page(lab_page, route="/lab", title="Forensic Verification Lab | VeriForensic AI", on_load=[ForensicState.load_history, AdminState.refresh_admin_data])
app.add_page(verify_page, route="/verify", title="Verify Certificate | VeriForensic AI", on_load=[ForensicState.load_history, AdminState.refresh_admin_data])
app.add_page(history_page, route="/history", title="Audit Archive | VeriForensic AI", on_load=[ForensicState.load_history, AdminState.refresh_admin_data])
app.add_page(history_page, route="/archive", title="Audit Archive | VeriForensic AI", on_load=[ForensicState.load_history, AdminState.refresh_admin_data])
app.add_page(methodology_page, route="/methodology", title="Forensic Methodology | VeriForensic AI", on_load=[ForensicState.load_history, AdminState.refresh_admin_data])
app.add_page(admin_page, route="/admin", title="Admin Console | VeriForensic AI", on_load=[AdminState.refresh_admin_data, ForensicState.load_history])
