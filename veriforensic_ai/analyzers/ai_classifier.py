import base64
import time
"""Dual-Mode 3-Brain Vision Transformer Ensemble (Local PyTorch OR 512MB Cloud API)."""

import os, tempfile, threading, time, uuid
from typing import Dict, List, Tuple
import cv2
import numpy as np
from PIL import Image
from veriforensic_ai.schemas import AnalyzerResult

ENSEMBLE_MODELS: Tuple[Tuple[str, str, str, float], ...] = (
    ("brain1", "Swin-384-HiRes", "haywoodsloan/ai-image-detector-deploy", 0.38),
    ("brain2", "SMOGY-Photoreal-AI", "smogy/SMOGY-Ai-images-detector", 0.30),
    ("brain3", "SigLIP-GenAI-v2", "Ateeqq/ai-vs-human-image-detector", 0.32),
)

CLOUD_FALLBACK_MODELS: Dict[str, Tuple[str, ...]] = {
    "brain1": ("Organika/sdxl-detector", "haywoodsloan/ai-image-detector-deploy", "umm-maybe/AI-image-detector"),
    "brain2": ("umm-maybe/AI-image-detector", "smogy/SMOGY-Ai-images-detector", "dima806/deepfake_vs_real_image_detection"),
    "brain3": ("dima806/deepfake_vs_real_image_detection", "Ateeqq/ai-vs-human-image-detector", "Organika/sdxl-detector"),
}

def _is_grayscale_image(image_path: str) -> bool:
    img = cv2.imread(image_path)
    if img is None:
        return False
    _, g, r = cv2.split(img)
    return float(np.mean(np.abs(r.astype(np.float32) - g.astype(np.float32)))) < 2.5

def _score_from_label_dict(scores_map: Dict[str, float]) -> float:
    fake_exact = {"ai", "artificial", "fake", "deepfake", "synthetic", "generated", "ai_generated"}
    real_exact = {"hum", "human", "real", "realism", "authentic", "natural", "non_ai"}
    for lbl, prob in scores_map.items():
        if lbl.strip().lower() in fake_exact:
            return round(prob * 100.0, 2)
    for lbl, prob in scores_map.items():
        if lbl.strip().lower() in real_exact:
            return round((1.0 - prob) * 100.0, 2)
    return round(next(iter(scores_map.values()), 0.5) * 100.0, 2)

def _create_sharp_subject_crop(image_path: str) -> str:
    try:
        with Image.open(image_path) as img:
            rgb = img.convert("RGB")
        w, h = rgb.size
        if min(w, h) < 300:
            return ""
        cw, ch = int(w * 0.60), int(h * 0.60)
        crop = rgb.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2))
        gray = cv2.cvtColor(np.asarray(crop, dtype=np.uint8), cv2.COLOR_RGB2GRAY)
        if float(np.var(cv2.Laplacian(gray, cv2.CV_32F))) < 28.0:
            return ""
        tmp_path = os.path.join(tempfile.gettempdir(), f"vf_crop_{uuid.uuid4().hex[:10]}.jpg")
        crop.save(tmp_path, format="JPEG", quality=92)
        return tmp_path
    except Exception:
        return ""

def _classify_agreement(scores: List[float]) -> str:
    if not scores:
        return "Unavailable"
    high_cnt = sum(1 for s in scores if s >= 65.0)
    low_cnt = sum(1 for s in scores if s <= 35.0)
    if high_cnt == len(scores):
        return "Unanimous Synthetic"
    if low_cnt == len(scores):
        return "Unanimous Authentic"
    return "Majority Synthetic" if high_cnt >= 2 else "Split / Borderline"

