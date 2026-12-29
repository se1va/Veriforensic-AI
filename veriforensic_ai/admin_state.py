"""Admin Control Center, Credential Rotation & Customer Review State."""

from datetime import datetime, timezone
from typing import Dict, List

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

SITE_CONTROL: Dict[str, bool] = {"uploads_enabled": True}

class AdminState(rx.State):
    """State managing customer feedback, password rotation, and /admin controls."""

    is_authenticated: bool = False
    username_input: str = ""
    password_input: str = ""
    show_login_pass: bool = False
    show_rotate_pass: bool = False
    auth_error: str = ""
    admin_notice: str = ""

    # Password Rotation Fields
    current_pass_input: str = ""
    new_pass_input: str = ""
    confirm_pass_input: str = ""
    pass_change_msg: str = ""

    uploads_enabled: bool = True
    total_scans: int = 0
    fake_scans: int = 0
    real_scans: int = 0
    total_reviews: int = 0

    reviewer_name: str = ""
    reviewer_rating: str = "5"
    reviewer_comment: str = ""
    review_status: str = ""

    reviews_list: List[Dict[str, str]] = []
    admin_scans_list: List[Dict[str, str]] = []

    def set_username_input(self, val: str) -> None:
        self.username_input = val

    def toggle_show_login_pass(self) -> None:
        self.show_login_pass = not self.show_login_pass

    def toggle_show_rotate_pass(self) -> None:
        self.show_rotate_pass = not self.show_rotate_pass

    def set_password_input(self, val: str) -> None:
        self.password_input = val

    def set_current_pass_input(self, val: str) -> None:
        self.current_pass_input = val

    def set_new_pass_input(self, val: str) -> None:
        self.new_pass_input = val

    def set_confirm_pass_input(self, val: str) -> None:
        self.confirm_pass_input = val

    def set_reviewer_name(self, val: str) -> None:
        self.reviewer_name = val

    def set_reviewer_rating(self, val: str) -> None:
        self.reviewer_rating = val

    def set_reviewer_comment(self, val: str) -> None:
        self.reviewer_comment = val

    def login_admin(self) -> None:
        client_id = self.router.session.client_token or "admin_client"
        admin = get_or_create_admin_account()
        ok, msg = verify_credentials_constant_time(
            client_id,
            self.username_input,
            self.password_input,
            admin.username,
            admin.password_salt,
            admin.password_hash,
        )
        if ok:
            self.is_authenticated = True
            self.auth_error = ""
            self.password_input = ""
            self.refresh_admin_data()
        else:
            self.auth_error = msg

    def change_admin_password(self) -> None:
        if not self.is_authenticated:
            return
        if len(self.new_pass_input) < 8:
            self.pass_change_msg = "New password must be at least 8 characters long."
            return
        if self.new_pass_input != self.confirm_pass_input:
            self.pass_change_msg = "New password and confirmation do not match."
            return
        admin = get_or_create_admin_account()
        _, check_hash = hash_password(self.current_pass_input, admin.password_salt)
        if check_hash != admin.password_hash:
            self.pass_change_msg = "Current password is incorrect."
            return
        update_admin_password_in_db(self.new_pass_input)
        self.current_pass_input = ""
        self.new_pass_input = ""
        self.confirm_pass_input = ""
        self.pass_change_msg = "Admin password updated securely!"

    def logout_admin(self) -> None:
        self.is_authenticated = False
        self.password_input = ""

    def toggle_uploads_lockdown(self) -> None:
        if not self.is_authenticated:
            return
        SITE_CONTROL["uploads_enabled"] = not SITE_CONTROL["uploads_enabled"]
        self.uploads_enabled = SITE_CONTROL["uploads_enabled"]
        self.admin_notice = "Public uploads ENABLED." if self.uploads_enabled else "EMERGENCY LOCKDOWN: Public uploads PAUSED."

    def purge_old_files_now(self) -> None:
        if not self.is_authenticated:
            return
        removed = cleanup_expired_artifacts(max_age_hours=0)
        self.admin_notice = f"Purged {removed} temporary image/PDF artifact(s) from server disk."

    def delete_customer_review(self, review_id: str) -> None:
        if not self.is_authenticated:
            return
        AdminRepository.delete_review(int(review_id))
        self.refresh_admin_data()

    def delete_forensic_scan(self, scan_id: str) -> None:
        if not self.is_authenticated:
            return
        AdminRepository.delete_scan(scan_id)
        self.refresh_admin_data()

    def submit_public_review(self) -> None:
        clean_name = sanitize_user_text(self.reviewer_name, max_len=50)
        clean_comment = sanitize_user_text(self.reviewer_comment, max_len=350)
        if not clean_name or not clean_comment:
            self.review_status = "Please enter your name and review message."
            return
        try:
            rating_int = min(max(int(self.reviewer_rating), 1), 5)
        except ValueError:
            rating_int = 5
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        AdminRepository.add_review(clean_name, rating_int, clean_comment, ts)
        self.reviewer_name, self.reviewer_comment = "", ""
        self.review_status = "Thank you! Your verified review has been published."
        self.refresh_admin_data()

    def refresh_admin_data(self) -> None:
        self.uploads_enabled = SITE_CONTROL["uploads_enabled"]
        metrics = AdminRepository.get_metrics()
        self.total_scans, self.fake_scans, self.real_scans, self.total_reviews = (
            metrics["total_scans"],
            metrics["fake_scans"],
            metrics["real_scans"],
            metrics["total_reviews"],
        )
        revs = AdminRepository.get_all_reviews(limit=25)
        self.reviews_list = [
            {"id": str(r.id), "name": r.reviewer_name, "stars": "★" * r.rating, "comment": r.comment, "timestamp": r.created_at_utc}
            for r in revs
        ]
        scans = ForensicRepository.get_recent_scans(limit=25)
        self.admin_scans_list = [
            {"scan_id": s.scan_id, "filename": s.original_filename, "verdict": s.verdict, "score": f"{s.overall_fake_score:.1f}%", "timestamp": s.created_at_utc}
            for s in scans
        ]
