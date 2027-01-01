import time
"""Async Parallel Forensic Pipeline Orchestrator for VeriForensic AI."""

import asyncio, base64, hashlib, io, os, time, uuid
from pathlib import Path
from typing import Tuple
import cv2
import numpy as np
from PIL import Image, ImageOps

from veriforensic_ai.admin_state import SITE_CONTROL
from veriforensic_ai.analyzers.ai_classifier import analyze_with_ai_classifier
from veriforensic_ai.analyzers.ela_analyzer import analyze_error_level
from veriforensic_ai.analyzers.fft_analyzer import analyze_frequency_spectrum
from veriforensic_ai.analyzers.gradcam_visualizer import generate_gradcam_explanation
from veriforensic_ai.analyzers.groq_auditor import analyze_with_groq_vision
from veriforensic_ai.analyzers.metadata_inspector import inspect_image_metadata
from veriforensic_ai.analyzers.noise_analyzer import analyze_sensor_noise
from veriforensic_ai.analyzers.tamper_localizer import localize_modifications
from veriforensic_ai.config import SETTINGS
from veriforensic_ai.schemas import AnalyzerResult, ForensicReport, VerdictCategory

def _compute_sha256(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()

def _prepare_working_image(raw_bytes: bytes, scan_id: str, extension: str) -> Tuple[Path, Path]:
    ext = extension.lower() if extension.lower() in SETTINGS.ALLOWED_EXTENSIONS else ".jpg"
    source = SETTINGS.OUTPUT_DIR / f"{scan_id}_source{ext}"
    source.write_bytes(raw_bytes)
    work = SETTINGS.OUTPUT_DIR / f"{scan_id}_original{ext}"
    limit = SETTINGS.MAX_ANALYSIS_DIMENSION
    with Image.open(source) as img:
        if max(img.size) <= limit and img.getexif().get(274, 1) == 1:
            work.write_bytes(raw_bytes)
        else:
            img.draft("RGB", (limit, limit))
            out = ImageOps.exif_transpose(img)
            out.thumbnail((limit, limit), Image.Resampling.LANCZOS)
            out.save(work, quality=95)
    return work, source

def _decide(ai, brains, meta, ela, groq, threshold, fft=100.0):
    V = VerdictCategory
    score = ai if ai is not None else groq
    if ai is not None and groq is not None:
        score = 0.65 * ai + 0.35 * groq
    high = sum(1 for x in brains if x >= 85.0)
    camera = meta <= 18.0
    llm_fake = groq is not None and groq >= 90.0 and (ai is None or ai >= 50.0)
    detectors_fake = high >= 2 and (groq is None or groq >= 30.0) and (not camera or (groq or 0.0) >= 85.0)
    if meta >= 94.0 or llm_fake or detectors_fake:
        return V.SYNTHETIC, round(max(score or 0.0, 95.0 if (meta >= 94.0 or llm_fake) else 85.0), 1)
    if high <= 1 and ela < 22.0 and fft < 25.0 and meta < 60.0 and groq is not None and groq < 30.0:
        return (V.AUTHENTIC if score < 35.0 else V.INCONCLUSIVE), round(score, 1)
    if meta >= 60.0 or (score is not None and score >= threshold):
        return V.SUSPICIOUS, round(min(max(score or 0.0, 45.0), 75.0), 1)
    if score is None:
        return V.INCONCLUSIVE, 50.0
    clean = ela < SETTINGS.ELA_TAMPER_THRESHOLD
    if score < 35.0 and clean and (ai is not None or camera or groq < 30.0):
        return V.AUTHENTIC, round(score, 1)
    return V.INCONCLUSIVE, round(score, 1)

def _to_data_url(web_or_disk_path: str, fallback_disk_path: str) -> str:
    if str(web_or_disk_path or "").startswith("data:image/"):
        return str(web_or_disk_path)
    fname = os.path.basename(web_or_disk_path) if web_or_disk_path else ""
    stripped = web_or_disk_path.lstrip("/") if web_or_disk_path else ""
    for cand in [str(SETTINGS.OUTPUT_DIR / fname) if fname else "", web_or_disk_path, stripped, f"assets/generated/{fname}" if fname else "", f"uploaded_files/generated/{fname}" if fname else "", f"uploaded_files/forensic_runs/{fname}" if fname else "", f"assets/forensic_runs/{fname}" if fname else "", f"assets/{stripped}" if stripped else "", f"uploaded_files/{stripped}" if stripped else "", fallback_disk_path]:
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
    working_path, source_path = await asyncio.to_thread(_prepare_working_image, file_bytes, scan_id, ext)
    path_str = str(working_path)

    ai_res = await asyncio.to_thread(analyze_with_ai_classifier, path_str)
    ela_res = await asyncio.to_thread(analyze_error_level, path_str, scan_id)
    fft_res = await asyncio.to_thread(analyze_frequency_spectrum, path_str, scan_id)
    noise_res = await asyncio.to_thread(analyze_sensor_noise, path_str, scan_id)
    meta_tuple = await asyncio.to_thread(inspect_image_metadata, str(source_path))
    meta_res, meta_breakdown = meta_tuple
    gradcam_res = await asyncio.to_thread(generate_gradcam_explanation, path_str, scan_id, ai_res.fake_probability)
    sc_map = ai_res.sub_scores if isinstance(ai_res.sub_scores, dict) else {}
    dt_map = ai_res.sub_details if isinstance(ai_res.sub_details, dict) else {}
    telem = {"3_brain_ensemble": ai_res.fake_probability, "ela_tamper": ela_res.fake_probability,
             "fft_spectrum": fft_res.fake_probability, "sensor_noise": noise_res.fake_probability,
             "exif_watermark": meta_res.fake_probability,
             "details": ela_res.findings + fft_res.findings + noise_res.findings + meta_res.findings}
    groq_res = await asyncio.to_thread(analyze_with_groq_vision, path_str, telem)
    groq = groq_res.fake_probability if groq_res.confidence > 0 else None
    llm = {k: v for k, v in groq_res.sub_scores.items() if k.startswith("brain")}
    if len(sc_map) < 3 and groq is not None and len(llm) == 3:
        sc_map = llm
        dt_map = {k: f"Vision-model estimate, not an independent detector: {v:.1f}%" for k, v in llm.items()} | {"engine": "llm"}
        ai_res.sub_scores, ai_res.sub_details = sc_map, dt_map
        ai_res.fake_probability = round(0.38 * llm["brain1"] + 0.30 * llm["brain2"] + 0.32 * llm["brain3"], 2)
        ai_res.analyzer_name, ai_res.confidence = "Vision-model AI estimate", 70.0
        ai_res.summary = "AI checks estimated by one vision model."
    if groq is not None:
        ai_res.findings.extend(groq_res.findings)
        ai_res.summary = f"{ai_res.summary} | Groq Vision Audit: {groq_res.summary}"
    verdict, overall_score = _decide(
        ai_res.fake_probability if sc_map and dt_map.get("engine") != "llm" else None, [] if dt_map.get("engine") == "llm" else list(sc_map.values()),
        meta_res.fake_probability, ela_res.fake_probability, groq,
        float(SITE_CONTROL.get("fake_threshold_pct", 55)), fft_res.fake_probability)
    mark_res = await asyncio.to_thread(localize_modifications, path_str, scan_id, overall_score)
    marked_url = _to_data_url(mark_res.artifact_web_path or "", "")
    executive_summary = {
        VerdictCategory.SYNTHETIC: f"Strong signs of AI generation ({overall_score:.1f}% risk). Confirm with the original file.",
        VerdictCategory.SUSPICIOUS: f"Some signals suggest editing or AI involvement ({overall_score:.1f}% risk). They are not conclusive.",
        VerdictCategory.AUTHENTIC: f"No strong signs of AI generation or editing ({overall_score:.1f}% risk). This is not proof the image is unaltered.",
        VerdictCategory.INCONCLUSIVE: "The available checks cannot determine whether this image is real. Human review is needed.",
    }[verdict]

    orig_url = _to_data_url(path_str, path_str)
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
        noise_web_path=noise_url, marked_web_path=marked_url if marked_url.startswith('data:') else '', ai_result=ai_res, gradcam_result=gradcam_res, ela_result=ela_res,
        fft_result=fft_res, noise_result=noise_res, metadata_result=meta_res, metadata_details=meta_breakdown,
    )
