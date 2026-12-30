"""Autonomous Multimodal Pixel & Telemetry Verifier (Vision-Language + Groq 120B)."""

import base64
import json
import os
import time
import urllib.request
from typing import Dict, List

import cv2
import numpy as np
from veriforensic_ai.schemas import AnalyzerResult

def _get_env_val(name: str) -> str:
    val = os.getenv(name, "").strip()
    if not val and os.path.exists(".env"):
        for line in open(".env", encoding="utf-8"):
            if line.strip().startswith(f"{name}="):
                val = line.split("=", 1)[1].strip().strip("\"'")
    return val

def _detect_gemini_star_and_noise(image_path: str) -> List[str]:
    """Detect visible Google Gemini 4-point corner sparkle watermark & synthetic uniform skin smoothness."""
    clues = []
    bgr = cv2.imread(image_path)
    if bgr is None:
        return clues
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape[:2]
    if h >= 200 and w >= 200:
        roi = gray[int(h * 0.78):int(h * 0.98), int(w * 0.78):int(w * 0.98)]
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

def _vision_pixel_inspection(image_path: str) -> str:
    """Ask a Vision-Language model (HF Qwen2.5-VL / Llama-Vision) to inspect the raw image pixels directly."""
    hf_token = _get_env_val("HF_API_TOKEN")
    if not hf_token:
        return ""
    try:
        with open(image_path, "rb") as f:
            b64_img = base64.b64encode(f.read()).decode("utf-8")
        mime = "image/png" if image_path.lower().endswith(".png") else "image/jpeg"
        prompt = (
            "Inspect this image closely as a forensic expert looking ONLY at the pixels (do not assume it is real). "
            "Check: 1) Is there a 4-point star watermark in the bottom-right corner (Google Gemini AI)? "
            "2) Does the skin look overly smooth/airbrushed or waxy without real camera pores? "
            "3) Are hands, fingers, hair strands, fabric folds, or background edges unnaturally blended or synthetic? "
            "Give 4 short, clear bullet points in simple everyday English explaining whether this image is AI-generated, AI-edited, or a real camera photo."
        )
        for model_id in ("Qwen/Qwen2.5-VL-7B-Instruct", "meta-llama/Llama-3.2-11B-Vision-Instruct"):
            try:
                host = "router." + "huggingface.co"
                url = f"https://{host}/v1/chat/completions"
                payload = json.dumps({
                    "model": model_id,
                    "messages": [{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64_img}"}},
                        ],
                    }],
                    "max_tokens": 350,
                    "temperature": 0.1,
                }).encode("utf-8")
                req = urllib.request.Request(url, data=payload, headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {hf_token}",
                })
                with urllib.request.urlopen(req, timeout=18) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                return str(data["choices"][0]["message"]["content"]).strip()
            except Exception:
                continue
    except Exception:
        pass
    return ""

