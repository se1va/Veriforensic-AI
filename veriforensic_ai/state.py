import re as _re

def _block_spam_and_html(text: str, max_len: int = 280) -> str:
    cleaned = _re.sub(r"<[^>]*?>", "", str(text or ""))
    cleaned = _re.sub(r"(https?://|www\.|[a-zA-Z0-9-]+\.(com|net|org|io|xyz|top|click|site|online|shop|vip))\S*", "[link removed]", cleaned, flags=_re.IGNORECASE)
    return cleaned.strip()[:max_len]

import os
"""Reactive Application State & Concurrency Controller for VeriForensic AI."""

import asyncio
import uuid
from pathlib import Path
from typing import Dict, List, Tuple

import reflex as rx

from datetime import datetime, timezone
from veriforensic_ai.admin_security import sanitize_user_text
from veriforensic_ai.admin_state import SITE_CONTROL
from veriforensic_ai.database import AdminRepository
from veriforensic_ai.config import SETTINGS
from veriforensic_ai.database import ForensicRepository
from veriforensic_ai.orchestrator import run_full_forensic_audit
from veriforensic_ai.report_pdf import generate_batch_court_pdf_report, generate_court_pdf_report
from veriforensic_ai.schemas import ForensicReport, VerdictCategory
from veriforensic_ai.samples import generate_sample_evidence
from veriforensic_ai.security import check_rate_limit, cleanup_expired_artifacts, sanitize_filename, validate_image_binary

_STAGED_UPLOADS: Dict[str, Tuple[bytes, str]] = {}
_AUDIT_SLOT = asyncio.Semaphore(1)
_MAX_BATCH_BYTES = 40 * 1024 * 1024

def _row(r) -> Dict[str, str]:
    return {"scan_id": r.scan_id, "filename": r.original_filename, "sha256": r.sha256_hash, "verdict": r.verdict,
            "score": f"{r.overall_fake_score:.1f}%", "timestamp": r.created_at_utc}

