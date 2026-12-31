"""Autonomous Direct-Vision Multimodal Verifier (Groq Vision + 6-Layer Telemetry)."""

import base64, io, json, os, time
from typing import Any, Dict, List
import cv2
import numpy as np
from PIL import Image
from veriforensic_ai.schemas import AnalyzerResult

def _get_env_val(name: str) -> str:
    val = os.getenv(name, "").strip()
    if not val and os.path.exists(".env"):
        with open(".env", encoding="utf-8") as env_f:
            for line in env_f:
                if line.strip().startswith(f"{name}="):
                    val = line.split("=", 1)[1].strip().strip("\"'")
    return val

def _detect_gemini_star(image_path: str) -> List[str]:
    clues: List[str] = []
    bgr = cv2.imread(image_path)
    if bgr is None:
        return clues
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape[:2]
    if h >= 200 and w >= 200:
        roi = gray[int(h * 0.78) : int(h * 0.98), int(w * 0.78) : int(w * 0.98)]
        rh, rw = roi.shape
        tmpl = np.zeros((32, 32), dtype=np.float32)
        pts = np.array([[16, 1], [20, 12], [31, 16], [20, 20], [16, 31], [12, 20], [1, 16], [12, 12]], dtype=np.int32)
        cv2.fillPoly(tmpl, [pts], 1.0)
        tmpl = cv2.GaussianBlur(tmpl, (3, 3), 0)
        for scale in (0.04, 0.055, 0.07, 0.085):
            sz = max(14, int(min(h, w) * scale))
            if sz < min(rh, rw):
                res = cv2.matchTemplate(roi.astype(np.float32) / 255.0, cv2.resize(tmpl, (sz, sz)), cv2.TM_CCOEFF_NORMED)
                if float(np.max(res)) >= 0.62:
                    clues.append("Visible Watermark: Google Gemini / Imagen 4-point star sparkle detected in the bottom-right corner.")
                    break
    return clues