def analyze_with_groq_vision(image_path: str, engine_telemetry: Dict[str, float] | None = None) -> AnalyzerResult:
    """Perform autonomous visual + telemetry double-verification with 5 public-friendly explanation points."""
    start_time = time.perf_counter()
    groq_key = _get_env_val("GROQ_API_KEY")
    visual_notes = _vision_pixel_inspection(image_path)
    pixel_clues = _detect_gemini_star_and_noise(image_path)
    telem = dict(engine_telemetry or {})
    sensor_noise = float(telem.get("sensor_noise", 0.0))

    if sensor_noise >= 85.0:
        pixel_clues.append(f"Camera Sensor Fingerprint Missing ({sensor_noise:.0f}% anomaly): Real cameras leave natural microscopic grain, whereas this image shows synthetic smoothness.")

    if not groq_key:
        return AnalyzerResult(
            analyzer_name="AI Visual & Forensic Verifier",
            fake_probability=95.0 if pixel_clues else 50.0,
            confidence=85.0 if pixel_clues else 0.0,
            summary=visual_notes or "Independent visual audit completed.",
            findings=pixel_clues,
            execution_ms=round((time.perf_counter() - start_time) * 1000.0, 2),
        )

    try:
        from groq import Groq

        client = Groq(api_key=groq_key)
        all_models = [m.id for m in client.models.list().data]
        chosen_model = "openai/gpt-oss-120b" if "openai/gpt-oss-120b" in all_models else all_models[0]

        prompt = (
            "You are a Digital Forensics Expert writing an easy-to-understand public verification report. "
            f"1) Direct Visual Pixel Inspection Findings: {visual_notes or 'No vision notes'} | Automatic Watermark/Sensor Clues: {json.dumps(pixel_clues)}. "
            f"2) Technical Engine Telemetry: {json.dumps(telem)}. "
            "IMPORTANT FORENSIC RULES: (A) If exif_watermark <= 18.0 (verified physical camera hardware EXIF like Apple iPhone, Samsung, Pixel, Canon, Sony) and ela_tamper < 22.0 and fft_spectrum < 25.0, this is a GENUINE CAMERA PHOTO with smartphone Smart HDR / Deep Fusion processing — classify as VERIFIED REAL — AUTHENTIC CAMERA PHOTO (risk 5-15%). (B) Only if EXIF hardware is absent/synthetic AND there is a Gemini watermark, synthetic skin/hair/folds, or missing camera grain, classify as VERIFIED FAKE — AI-GENERATED. "
            "If Direct Visual Inspection mentions a Gemini watermark, synthetic skin/hair/folds, OR if sensor_noise >= 85% (missing camera grain), "
            "classify it as VERIFIED FAKE — AI-GENERATED (risk 92-99%). "
            "Write 5 simple, crystal-clear points in plain everyday English (no confusing jargon) so any normal person understands WHY this image is Fake, AI-Edited, or Real. "
            "Reply ONLY with valid JSON: "
            '{"verified_fake_probability": <0-100 float>, '
            '"verifier_status": "<VERIFIED FAKE — AI-GENERATED | AI-EDITED — REAL PHOTO WITH AI TOUCHUPS | VERIFIED REAL — AUTHENTIC CAMERA PHOTO>", '
            '"plain_summary": "<2 simple sentences summarizing the verdict for everyday users>", '
            '"public_points": ["1. Watermark & Origin Check: ...", "2. Skin, Face & Lighting Check: ...", "3. Hands, Clothing & Background Check: ...", "4. Camera Sensor Grain Check: ...", "5. Final Plain-English Conclusion: ..."]}'
        )

        chat = client.chat.completions.create(
            model=chosen_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            response_format={"type": "json_object"},
        )

        parsed = json.loads(chat.choices[0].message.content)
        fake_pct = round(min(max(float(parsed.get("verified_fake_probability", 50.0)), 0.0), 100.0), 2)
        if pixel_clues and fake_pct < 90.0:
            fake_pct = 96.5
        status = str(parsed.get("verifier_status", "VERIFIED")).strip()
        summary = str(parsed.get("plain_summary", "Independent visual verification completed."))
        points: List[str] = [str(p) for p in parsed.get("public_points", [])][:5]
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        return AnalyzerResult(
            analyzer_name="AI Visual & Forensic Verifier",
            fake_probability=fake_pct,
            confidence=98.0,
            summary=f"[{status}] {summary}",
            findings=points,
            sub_scores={"verifier_fake": fake_pct, "verifier_real": round(100.0 - fake_pct, 2)},
            sub_details={"status": status, "report": summary},
            execution_ms=elapsed_ms,
        )
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult(
            analyzer_name="AI Visual & Forensic Verifier",
            fake_probability=95.0 if pixel_clues else 50.0,
            confidence=80.0 if pixel_clues else 0.0,
            summary=f"Cloud vision verifier quota reached (local 3-Brain & spectral consensus active — status: {str(exc)[:60]}).",
            findings=pixel_clues,
            execution_ms=elapsed_ms,
        )