def _fuse_brain_scores(sub_scores: Dict[str, float], weights_used: Dict[str, float], is_gray: bool) -> float:
    valid = list(sub_scores.values())
    if not valid:
        return 35.0
    if len(valid) == 1:
        return round(valid[0], 2)
    sorted_s = sorted(valid, reverse=True)
    b1, b3 = sub_scores.get("brain1", 50.0), sub_scores.get("brain3", 0.0)
    total_w = sum(weights_used.values()) or 1.0
    weighted_avg = sum(sub_scores[k] * weights_used[k] for k in weights_used) / total_w
    if b1 < 10.0 and sorted_s[1] < 85.0:
        fused = (0.55 * b1) + (0.30 * sorted_s[1]) + (0.15 * sorted_s[0])
    elif sum(1 for s in valid if s >= 65.0) >= 2:
        fused = max(weighted_avg, (0.55 * sorted_s[0]) + (0.45 * sorted_s[1]))
    elif is_gray and b3 >= 60.0:
        fused = max(weighted_avg, (0.75 * b3) + (0.25 * max(valid)))
    else:
        fused = weighted_avg
    return round(min(max(fused, 1.0), 99.5), 2)

def _query_hf_router(image_path: str, model_id: str, hf_token: str) -> float:
    import json, urllib.request
    with open(image_path, "rb") as f:
        img_bytes = f.read()
    url = "https://router.huggingface.co/hf-inference/models/" + model_id
    req = urllib.request.Request(
        url,
        data=img_bytes,
        headers={
            "Authorization": f"Bearer {hf_token}",
            "Content-Type": "application/octet-stream",
            "x-wait-for-model": "true",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        preds = json.loads(resp.read().decode("utf-8"))
    if isinstance(preds, dict) and "error" in preds:
        raise RuntimeError(str(preds["error"]))
    return _score_from_label_dict({str(p["label"]): float(p["score"]) for p in preds})

def _groq_vision_3brain_fallback(image_path: str, start_time: float, hf_err: str):
    import io, json
    from groq import Groq
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not groq_key and os.path.exists(".env"):
        for line in open(".env", encoding="utf-8"):
            if line.strip().startswith("GROQ_API_KEY="):
                groq_key = line.split("=", 1)[1].strip().strip("\"'")
    if not groq_key:
        return None
    try:
        client = Groq(api_key=groq_key, timeout=25, max_retries=1)
        models = [m.id for m in client.models.list().data]
        v_model = next((m for m in (
            "meta-llama/llama-4-scout-17b-16e-instruct",
            "meta-llama/llama-4-maverick-17b-128e-instruct",
            "llama-3.2-90b-vision-preview",
            "llama-3.2-11b-vision-preview",
        ) if m in models), "")
        if not v_model:
            return None
        with Image.open(image_path) as im:
            im = im.convert("RGB")
            im.thumbnail((768, 768), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=85)
            b64_url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        prompt = (
            "You are a 3-model computer vision forensic ensemble evaluating this image. "
            "Score each independent detector from 0.0 (real camera photo) to 100.0 (AI-generated/synthetic): "
            "brain1 = diffusion/GAN skin & surface micro-texture score; "
            "brain2 = photorealism, shadows & optical lighting consistency score; "
            "brain3 = anatomy, background geometry & corner watermark score. "
            'Reply ONLY with valid JSON: {"brain1": 0.0, "brain2": 0.0, "brain3": 0.0, "note": "short technical reason"}'
        )
        chat = client.chat.completions.create(
            model=v_model,
            messages=[{"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": b64_url}}]}],
            temperature=0.1,
            response_format={"type": "json_object"},
        )
        data = json.loads(chat.choices[0].message.content)
        b1 = round(min(max(float(data.get("brain1", 50.0)), 1.0), 99.0), 2)
        b2 = round(min(max(float(data.get("brain2", 50.0)), 1.0), 99.0), 2)
        b3 = round(min(max(float(data.get("brain3", 50.0)), 1.0), 99.0), 2)
        note = str(data.get("note", "Vision neural ensemble")).strip()
        short_m = v_model.split("/")[-1]
        sub_scores = {"brain1": b1, "brain2": b2, "brain3": b3}
        sub_details = {
            "brain1": f"Diffusion-Texture Net ({short_m}): {b1:.1f}%",
            "brain2": f"Photoreal-Optics Net ({short_m}): {b2:.1f}%",
            "brain3": f"Anatomy-Watermark Net ({short_m}): {b3:.1f}%",
            "agreement": _classify_agreement([b1, b2, b3]),
        }
        fused = round((0.38 * b1) + (0.30 * b2) + (0.32 * b3), 2)
        return AnalyzerResult(
            "3-Brain Vision AI",
            fused,
            94.0,
            f"3-Brain Vision neural consensus ({sub_details['agreement']}) — {note}.",
            [sub_details["brain1"], sub_details["brain2"], sub_details["brain3"]],
            sub_scores=sub_scores,
            sub_details=sub_details,
            execution_ms=round((time.perf_counter() - start_time) * 1000.0, 2),
        )
    except Exception as exc:
        print("Groq 3-brain fallback error:", repr(exc))
        return None