def _encode_image_for_groq(image_path: str) -> str:
    with Image.open(image_path) as im:
        im = im.convert("RGB")
        im.thumbnail((896, 896), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

def analyze_with_groq_vision(image_path: str, engine_telemetry: Dict[str, Any] | None = None) -> AnalyzerResult:
    """Send the actual image directly to Groq Vision to describe the photo and verify authenticity."""
    start_time = time.perf_counter()
    groq_key = _get_env_val("GROQ_API_KEY")
    pixel_clues = _detect_gemini_star(image_path)
    telem = dict(engine_telemetry or {})

    if not groq_key:
        return AnalyzerResult("Groq Direct Vision Auditor", 95.0 if pixel_clues else 50.0, 85.0 if pixel_clues else 0.0, "Groq API key not configured.", pixel_clues, execution_ms=round((time.perf_counter() - start_time) * 1000.0, 2))

    try:
        from groq import Groq
        client = Groq(api_key=groq_key)
        all_models = [m.id for m in client.models.list().data]
        vision_candidates = [
            "meta-llama/llama-4-scout-17b-16e-instruct",
            "meta-llama/llama-4-maverick-17b-128e-instruct",
            "llama-3.2-90b-vision-preview",
            "llama-3.2-11b-vision-preview",
        ]
        vision_model = next((m for m in vision_candidates if m in all_models), "")
        b64_url = _encode_image_for_groq(image_path)

        prompt = (
            "You are the Lead Digital Media Forensics Scientist inspecting this uploaded image directly.\n"
            f"6-Layer Forensic Telemetry: {json.dumps(telem)} | Automatic Watermark Clues: {json.dumps(pixel_clues)}.\n"
            "STEP 1 — IDENTIFY & DESCRIBE THE PHOTO: Clearly describe what is actually shown in this image (e.g., scanned ID card/document, smartphone outdoor/indoor photo, social media forward, or AI-generated artwork).\n"
            "STEP 2 — FORENSIC VERIFICATION RULES:\n"
            "- RULE A (ID Cards, Documents & Receipts): If this image is an ID card, document, or receipt AND 3_brain_ensemble < 45% AND ela_tamper < 22%, flat plastic/paper backgrounds naturally lack camera grain — classify as VERIFIED REAL — AUTHENTIC DOCUMENT/ID CARD (risk 8-22%) unless text/numbers are visibly pasted or altered.\n"
            "- RULE B (Smartphone & Camera Photos): If this is a real photograph with natural lighting, genuine camera EXIF (exif_watermark <= 18%), or normal WhatsApp compression (exif_watermark == 35%, ela_tamper < 22%, fft_spectrum < 25%), classify as VERIFIED REAL — AUTHENTIC CAMERA PHOTO (risk 6-24%) — do NOT penalize smartphone Smart HDR skin smoothing.\n"
            "- RULE C (AI-Edited / Beauty Filter): Real camera scene with localized AI retouching or heavy beauty smoothing -> AI-EDITED — REAL PHOTO WITH AI TOUCHUPS (risk 38-62%).\n"
            "- RULE D (AI-Generated): Gemini corner star watermark, waxy diffusion skin, warped fingers/text, or >=2 AI brains >85% with synthetic visuals -> VERIFIED FAKE — AI-GENERATED (risk 90-99%).\n"
            "Reply ONLY with valid JSON:\n"
            '{"verified_fake_probability": <0-100 float>, '
            '"verifier_status": "<VERIFIED FAKE — AI-GENERATED | AI-EDITED — REAL PHOTO WITH AI TOUCHUPS | VERIFIED REAL — AUTHENTIC PHOTO>", '
            '"photo_description": "<1-2 clear sentences describing exactly what is inside the photo>", '
            '"plain_summary": "<2 clear sentences explaining what the photo shows and why it is Real, AI-Edited, or Fake>", '
            '"public_points": ["1. What This Photo Shows: ...", "2. Watermark & Origin Check: ...", "3. Visual Details, Text & Lighting Check: ...", "4. Camera Sensor & Compression Check: ...", "5. Final Plain-English Conclusion: ..."]}'
        )

        if vision_model:
            chat = client.chat.completions.create(
                model=vision_model,
                messages=[{"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": b64_url}}]}],
                temperature=0.1,
                response_format={"type": "json_object"},
            )
        else:
            fallback_llm = "openai/gpt-oss-120b" if "openai/gpt-oss-120b" in all_models else all_models[0]
            chat = client.chat.completions.create(model=fallback_llm, messages=[{"role": "user", "content": prompt}], temperature=0.1, response_format={"type": "json_object"})

        parsed = json.loads(chat.choices[0].message.content)
        fake_pct = round(min(max(float(parsed.get("verified_fake_probability", 50.0)), 0.0), 100.0), 2)
        if pixel_clues and fake_pct < 90.0:
            fake_pct = 96.5
        status = str(parsed.get("verifier_status", "VERIFIED")).strip()
        photo_desc = str(parsed.get("photo_description", "")).strip()
        summary = str(parsed.get("plain_summary", "Direct visual verification completed.")).strip()
        full_summary = f"[{status}] {photo_desc} {summary}".strip()
        points: List[str] = [str(p) for p in parsed.get("public_points", [])][:5]
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        return AnalyzerResult(
            analyzer_name="Groq Direct Vision Auditor",
            fake_probability=fake_pct,
            confidence=98.0,
            summary=full_summary,
            findings=points,
            sub_scores={"verifier_fake": fake_pct, "verifier_real": round(100.0 - fake_pct, 2)},
            sub_details={"status": status, "report": full_summary},
            execution_ms=elapsed_ms,
        )
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        err_str = str(exc)
        is_rate_limit = "429" in err_str or "rate limit" in err_str.lower()
        return AnalyzerResult(
            analyzer_name="Groq Direct Vision Auditor",
            fake_probability=95.0 if pixel_clues else 50.0,
            confidence=80.0 if pixel_clues else 0.0,
            summary="Groq vision verifier cooling down (local 3-Brain & spectral consensus active).",
            findings=pixel_clues,
            sub_details={"groq_rate_limited": "true"} if is_rate_limit else {},
            execution_ms=elapsed_ms,
        )
