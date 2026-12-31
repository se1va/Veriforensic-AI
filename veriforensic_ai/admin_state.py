"""Executive SaaS Command & Control State for VeriForensic AI (/admin)."""

import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict, List

import reflex as rx

from veriforensic_ai.admin_security import (
    hash_password,
    sanitize_user_text,
    verify_credentials_constant_time,
)
from veriforensic_ai.database import (
    AdminRepository,
    ForensicRepository,
    get_or_create_admin_account,
    update_admin_password_in_db,
)
from veriforensic_ai.security import cleanup_expired_artifacts

SITE_CONTROL: Dict[str, Any] = {
    "maintenance_mode": False,
    "uploads_enabled": True,
    "review_gate_enabled": True,
    "announcement_banner": "",
    "max_upload_mb": 30,
    "max_batch_files": 10,
    "rate_limit_per_min": 8,
    "fake_threshold_pct": 55,
}

class AdminState(rx.State):
    sample_status_msg: str = ""

    async def upload_custom_sample(self, slot: str, files: List[rx.UploadFile]):
        if not self.is_authenticated or not files or slot not in ("real", "ai", "edited"):
            return
        import os, io
        from PIL import Image
        os.makedirs(os.path.join("assets", "custom_samples"), exist_ok=True)
        raw = await files[0].read()
        with Image.open(io.BytesIO(raw)) as im:
            im = im.convert("RGB")
            im.thumbnail((1280, 1280))
            out_path = os.path.join("assets", "custom_samples", f"sample_{slot}.jpg")
            im.save(out_path, format="JPEG", quality=92)
        labels = {"real": "Sample Real Photo", "ai": "Sample AI Image", "edited": "Sample Edited Receipt"}
        self.sample_status_msg = f"Updated {labels.get(slot, slot)} successfully!"

    def reset_custom_sample(self, slot: str):
        if not self.is_authenticated or slot not in ("real", "ai", "edited"):
            return
        import os
        p = os.path.join("assets", "custom_samples", f"sample_{slot}.jpg")
        if os.path.exists(p):
            os.remove(p)
        labels = {"real": "Sample Real Photo", "ai": "Sample AI Image", "edited": "Sample Edited Receipt"}
        self.sample_status_msg = f"Reset {labels.get(slot, slot)} to built-in generator."

    """State managing privileged /admin controls, thresholds, banners, and reviews."""

    is_authenticated: bool = False
    username_input: str = ""
    password_input: str = ""
    show_login_pass: bool = False
    show_rotate_pass: bool = False
    auth_error: str = ""
    admin_notice: str = ""

    current_pass_input: str = ""
    new_pass_input: str = ""
    confirm_pass_input: str = ""
    pass_change_msg: str = ""

    maintenance_mode: bool = False
    uploads_enabled: bool = True
    review_gate_enabled: bool = True
    announcement_input: str = ""
    active_announcement: str = ""
    max_upload_mb_str: str = "30"
    max_batch_files_str: str = "10"
    rate_limit_str: str = "8"
    fake_threshold_str: str = "55"

    total_scans: int = 0
    fake_scans: int = 0
    real_scans: int = 0
    total_reviews: int = 0

    reviewer_name: str = ""
    reviewer_rating: str = "5"
    reviewer_comment: str = ""
    review_status: str = ""

    reviews_list: List[Dict[str, str]] = []
    reply_inputs: Dict[str, str] = {}
    admin_scans_list: List[Dict[str, str]] = []

    def set_username_input(self, val: str) -> None: self.username_input = val
    def set_password_input(self, val: str) -> None: self.password_input = val
    def toggle_show_login_pass(self) -> None: self.show_login_pass = not self.show_login_pass
    def toggle_show_rotate_pass(self) -> None: self.show_rotate_pass = not self.show_rotate_pass
    def set_current_pass_input(self, val: str) -> None: self.current_pass_input = val
    def set_new_pass_input(self, val: str) -> None: self.new_pass_input = val
    def set_confirm_pass_input(self, val: str) -> None: self.confirm_pass_input = val
    def set_announcement_input(self, val: str) -> None: self.announcement_input = val
    def set_max_upload_mb_str(self, val: str) -> None: self.max_upload_mb_str = val
    def set_max_batch_files_str(self, val: str) -> None: self.max_batch_files_str = val
    def set_rate_limit_str(self, val: str) -> None: self.rate_limit_str = val
    def set_fake_threshold_str(self, val: str) -> None: self.fake_threshold_str = val
    def set_reviewer_name(self, val: str) -> None: self.reviewer_name = val
    def set_reviewer_rating(self, val: str) -> None: self.reviewer_rating = val
    def set_reviewer_comment(self, val: str) -> None: self.reviewer_comment = val

    def login_admin(self) -> None:
        client_id = self.router.session.client_token or "admin_client"
        admin = get_or_create_admin_account()
        ok, msg = verify_credentials_constant_time(
            client_id, self.username_input, self.password_input,
            admin.username, admin.password_salt, admin.password_hash,
        )
        if ok:
            self.is_authenticated, self.auth_error, self.password_input = True, "", ""
            self.refresh_admin_data()
        else:
            self.auth_error = msg

    def logout_admin(self) -> None:
        self.is_authenticated, self.password_input = False, ""
        self.refresh_admin_data()

    def toggle_maintenance_mode(self) -> None:
        if not self.is_authenticated: return
        SITE_CONTROL["maintenance_mode"] = not SITE_CONTROL["maintenance_mode"]
        self.maintenance_mode = SITE_CONTROL["maintenance_mode"]
        self.admin_notice = "MAINTENANCE MODE ACTIVE." if self.maintenance_mode else "SITE LIVE."

    def toggle_uploads_lockdown(self) -> None:
        if not self.is_authenticated: return
        target_state = not self.uploads_enabled
        SITE_CONTROL["uploads_enabled"] = target_state
        if target_state:
            SITE_CONTROL["groq_paused"] = False
        self.uploads_enabled = target_state
        self.admin_notice = "Uploads ENABLED — Scanning Live." if target_state else "Uploads PAUSED."

    def toggle_review_gate(self) -> None:
        if not self.is_authenticated: return
        SITE_CONTROL["review_gate_enabled"] = not SITE_CONTROL["review_gate_enabled"]
        self.review_gate_enabled = SITE_CONTROL["review_gate_enabled"]
        self.admin_notice = "Review Gate ENABLED." if self.review_gate_enabled else "Review Gate DISABLED."

    def publish_announcement(self) -> None:
        if not self.is_authenticated: return
        clean = sanitize_user_text(self.announcement_input, max_len=160)
        SITE_CONTROL["announcement_banner"] = clean
        self.active_announcement = clean
        self.admin_notice = "Live banner updated!" if clean else "Live banner cleared."

    def clear_announcement(self) -> None:
        if not self.is_authenticated: return
        SITE_CONTROL["announcement_banner"] = ""
        self.announcement_input, self.active_announcement = "", ""
        self.admin_notice = "Live banner removed."

    def apply_system_tuning(self) -> None:
        if not self.is_authenticated: return
        SITE_CONTROL["max_upload_mb"] = int(self.max_upload_mb_str)
        SITE_CONTROL["max_batch_files"] = int(self.max_batch_files_str)
        SITE_CONTROL["rate_limit_per_min"] = int(self.rate_limit_str)
        SITE_CONTROL["fake_threshold_pct"] = int(self.fake_threshold_str)
        self.admin_notice = f"Applied: {self.max_upload_mb_str}MB | {self.rate_limit_str}/min | Threshold {self.fake_threshold_str}%."

    def purge_old_files_now(self) -> None:
        if not self.is_authenticated: return
        removed = cleanup_expired_artifacts(max_age_hours=0)
        self.admin_notice = f"Purged {removed} temp file(s)."

    def clear_all_scan_history(self) -> None:
        if not self.is_authenticated: return
        for s in ForensicRepository.get_recent_scans(limit=500):
            AdminRepository.delete_scan(s.scan_id)
        self.refresh_admin_data()
        self.admin_notice = "All scan records cleared."

    def export_scans_csv(self):
        if not self.is_authenticated: return
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Scan ID", "Filename", "Verdict", "Fake Risk %", "SHA-256", "Timestamp UTC"])
        for s in ForensicRepository.get_recent_scans(limit=500):
            writer.writerow([s.scan_id, s.original_filename, s.verdict, s.overall_fake_score, s.sha256_hash, s.created_at_utc])
        return rx.download(data=buf.getvalue(), filename="veriforensic_audit_ledger.csv")

    def change_admin_password(self) -> None:
        if not self.is_authenticated: return
        if len(self.new_pass_input) < 8:
            self.pass_change_msg = "Min 8 characters required."
            return
        if self.new_pass_input != self.confirm_pass_input:
            self.pass_change_msg = "Passwords do not match."
            return
        admin = get_or_create_admin_account()
        _, check_hash = hash_password(self.current_pass_input, admin.password_salt)
        if check_hash != admin.password_hash:
            self.pass_change_msg = "Current password incorrect."
            return
        update_admin_password_in_db(self.new_pass_input)
        self.current_pass_input, self.new_pass_input, self.confirm_pass_input = "", "", ""
        self.pass_change_msg = "Password updated!"

    def set_reply_input(self, review_id: str, val: str) -> None:
        updated = dict(self.reply_inputs)
        updated[review_id] = val
        self.reply_inputs = updated

    def submit_review_reply(self, review_id: str) -> None:
        if not self.is_authenticated:
            return
        raw_reply = self.reply_inputs.get(review_id, "")
        clean_reply = sanitize_user_text(raw_reply, max_len=350)
        AdminRepository.reply_review(int(review_id), clean_reply)
        updated = dict(self.reply_inputs)
        updated[review_id] = ""
        self.reply_inputs = updated
        self.admin_notice = "Admin reply published!" if clean_reply else "Admin reply cleared."
        self.refresh_admin_data()

    def delete_customer_review(self, review_id: str) -> None:
        if not self.is_authenticated: return
        AdminRepository.delete_review(int(review_id))
        self.refresh_admin_data()

    def delete_forensic_scan(self, scan_id: str) -> None:
        if not self.is_authenticated: return
        AdminRepository.delete_scan(scan_id)
        self.refresh_admin_data()

    def submit_public_review(self) -> None:
        clean_name = sanitize_user_text(self.reviewer_name, max_len=50)
        clean_comment = sanitize_user_text(self.reviewer_comment, max_len=350)
        if not clean_name or not clean_comment:
            self.review_status = "Please enter name and review."
            return
        try: rating_int = min(max(int(self.reviewer_rating), 1), 5)
        except ValueError: rating_int = 5
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        AdminRepository.add_review(clean_name, rating_int, clean_comment, ts)
        self.reviewer_name, self.reviewer_comment = "", ""
        self.review_status = "Thank you! Review published."
        self.refresh_admin_data()

    def refresh_admin_data(self) -> None:
        self.maintenance_mode = SITE_CONTROL["maintenance_mode"]
        self.uploads_enabled = SITE_CONTROL["uploads_enabled"]
        self.review_gate_enabled = SITE_CONTROL["review_gate_enabled"]
        self.active_announcement = SITE_CONTROL["announcement_banner"]
        self.max_upload_mb_str = str(SITE_CONTROL["max_upload_mb"])
        self.max_batch_files_str = str(SITE_CONTROL.get("max_batch_files", 10))
        self.rate_limit_str = str(SITE_CONTROL["rate_limit_per_min"])
        self.fake_threshold_str = str(SITE_CONTROL["fake_threshold_pct"])
        reviews = AdminRepository.get_all_reviews(limit=25)
        self.reviews_list = [{"id": str(r.id), "name": r.reviewer_name, "stars": "★" * r.rating, "comment": r.comment, "timestamp": r.created_at_utc, "admin_reply": r.admin_reply or ""} for r in reviews]
        if not self.is_authenticated:
            self.admin_scans_list, self.total_scans, self.fake_scans, self.real_scans, self.total_reviews = [], 0, 0, 0, 0
            return
        m = AdminRepository.get_metrics()
        self.total_scans, self.fake_scans, self.real_scans, self.total_reviews = m["total_scans"], m["fake_scans"], m["real_scans"], m["total_reviews"]
        self.admin_scans_list = [{"scan_id": s.scan_id, "filename": s.original_filename, "verdict": s.verdict, "score": f"{s.overall_fake_score:.1f}%", "timestamp": s.created_at_utc} for s in ForensicRepository.get_recent_scans(limit=25)]