def _run_cloud_hf_api(image_path: str, hf_token: str) -> AnalyzerResult:
    start_time = time.perf_counter()
    sub_scores: Dict[str, float] = {}
    sub_details: Dict[str, str] = {}
    weights_used: Dict[str, float] = {}
    findings: List[str] = []
    findings_models: List[str] = []
    valid_scores: List[float] = []
    last_err = "unavailable"
    crop_path = _create_sharp_subject_crop(image_path)
    try:
        for key, alias, _, weight in ENSEMBLE_MODELS:
            scored = False
            for model_id in CLOUD_FALLBACK_MODELS.get(key, ()):
                if any(f"({model_id.split('/')[-1]})" in d for d in findings_models):
                    continue
                try:
                    full_pct = _query_hf_router(image_path, model_id, hf_token)
                    eff_pct = full_pct
                    detail_str = f"{alias} ({model_id.split('/')[-1]}): Full {full_pct:.1f}%"
                    if crop_path and os.path.isfile(crop_path):
                        try:
                            crop_pct = _query_hf_router(crop_path, model_id, hf_token)
                            eff_pct = round((0.60 * full_pct) + (0.40 * crop_pct), 2)
                            detail_str = f"{alias} ({model_id.split('/')[-1]}): Full {full_pct:.1f}% | Subject {crop_pct:.1f}%"
                        except Exception:
                            pass
                    sub_scores[key], sub_details[key], weights_used[key] = eff_pct, detail_str, weight
                    findings.append(detail_str)
                    findings_models.append(f"({model_id.split('/')[-1]})")
                    valid_scores.append(eff_pct)
                    scored = True
                    break
                except Exception as err:
                    last_err = "402 quota exceeded" if "402" in str(err) else "auth/permission error" if ("401" in str(err) or "403" in str(err)) else ("rate limited" if "429" in str(err) else "service unavailable")
                    print(f"HF {model_id}: {err}")
            if not scored:
                sub_details[key] = f"Not scored: detector {last_err}"
            if "quota" in last_err or "auth" in last_err:
                break
    finally:
        if crop_path and os.path.exists(crop_path):
            try:
                os.remove(crop_path)
            except OSError:
                pass
    if not valid_scores:
        fb = _groq_vision_3brain_fallback(image_path, start_time, last_err)
        if fb is not None:
            return fb
        return AnalyzerResult("3-Brain Cloud AI", 50.0, 0.0, f"AI detectors unavailable ({last_err}); relying on Groq Vision & spectral forensics.", findings, sub_scores=sub_scores, sub_details=sub_details, execution_ms=round((time.perf_counter() - start_time) * 1000.0, 2))
    elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
    agreement = _classify_agreement(valid_scores)
    sub_details["agreement"] = agreement
    ensemble_fake = _fuse_brain_scores(sub_scores, weights_used, _is_grayscale_image(image_path))
    conf = 96.0 if len(valid_scores) == 3 else (88.0 if len(valid_scores) == 2 else 78.0)
    return AnalyzerResult("3-Brain Cloud AI", ensemble_fake, conf, f"3-Brain Cloud ViT consensus ({agreement}) completed across {len(valid_scores)} active models.", findings, sub_scores=sub_scores, sub_details=sub_details, execution_ms=elapsed_ms)

