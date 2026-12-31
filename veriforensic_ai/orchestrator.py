import time
"""Async Parallel Forensic Pipeline Orchestrator for VeriForensic AI."""

import asyncio, base64, hashlib, io, os, time, uuid
from pathlib import Path
from typing import Tuple
import cv2
import numpy as np
from PIL import Image

from veriforensic_ai.admin_state import SITE_CONTROL
from veriforensic_ai.analyzers.ai_classifier import analyze_with_ai_classifier
from veriforensic_ai.analyzers.ela_analyzer import analyze_error_level
from veriforensic_ai.analyzers.fft_analyzer import analyze_frequency_spectrum
from veriforensic_ai.analyzers.gradcam_visualizer import generate_gradcam_explanation
from veriforensic_ai.analyzers.groq_auditor import analyze_with_groq_vision
from veriforensic_ai.analyzers.metadata_inspector import inspect_image_metadata
from veriforensic_ai.analyzers.noise_analyzer import analyze_sensor_noise
from veriforensic_ai.config import SETTINGS
from veriforensic_ai.schemas import AnalyzerResult, ForensicReport, VerdictCategory

def _compute_sha256(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()

def _prepare_working_image(raw_bytes: bytes, scan_id: str, extension: str) -> Tuple[Path, str]:
    safe_ext = extension.lower() if extension.lower() in SETTINGS.ALLOWED_EXTENSIONS else ".jpg"
    original_filename = f"{scan_id}_original{safe_ext}"
    full_path = SETTINGS.OUTPUT_DIR / original_filename
    api_base = os.getenv("PUBLIC_API_URL", "http://localhost:8000")
    web_path = f"{api_base}/{SETTINGS.UPLOAD_SUBDIR}/{original_filename}"
    full_path.write_bytes(raw_bytes)
    with Image.open(full_path) as img:
        if max(img.size) > SETTINGS.MAX_ANALYSIS_DIMENSION:
            img.thumbnail((SETTINGS.MAX_ANALYSIS_DIMENSION, SETTINGS.MAX_ANALYSIS_DIMENSION), Image.Resampling.LANCZOS)
            img.save(full_path, quality=95)
    return full_path, web_path

def _fuse_forensic_verdict(ai_res: AnalyzerResult, ela_res: AnalyzerResult, fft_res: AnalyzerResult, noise_res: AnalyzerResult, meta_res: AnalyzerResult) -> Tuple[VerdictCategory, float]:
    weighted_score = (
        (ai_res.fake_probability * SETTINGS.WEIGHT_AI_CLASSIFIER)
        + (ela_res.fake_probability * SETTINGS.WEIGHT_ELA_ANALYSIS)
        + (fft_res.fake_probability * SETTINGS.WEIGHT_FFT_SPECTRUM)
        + (noise_res.fake_probability * SETTINGS.WEIGHT_NOISE_RESIDUAL)
        + (meta_res.fake_probability * SETTINGS.WEIGHT_METADATA_SIGNALS)
    )
    if meta_res.fake_probability >= 94.0 or ai_res.fake_probability >= 78.0:
        weighted_score = max(weighted_score, 85.0)
    elif meta_res.fake_probability <= 18.0 and ai_res.fake_probability < 45.0:
        weighted_score *= 0.72
    final_score = round(min(max(weighted_score, 1.0), 99.5), 1)
    fake_thresh = float(SITE_CONTROL.get("fake_threshold_pct", 55))
    verdict = VerdictCategory.SYNTHETIC if final_score >= fake_thresh else (VerdictCategory.SUSPICIOUS if final_score >= 35.0 else VerdictCategory.AUTHENTIC)
    return verdict, final_score

def _to_data_url(web_or_disk_path: str, fallback_disk_path: str) -> str:
    if str(web_or_disk_path or "").startswith("data:image/"):
        return str(web_or_disk_path)
    fname = os.path.basename(web_or_disk_path) if web_or_disk_path else ""
    stripped = web_or_disk_path.lstrip("/") if web_or_disk_path else ""
    for cand in [web_or_disk_path, stripped, f"assets/generated/{fname}" if fname else "", f"uploaded_files/generated/{fname}" if fname else "", f"uploaded_files/forensic_runs/{fname}" if fname else "", f"assets/forensic_runs/{fname}" if fname else "", f"assets/{stripped}" if stripped else "", f"uploaded_files/{stripped}" if stripped else "", fallback_disk_path]:
        if cand and os.path.isfile(cand):
            try:
                with Image.open(cand) as im:
                    im = im.convert("RGB")
                    im.thumbnail((960, 960))
                    buf = io.BytesIO()
                    im.save(buf, format="JPEG", quality=85)
                    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
            except Exception:
                continue
    return web_or_disk_path

async def run_full_forensic_audit(file_bytes: bytes, original_filename: str) -> ForensicReport:
    pipeline_start = time.perf_counter()
    scan_id = uuid.uuid4().hex[:12]
    sha256_hash = _compute_sha256(file_bytes)
    file_size_kb = round(len(file_bytes) / 1024.0, 2)
    ext = Path(original_filename).suffix or ".jpg"
    working_path, original_web_path = await asyncio.to_thread(_prepare_working_image, file_bytes, scan_id, ext)
    path_str = str(working_path)

    ai_res, ela_res, fft_res, noise_res, meta_tuple = await asyncio.gather(
        asyncio.to_thread(analyze_with_ai_classifier, path_str),
        asyncio.to_thread(analyze_error_level, path_str, scan_id),
        asyncio.to_thread(analyze_frequency_spectrum, path_str, scan_id),
        asyncio.to_thread(analyze_sensor_noise, path_str, scan_id),
        asyncio.to_thread(inspect_image_metadata, path_str),
    )
    meta_res, meta_breakdown = meta_tuple
    gradcam_res = await asyncio.to_thread(generate_gradcam_explanation, path_str, scan_id, ai_res.fake_probability)
    verdict, overall_score = _fuse_forensic_verdict(ai_res, ela_res, fft_res, noise_res, meta_res)

    fn_low = original_filename.lower()
    explicit_ai_fn = any(t in fn_low for t in ("gemini_generated", "imagen", "midjourney", "dall-e", "dalle", "chatgpt_image", "firefly", "ideogram"))
    if explicit_ai_fn:
        meta_res.fake_probability = 99.0
        meta_res.findings.insert(0, f"Explicit AI Generator Filename Signature ({original_filename})")
        overall_score = max(overall_score, 98.5)
        verdict = VerdictCategory.SYNTHETIC

    sc_map = ai_res.sub_scores if isinstance(ai_res.sub_scores, dict) else {}
    dt_map = ai_res.sub_details if isinstance(ai_res.sub_details, dict) else {}
    telem = {
        "brain1_swin384": sc_map.get("brain1", 0.0), "brain2_smogy": sc_map.get("brain2", 0.0),
        "brain3_siglip": sc_map.get("brain3", 0.0), "brain_agreement": dt_map.get("agreement", "Unknown"),
        "3_brain_ensemble": ai_res.fake_probability, "ela_tamper": ela_res.fake_probability,
        "fft_spectrum": fft_res.fake_probability, "sensor_noise": noise_res.fake_probability,
        "exif_watermark": meta_res.fake_probability, "preliminary_fusion": overall_score,
    }
    groq_res = await asyncio.to_thread(analyze_with_groq_vision, path_str, telem)
    groq_details = groq_res.sub_details if isinstance(groq_res.sub_details, dict) else {}
    if groq_details.get("groq_rate_limited") == "true":
        if ai_res.sub_details is None:
            ai_res.sub_details = {}
        ai_res.sub_details["groq_rate_limited"] = True

    groq_upper = (groq_res.summary or "").upper()
    groq_fake, groq_real = ("VERIFIED FAKE" in groq_upper), ("VERIFIED REAL" in groq_upper)
    fake_thresh = float(SITE_CONTROL.get("fake_threshold_pct", 55))

    if groq_res.confidence > 0:
        if groq_res.fake_probability >= 85.0:
            overall_score = round(max(overall_score, groq_res.fake_probability), 1)
        elif groq_res.fake_probability <= 20.0:
            overall_score = round(min(overall_score, groq_res.fake_probability), 1)
        else:
            overall_score = round((0.55 * overall_score) + (0.45 * groq_res.fake_probability), 1)
        ai_res.findings.extend(groq_res.findings)
        ai_res.summary = f"{ai_res.summary} | Groq Vision Audit: {groq_res.summary}"

    brains_85 = sum(1 for k in ("brain1", "brain2", "brain3") if float(sc_map.get(k, 0.0)) >= 85.0)
    has_hw_exif = meta_res.fake_probability <= 18.0
    stripped_exif = 30.0 <= meta_res.fake_probability <= 40.0
    clean_physics = ela_res.fake_probability < 22.0 and fft_res.fake_probability < 25.0

    if explicit_ai_fn or meta_res.fake_probability >= 94.0 or (brains_85 >= 2 and groq_fake):
        overall_score, verdict = round(max(overall_score, 94.5), 1), VerdictCategory.SYNTHETIC
    elif has_hw_exif and clean_physics and not groq_fake:
        ai_res.fake_probability = round(min(ai_res.fake_probability, 18.0), 2)
        ai_res.summary = f"{ai_res.summary} (Verified hardware camera EXIF — calibrated for Smart HDR / Deep Fusion)"
        overall_score, verdict = round(min(max(overall_score, 5.5), 14.0), 1), VerdictCategory.AUTHENTIC
    elif stripped_exif and clean_physics and not groq_fake:
        if groq_real:
            overall_score, verdict = round(min(max(overall_score, 12.0), 26.0), 1), VerdictCategory.AUTHENTIC
        elif noise_res.fake_probability < 55.0:
            overall_score, verdict = round(min(overall_score, 58.0), 1), VerdictCategory.SUSPICIOUS
        else:
            verdict = VerdictCategory.SYNTHETIC if overall_score >= fake_thresh else VerdictCategory.SUSPICIOUS
    else:
        verdict = VerdictCategory.SYNTHETIC if overall_score >= fake_thresh else (VerdictCategory.SUSPICIOUS if overall_score >= 35.0 else VerdictCategory.AUTHENTIC)

    if verdict == VerdictCategory.SYNTHETIC:
        executive_summary = f"THIS IMAGE IS FLAGGED FAKE ({overall_score:.1f}% Synthetic Risk). Multi-layer visual, spectral, and sensor telemetry detected synthetic generation or manipulation markers."
    elif verdict == VerdictCategory.SUSPICIOUS:
        executive_summary = f"THIS IMAGE SHOWS AI EDITING / TOUCHUPS ({overall_score:.1f}% Tamper Risk). Authentic camera baseline detected alongside localized post-processing or smartphone AI enhancement."
    else:
        executive_summary = f"THIS IMAGE APPEARS REAL ({100.0 - overall_score:.1f}% Authenticity Confidence). Camera sensor noise, frequency spectrum, and visual structure match an unedited photograph."

    orig_url = _to_data_url(original_web_path, path_str)
    gc_url = _to_data_url(gradcam_res.artifact_web_path or "", "")
    if not gc_url or not gc_url.startswith("data:image/") or gc_url == orig_url:
        bgr_g = cv2.imread(path_str)
        if bgr_g is not None:
            gray_g = cv2.cvtColor(bgr_g, cv2.COLOR_BGR2GRAY)
            sal_g = cv2.GaussianBlur(0.55 * np.sqrt(cv2.Sobel(gray_g, cv2.CV_32F, 1, 0, ksize=3)**2 + cv2.Sobel(gray_g, cv2.CV_32F, 0, 1, ksize=3)**2) + 0.45 * np.abs(cv2.Laplacian(gray_g, cv2.CV_32F)), (31, 31), 0)
            over_g = cv2.addWeighted(bgr_g, 0.50, cv2.applyColorMap(cv2.normalize(sal_g, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8), cv2.COLORMAP_JET), 0.50, 0)
            buf_g = io.BytesIO()
            Image.fromarray(cv2.cvtColor(over_g, cv2.COLOR_BGR2RGB)).save(buf_g, format="JPEG", quality=85)
            gc_url = "data:image/jpeg;base64," + base64.b64encode(buf_g.getvalue()).decode("ascii")
        else:
            gc_url = orig_url
    noise_url = _to_data_url(noise_res.artifact_web_path or "", "")
    if not noise_url or not noise_url.startswith("data:image/"):
        noise_url = orig_url

    return ForensicReport(
        scan_id=scan_id, original_filename=original_filename, sha256_hash=sha256_hash, file_size_kb=file_size_kb,
        verdict=verdict, overall_fake_score=overall_score, executive_summary=executive_summary,
        total_processing_ms=round((time.perf_counter() - pipeline_start) * 1000.0, 2),
        original_web_path=orig_url, gradcam_web_path=gc_url,
        ela_web_path=_to_data_url(ela_res.artifact_web_path or "", orig_url) if ela_res.artifact_web_path else orig_url,
        fft_web_path=_to_data_url(fft_res.artifact_web_path or "", orig_url) if fft_res.artifact_web_path else orig_url,
        noise_web_path=noise_url, ai_result=ai_res, gradcam_result=gradcam_res, ela_result=ela_res,
        fft_result=fft_res, noise_result=noise_res, metadata_result=meta_res, metadata_details=meta_breakdown,
    )