class ForensicState(rx.State):
    """Central reactive state driving the multi-page VeriForensic AI SaaS platform."""

    is_analyzing: bool = False
    progress_message: str = ""
    error_message: str = ""
    has_report: bool = False
    completed_scans_count: int = 0
    has_submitted_review: bool = False
    show_review_gate: bool = False
    gate_reviewer_name: str = ""
    gate_reviewer_rating: str = "5"
    gate_reviewer_comment: str = ""
    gate_error: str = ""
    pending_upload_key: str = ""
    upload_generation: int = 0
    active_evidence_tab: str = "original"
    auto_cycle_tabs: bool = True
    search_query: str = ""
    _cycle_id: int = 0
    _my_scans: List[str] = []
    verified_certificate_matches: List[Dict[str, str]] = []
    verify_query: str = ""

    scan_id: str = ""
    original_filename: str = ""
    sha256_hash: str = ""
    file_size_kb: float = 0.0
    created_at_utc: str = ""
    verdict_label: str = ""
    verdict_tone: str = "blue"
    overall_fake_score: float = 0.0
    executive_summary: str = ""
    total_processing_ms: float = 0.0
    pdf_report_web_path: str = ""
    original_web_path: str = ""
    marked_web_path: str = ""
    gradcam_web_path: str = ""
    ela_web_path: str = ""
    fft_web_path: str = ""
    noise_web_path: str = ""

    ai_score: float = 0.0
    ai_summary: str = ""
    ai_findings: List[str] = []
    brain1_score: float = 0.0
    brain1_detail: str = ""
    brain2_score: float = 0.0
    brain2_detail: str = ""
    brain3_score: float = 0.0
    brain3_detail: str = ""
    gemini_verifier_active: bool = False
    gemini_verifier_status: str = ""
    gemini_verifier_score: float = 0.0
    gemini_verifier_report: str = ""
    gemini_verifier_clues: List[str] = []

    gradcam_summary: str = ""
    gradcam_findings: List[str] = []
    ela_score: float = 0.0
    ela_summary: str = ""
    ela_findings: List[str] = []
    fft_score: float = 0.0
    fft_summary: str = ""
    fft_findings: List[str] = []
    noise_score: float = 0.0
    noise_summary: str = ""
    noise_findings: List[str] = []
    meta_score: float = 0.0
    meta_summary: str = ""
    meta_findings: List[str] = []

    camera_make: str = ""
    camera_model: str = ""
    software_tag: str = ""
    capture_timestamp: str = ""
    image_dimensions: str = ""
    color_space: str = ""
    raw_exif_rows: List[List[str]] = []
    recent_scans: List[Dict[str, str]] = []

    @rx.var
    def active_evidence_image(self) -> str:
        mapping = {"marked": self.marked_web_path, "original": self.original_web_path, "gradcam": self.gradcam_web_path, "ela": self.ela_web_path, "fft": self.fft_web_path, "noise": self.noise_web_path}
        return mapping.get(self.active_evidence_tab, self.original_web_path)

    @rx.var
    def active_evidence_caption(self) -> str:
        captions = {
            "marked": "Tamper Localization Overlay: Red bounding boxes mark exact coordinates where manipulation or AI synthesis was detected.",
            "original": "Unmodified reference image normalized for forensic inspection.",
            "gradcam": "Edge/texture saliency: warm regions have more detail. It does not show what the AI detectors reacted to.",
            "ela": "Error Level Analysis (ELA): Bright neon contours reveal localized JPEG compression mismatches.",
            "fft": "2D FFT Frequency Spectrum: Radial energy distribution; sharp spikes indicate neural upsampling grids.",
            "noise": "Sensor Noise Residual: High-pass micro-grain map testing physical camera sensor consistency.",
        }
        return captions.get(self.active_evidence_tab, "")

    @rx.var
    def filtered_scans(self) -> List[Dict[str, str]]:
        q = self.search_query.strip().lower()
        if not q:
            return self.recent_scans
        return [i for i in self.recent_scans if q in i["filename"].lower() or q in i["scan_id"].lower() or q in i["sha256"].lower()]

    def set_gate_name(self, val: str) -> None:
        self.gate_reviewer_name = val

    def set_gate_rating(self, val: str) -> None:
        self.gate_reviewer_rating = val

    def set_gate_comment(self, val: str) -> None:
        self.gate_reviewer_comment = val

    def submit_gate_review(self) -> None:
        clean_name = sanitize_user_text(self.gate_reviewer_name, max_len=50)
        clean_comment = sanitize_user_text(self.gate_reviewer_comment, max_len=350)
        if not clean_name or not clean_comment:
            self.gate_error = "Please enter your name and a quick review to unlock unlimited scans."
            return
        try:
            stars = min(max(int(self.gate_reviewer_rating), 1), 5)
        except ValueError:
            stars = 5
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        AdminRepository.add_review(clean_name, stars, clean_comment, ts)
        self.has_submitted_review = True
        self.show_review_gate = False
        self.gate_error = ""
        self.upload_generation += 1
        return rx.clear_selected_files("forensic_image_dropzone")

    def set_search_query(self, val: str) -> None:
        self.search_query = val

    def set_verify_query(self, val: str) -> None:
        self.verify_query = val
        self.verified_certificate_matches = [_row(r) for r in ForensicRepository.find_exact(val.strip().lower())]

    def select_evidence_tab_manual(self, tab_key: str) -> None:
        self.active_evidence_tab = tab_key
        self.auto_cycle_tabs = False

    def toggle_auto_cycle_tabs(self):
        self.auto_cycle_tabs = not self.auto_cycle_tabs
        if self.auto_cycle_tabs:
            return ForensicState.auto_cycle_evidence_loop

    @rx.event(background=True)
    async def auto_cycle_evidence_loop(self) -> None:
        import asyncio
        async with self:
            self._cycle_id += 1
            mine = self._cycle_id
        seq = ["original", "gradcam", "ela", "fft", "noise"]
        while True:
            await asyncio.sleep(2.8)
            async with self:
                if mine != self._cycle_id or not self.has_report or not self.auto_cycle_tabs:
                    break
                cur = self.active_evidence_tab if self.active_evidence_tab in seq else "original"
                nxt = seq[(seq.index(cur) + 1) % len(seq)]
                self.active_evidence_tab = nxt

    def set_evidence_tab(self, tab_key: str) -> None:
        self.active_evidence_tab = tab_key


    def download_current_pdf(self):
        if not self.pdf_report_web_path:
            return
        fname = os.path.basename(self.pdf_report_web_path)
        fpath = SETTINGS.OUTPUT_DIR / fname
        if not fpath.exists():
            report = ForensicRepository.get_report_by_scan_id(self.scan_id)
            if report:
                generate_court_pdf_report(report)
                fpath = SETTINGS.OUTPUT_DIR / f"VeriForensic_Dossier_{report.scan_id}.pdf"
                fname = fpath.name
        if fpath.exists():
            return rx.download(data=fpath.read_bytes(), filename=fname)

    def load_history(self) -> None:
        self.recent_scans = [_row(r) for r in ForensicRepository.get_by_ids(self._my_scans)]

    def load_saved_scan_and_open_lab(self, target_scan_id: str):
        report = ForensicRepository.get_report_by_scan_id(target_scan_id)
        if report:
            self._apply_report_to_state(report)
            self.error_message = ""
            return rx.redirect("/lab")

    def _apply_report_to_state(self, report: ForensicReport) -> None:
        self.scan_id, self.original_filename, self.sha256_hash = report.scan_id, report.original_filename, report.sha256_hash
        self.file_size_kb, self.created_at_utc, self.verdict_label = report.file_size_kb, report.created_at_utc, report.verdict.value
        self.overall_fake_score, self.executive_summary, self.total_processing_ms = report.overall_fake_score, report.executive_summary, report.total_processing_ms
        self.pdf_report_web_path = f"/{SETTINGS.UPLOAD_SUBDIR}/VeriForensic_Dossier_{report.scan_id}.pdf"
        self.verdict_tone = "red" if report.verdict == VerdictCategory.SYNTHETIC else ("green" if report.verdict == VerdictCategory.AUTHENTIC else "amber")
        self.original_web_path, self.marked_web_path = report.original_web_path, (report.marked_web_path or report.original_web_path)
        self.gradcam_web_path, self.ela_web_path, self.fft_web_path, self.noise_web_path = report.gradcam_web_path, report.ela_web_path, report.fft_web_path, report.noise_web_path
        if report.ai_result:
            self.ai_score, self.ai_summary, self.ai_findings = report.ai_result.fake_probability, report.ai_result.summary, report.ai_result.findings
            sc, dt = report.ai_result.sub_scores or {}, report.ai_result.sub_details or {}
            import json as _json
            raw_sc = report.ai_result.sub_scores if report.ai_result else {}
            if isinstance(raw_sc, str):
                try:
                    raw_sc = _json.loads(raw_sc)
                except Exception:
                    raw_sc = {}
            sc_d = raw_sc if isinstance(raw_sc, dict) else {}
            raw_dt = report.ai_result.sub_details if report.ai_result else {}
            if isinstance(raw_dt, str):
                try:
                    raw_dt = _json.loads(raw_dt)
                except Exception:
                    raw_dt = {}
            dt_d = raw_dt if isinstance(raw_dt, dict) else {}
            def _b_val(k: str) -> float:
                v = sc_d.get(k) if sc_d.get(k) not in (None, 0, 0.0, "") else dt_d.get(k, 0.0)
                try:
                    return round(float(v), 2)
                except Exception:
                    return 0.0
            self.brain1_score, self.brain1_detail = _b_val("brain1"), "Not scored: detector unavailable" if "brain1" not in sc_d else "Swin-384 High-Resolution Optical Structure Audit"
            self.brain2_score, self.brain2_detail = _b_val("brain2"), "Not scored: detector unavailable" if "brain2" not in sc_d else "SMOGY Photorealistic Synthesis & Lighting Audit" 
            ai_sum = (report.ai_result.summary if report.ai_result else "") or ""
            gem_findings = [f for f in (report.ai_result.findings if report.ai_result else []) if f[:2] in ("1.", "2.", "3.", "4.", "5.") or "Check:" in f or "Conclusion:" in f]
            if "Groq Vision Audit:" in ai_sum:
                parts = ai_sum.split("Groq Vision Audit:", 1)
                self.gemini_verifier_active = True
                self.gemini_verifier_report = parts[1].strip()
                self.gemini_verifier_status = "SECOND OPINION: GROQ VISION"
                self.gemini_verifier_clues = gem_findings[:5]
            else:
                self.gemini_verifier_active = False
                self.gemini_verifier_report = ""
                self.gemini_verifier_clues = []
            self.brain3_score, self.brain3_detail = _b_val("brain3"), "Not scored: detector unavailable" if "brain3" not in sc_d else "SigLIP Generative Diffusion & Watermark Audit"
        if report.gradcam_result:
            self.gradcam_summary = report.gradcam_result.summary
            gc_items = list(report.gradcam_result.findings or [])
            if not gc_items:
                gc_items = [
                    "Warm red/yellow zones highlight high-gradient edges and facial boundaries.",
                    "Cool blue/green zones indicate uniform optical consistency across background areas.",
                ]
            self.gradcam_findings = gc_items
        if report.ela_result:
            self.ela_score, self.ela_summary = report.ela_result.fake_probability, report.ela_result.summary
            e_list = list(report.ela_result.findings or [])
            ela_note = (
                f"ELA Interpretation ({report.ela_result.fake_probability:.1f}% risk): Localized high-error patches indicate secondary re-compression or edited regions."
                if report.ela_result.fake_probability >= 55.0 else
                f"ELA Interpretation ({report.ela_result.fake_probability:.1f}% risk): Uniform compression residual across the frame no splice boundary was detected, which does not rule out editing."
            )
            if ela_note not in e_list:
                e_list.append(ela_note)
            self.ela_findings = e_list
        if report.fft_result:
            self.fft_score, self.fft_summary = report.fft_result.fake_probability, report.fft_result.summary
            f_list = list(report.fft_result.findings or [])
            fft_note = (
                f"Spectral Interpretation ({report.fft_result.fake_probability:.1f}% risk): Periodic frequency spikes detected, characteristic of GAN/diffusion upsampling grids."
                if report.fft_result.fake_probability >= 55.0 else
                f"Spectral Interpretation ({report.fft_result.fake_probability:.1f}% risk): Smooth radial frequency falloff matches natural optical lens diffraction without synthetic grid artifacts."
            )
            if fft_note not in f_list:
                f_list.append(fft_note)
            self.fft_findings = f_list
        if report.noise_result:
            self.noise_score, self.noise_summary = report.noise_result.fake_probability, report.noise_result.summary
            n_list = list(report.noise_result.findings or [])
            grain_note = (
                f"PRNU Sensor Verdict ({report.noise_result.fake_probability:.1f}% anomaly): Natural camera sensor grain is absent or overly smoothed — typical of AI generation or beauty filters."
                if report.noise_result.fake_probability >= 60.0 else
                f"PRNU Sensor Verdict ({report.noise_result.fake_probability:.1f}% anomaly): No strong noise discontinuity detected."
            )
            if grain_note not in n_list:
                n_list.append(grain_note)
            self.noise_findings = n_list
        if report.metadata_result:
            self.meta_score, self.meta_summary, self.meta_findings = report.metadata_result.fake_probability, report.metadata_result.summary, report.metadata_result.findings
        if report.metadata_details:
            md = report.metadata_details
            self.camera_make, self.camera_model, self.software_tag = md.camera_make, md.camera_model, md.software_tag
            self.capture_timestamp, self.image_dimensions, self.color_space = md.capture_timestamp, md.image_dimensions, md.color_space
            self.raw_exif_rows = [[k, v] for k, v in md.raw_tags.items() if k.lower() not in ("imageinfo:exif", "imageinfo:icc_profile", "imageinfo:xmp") and not str(v).startswith(("b'", "b\""))]
        self.has_report, self.active_evidence_tab = True, "original"

    def run_sample_demo(self, sample_type: str):
        if self.is_analyzing:
            return
        if not SITE_CONTROL.get("uploads_enabled", True):
            self.error_message = "Service Temporarily Paused: AI Vision quota reached or maintenance active. Please check back once Admin re-enables the service."
            return
        if SITE_CONTROL.get("review_gate_enabled", True) and self.completed_scans_count >= 1 and not self.has_submitted_review:
            self.show_review_gate = True
            yield rx.clear_selected_files("forensic_image_dropzone")
            return
        allowed, rate_msg = check_rate_limit(self.router.session.client_token or "anonymous")
        if not allowed or SITE_CONTROL.get("maintenance_mode", False):
            self.error_message = rate_msg if not allowed else "Uploads are paused for maintenance."
            return
        raw_bytes, filename = generate_sample_evidence(sample_type)
        staging_key = uuid.uuid4().hex
        _STAGED_UPLOADS[staging_key] = (raw_bytes, filename)
        self.pending_upload_key, self.is_analyzing, self.error_message = staging_key, True, ""
        self.progress_message = f"Running 6-layer forensic audit on {filename}..."
        yield ForensicState.run_background_audit

    async def handle_image_upload(self, files: List[rx.UploadFile]):
        if SITE_CONTROL.get("maintenance_mode", False) or not SITE_CONTROL.get("uploads_enabled", True):
            self.error_message = "Service Notice: Public image uploads are temporarily paused by the administrator."
            return
        if self.is_analyzing:
            self.error_message = "Please wait: An image is currently being analyzed. You can upload the next image once the report appears."
            return
        if not files:
            return
        if not SITE_CONTROL.get("uploads_enabled", True):
            self.error_message = "Service Temporarily Paused: AI Vision quota reached or maintenance active. Please check back once Admin re-enables the service."
            return
        if SITE_CONTROL.get("review_gate_enabled", True) and self.completed_scans_count >= 1 and not self.has_submitted_review:
            self.show_review_gate = True
            yield rx.clear_selected_files("forensic_image_dropzone")
            return
        client_id = self.router.session.client_token or "anonymous"
        allowed, rate_msg = check_rate_limit(client_id)
        if not allowed:
            self.error_message = rate_msg
            return
        max_batch = int(SITE_CONTROL.get("max_batch_files", 10))
        if len(files) > max_batch:
            self.error_message = f"Batch limit exceeded: Admin allows up to {max_batch} image(s) per upload."
            return
        batch_items = []
        batch_bytes = 0
        for upload_file in files:
            filename = sanitize_filename(upload_file.filename or "evidence_image.jpg")
            ext = Path(filename).suffix.lower()
            if ext not in SETTINGS.ALLOWED_EXTENSIONS:
                self.error_message = f"Unsupported format '{ext}'. Upload JPG, PNG, or WEBP imagery."
                return
            file_bytes = await upload_file.read()
            batch_bytes += len(file_bytes)
            if batch_bytes > _MAX_BATCH_BYTES:
                self.error_message = "Batch too large: keep the total under 40 MB."
                return
            is_ok, sec_msg = validate_image_binary(file_bytes, ext)
            if not is_ok:
                self.error_message = sec_msg
                return
            if len(file_bytes) > (int(SITE_CONTROL.get("max_upload_mb", 30)) * 1024 * 1024):
                self.error_message = f"File '{filename}' exceeds the {SITE_CONTROL.get('max_upload_mb', 30)} MB enterprise upload limit."
                return
            batch_items.append((file_bytes, filename))

        staging_key = uuid.uuid4().hex
        _STAGED_UPLOADS[staging_key] = batch_items
        self.pending_upload_key, self.is_analyzing, self.error_message = staging_key, True, ""
        self.progress_message = f"Queued {len(batch_items)} image(s) for 3-Brain + 6-Layer forensic audit..."
        yield rx.clear_selected_files("forensic_image_dropzone")
        yield ForensicState.run_background_audit

    def on_audit_finished(self):
        return rx.clear_selected_files("forensic_image_dropzone")

    @rx.event(background=True)
    async def run_background_audit(self) -> None:
        async with self:
            key = self.pending_upload_key
            self.pending_upload_key = ""
        staged = _STAGED_UPLOADS.pop(key, None)
        if not staged:
            async with self:
                self.is_analyzing = False
            return
        items = staged if isinstance(staged, list) else [staged]
        total = len(items)
        try:
            batch_reports = []
            for idx, (raw_bytes, filename) in enumerate(items, start=1):
                if idx > 1:
                    await asyncio.sleep(1.5)
                async with self:
                    self.progress_message = f"Scanning image {idx} of {total}: {filename}..."
                async with _AUDIT_SLOT:
                    report = await run_full_forensic_audit(file_bytes=raw_bytes, original_filename=filename)
                    await asyncio.to_thread(generate_court_pdf_report, report)
                cleanup_expired_artifacts(max_age_hours=24)
                ForensicRepository.save_report(report)
                batch_reports.append(report)
                async with self:
                    self._apply_report_to_state(report)
                    self._my_scans = (self._my_scans + [report.scan_id])[-30:]
                    self.load_history()
                    self.completed_scans_count += 1
            batch_pdf_url = await asyncio.to_thread(generate_batch_court_pdf_report, batch_reports)
            async with self:
                self.pdf_report_web_path = batch_pdf_url
            async with self:
                self.is_analyzing, self.progress_message = False, ""
                self.upload_generation += 1
                self.active_evidence_tab = "original"
                self.auto_cycle_tabs = True
            yield ForensicState.on_audit_finished
            yield ForensicState.auto_cycle_evidence_loop
        except Exception as exc:
            print(f"Forensic pipeline error: {exc!r}")
            async with self:
                self.is_analyzing, self.progress_message, self.error_message = False, "", "The audit could not finish. Please try again in a minute."
            yield ForensicState.on_audit_finished 