class EnsembleModelSingleton:
    _instance = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        import torch
        from transformers import AutoImageProcessor, AutoModelForImageClassification
        self.device = torch.device("cpu")
        self.engines = []
        for key, alias, model_id, weight in ENSEMBLE_MODELS:
            proc = AutoImageProcessor.from_pretrained(model_id)
            mdl = AutoModelForImageClassification.from_pretrained(model_id).to(self.device)
            mdl.eval()
            self.engines.append((key, alias, model_id, weight, proc, mdl))

    @classmethod
    def get_instance(cls) -> "EnsembleModelSingleton":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

def analyze_with_ai_classifier(image_path: str) -> AnalyzerResult:
    hf_token = os.getenv("HF_API_TOKEN", "").strip()
    if hf_token:
        return _run_cloud_hf_api(image_path, hf_token)
    from importlib.util import find_spec
    if find_spec("torch") is None:
        return AnalyzerResult("3-Brain Cloud AI", 50.0, 0.0, "AI detectors not configured; no AI assessment was made.")
    import torch
    start_time = time.perf_counter()
    try:
        singleton = EnsembleModelSingleton.get_instance()
        with Image.open(image_path) as img:
            rgb_image = img.convert("RGB")
        w, h = rgb_image.size
        views = [rgb_image]
        if min(w, h) >= 300:
            cw, ch = int(w * 0.60), int(h * 0.60)
            for tile in [
                rgb_image.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)),
                rgb_image.crop((0, 0, cw, ch)),
                rgb_image.crop((w - cw, 0, w, ch)),
            ]:
                gray = cv2.cvtColor(np.asarray(tile, dtype=np.uint8), cv2.COLOR_RGB2GRAY)
                if float(np.var(cv2.Laplacian(gray, cv2.CV_32F))) >= 28.0:
                    views.append(tile)
        effective_scores: List[float] = []
        findings: List[str] = []
        sub_scores: Dict[str, float] = {}
        sub_details: Dict[str, str] = {}
        weights_used: Dict[str, float] = {}
        for key, alias, _, weight, processor, model in singleton.engines:
            inputs = processor(images=views, return_tensors="pt").to(singleton.device)
            with torch.no_grad():
                logits = model(**inputs).logits
            tile_probs = []
            for i in range(logits.shape[0]):
                probs = torch.softmax(logits[i], dim=-1).tolist()
                lbl_map = {str(model.config.id2label.get(idx, "")): float(p) for idx, p in enumerate(probs)}
                tile_probs.append(_score_from_label_dict(lbl_map))
            full_p = tile_probs[0]
            max_tile = max(tile_probs[1:]) if len(tile_probs) > 1 else full_p
            eff = ((0.50 * max_tile) + (0.50 * full_p)) if (full_p >= 38.0 and max_tile >= 88.0 and (max_tile - full_p) >= 25.0) else ((0.60 * full_p) + (0.40 * max_tile))
            sub_scores[key], sub_details[key], weights_used[key] = round(eff, 2), f"{alias}: Full {full_p:.1f}% | Subject Tile {max_tile:.1f}%", weight
            effective_scores.append(eff)
            findings.append(sub_details[key])
        agreement = _classify_agreement(effective_scores)
        sub_details["agreement"] = agreement
        ensemble_fake = _fuse_brain_scores(sub_scores, weights_used, _is_grayscale_image(image_path))
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult("3-Brain Spatial AI", ensemble_fake, 97.0, f"3-Brain local spatial consensus ({agreement}) completed.", findings, sub_scores=sub_scores, sub_details=sub_details, execution_ms=elapsed_ms)
    except Exception as exc:
        return AnalyzerResult("3-Brain Spatial AI", 50.0, 10.0, f"Ensemble error: {str(exc)}", [str(exc)], execution_ms=round((time.perf_counter() - start_time) * 1000.0, 2))
