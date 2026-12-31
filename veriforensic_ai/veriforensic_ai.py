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
        rx.script("""
            (function(){
                function applyVfLock(){
                    var id = "vf-prod-lock";
                    var css = document.querySelector("link[href*=responsive]");
                    var s = document.getElementById(id) || document.createElement("style");
                    s.id = id;
                    s.textContent = "html,body{max-width:100vw!important;overflow-x:hidden!important}" +
                        ".vf-page-wrap{width:100%!important;max-width:1320px!important;margin-left:auto!important;margin-right:auto!important;padding-left:1.5rem!important;padding-right:1.5rem!important}@media(max-width:767px){.vf-page-wrap{padding-left:0.75rem!important;padding-right:0.75rem!important}}" +
                        ".vf-row-center{display:flex!important;flex-wrap:wrap!important;align-items:center!important;justify-content:center!important;width:100%!important}.vf-hero-center{width:100%!important;display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;text-align:center!important;margin-left:auto!important;margin-right:auto!important}" +
                        "@media(min-width:992px){.vf-nav-row{display:grid!important;grid-template-columns:1fr auto 1fr!important;align-items:center!important;width:100%!important}.vf-nav-row>:first-child{justify-self:start!important}.vf-nav-row>:last-child{justify-self:end!important}.vf-desktop-nav{display:flex!important}.vf-mobile-nav,.vf-mobile-only{display:none!important}}" +
                        "@media(max-width:991px){.vf-nav-row{display:flex!important;justify-content:space-between!important;width:100%!important}.vf-desktop-nav{display:none!important}.vf-mobile-nav{display:flex!important;flex-wrap:wrap!important;justify-content:center!important;width:100%!important}}" +
                        "@media(max-width:767px){.vf-desktop-only{display:none!important}.vf-mobile-only{display:block!important}}" +
                        "#forensic_image_dropzone,.rx-Upload{width:100%!important;display:block!important}#forensic_image_dropzone>div,.rx-Upload>div,[role=presentation]{width:100%!important;display:flex!important;flex-direction:column!important;align-items:center!important;justify-content:center!important;text-align:center!important}";
                    document.head.appendChild(s);
                }
                applyVfLock();
                window.addEventListener("load", applyVfLock);
                setTimeout(applyVfLock, 150);
                setTimeout(applyVfLock, 600);
                new MutationObserver(function(){ if(!document.getElementById("vf-prod-lock")) applyVfLock(); }).observe(document.documentElement, {childList:true, subtree:true});
            })();
        """),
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
