"""Dual-Mode 3-Brain AI Detector (Local PyTorch OR 95MB Cloud Inference API)."""

import os
import threading
import time
from typing import Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image

from veriforensic_ai.schemas import AnalyzerResult

ENSEMBLE_MODELS: Tuple[Tuple[str, str, str], ...] = (
    ("brain1", "Swin-384-HiRes", "haywoodsloan/ai-image-detector-deploy"),
    ("brain2", "SMOGY-Photoreal-AI", "smogy/SMOGY-Ai-images-detector"),
    ("brain3", "SigLIP-GenAI-v2", "Ateeqq/ai-vs-human-image-detector"),
)

def _is_grayscale_image(image_path: str) -> bool:
    img = cv2.imread(image_path)
    if img is None:
        return False
    b, g, r = cv2.split(img)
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

CLOUD_FALLBACK_MODELS: Dict[str, Tuple[str, ...]] = {
    "brain1": ("haywoodsloan/ai-image-detector-deploy", "Organika/sdxl-detector", "umm-maybe/AI-image-detector"),
    "brain2": ("smogy/SMOGY-Ai-images-detector", "umm-maybe/AI-image-detector", "dima806/deepfake_vs_real_image_detection"),
    "brain3": ("Ateeqq/ai-vs-human-image-detector", "dima806/deepfake_vs_real_image_detection", "Organika/sdxl-detector"),
}

def _run_cloud_hf_api(image_path: str, hf_token: str) -> AnalyzerResult:
    from huggingface_hub import InferenceClient

    start_time = time.perf_counter()
    client = InferenceClient(provider="hf-inference", token=hf_token)
    sub_scores: Dict[str, float] = {"brain1": 0.0, "brain2": 0.0, "brain3": 0.0}
    sub_details: Dict[str, str] = {}
    findings: List[str] = []
    valid_scores: List[float] = []

    for key, alias, _ in ENSEMBLE_MODELS:
        candidates = CLOUD_FALLBACK_MODELS.get(key, ())
        scored = False
        last_err = ""
        for model_id in candidates:
            try:
                preds = client.image_classification(image_path, model=model_id)
                label_map = {p.label: float(p.score) for p in preds}
                pct = _score_from_label_dict(label_map)
                sub_scores[key] = pct
                sub_details[key] = f"Cloud Neural Score: {pct:.1f}%"
                findings.append(f"{alias} (Cloud): {pct:.1f}%")
                valid_scores.append(pct)
                scored = True
                break
            except Exception as err:
                last_err = str(err)[:45]
        if not scored:
            sub_details[key] = f"Cloud fallback ({last_err})"

    if not valid_scores:
        return AnalyzerResult("3-Brain Cloud AI", 35.0, 40.0, "Cloud inference rate-limited; relying on ELA/Noise forensics.", findings, sub_scores=sub_scores, sub_details=sub_details, execution_ms=round((time.perf_counter() - start_time) * 1000, 2))

    sorted_s = sorted(valid_scores, reverse=True)
    if len(sorted_s) == 1:
        ensemble_fake = sorted_s[0]
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult("3-Brain Cloud AI", round(ensemble_fake, 2), 90.0, "Cloud neural analysis completed.", findings, sub_scores=sub_scores, sub_details=sub_details, execution_ms=elapsed_ms)
    b1 = sub_scores.get("brain1", 50.0)
    if b1 < 10.0 and sorted_s[1] < 85.0:
        ensemble_fake = (0.55 * b1) + (0.30 * sorted_s[1]) + (0.15 * sorted_s[0])
    elif sum(1 for s in valid_scores if s >= 65.0) >= 2:
        ensemble_fake = (0.55 * sorted_s[0]) + (0.45 * sorted_s[1])
    elif _is_grayscale_image(image_path) and sub_scores.get("brain3", 0.0) >= 60.0:
        ensemble_fake = max(sum(valid_scores) / len(valid_scores), 0.75 * sub_scores["brain3"] + 0.25 * max(valid_scores))
    else:
        ensemble_fake = sum(valid_scores) / len(valid_scores)

    elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
    return AnalyzerResult("3-Brain Cloud AI", round(ensemble_fake, 2), 95.0, "3-Brain Cloud Vision Transformer consensus completed.", findings, sub_scores=sub_scores, sub_details=sub_details, execution_ms=elapsed_ms)

class EnsembleModelSingleton:
    _instance = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        import torch
        from transformers import AutoImageProcessor, AutoModelForImageClassification

        self.device = torch.device("cpu")
        self.engines = []
        for key, alias, model_id in ENSEMBLE_MODELS:
            proc = AutoImageProcessor.from_pretrained(model_id)
            mdl = AutoModelForImageClassification.from_pretrained(model_id).to(self.device)
            mdl.eval()
            self.engines.append((key, alias, model_id, proc, mdl))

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
        sub_scores: Dict[str, float] = {"brain1": 0.0, "brain2": 0.0, "brain3": 0.0}
        sub_details: Dict[str, str] = {}

        for key, alias, _, processor, model in singleton.engines:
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
            eff = ((0.50 * max_tile) + (0.50 * full_p)) if (full_p >= 38.0 and max_tile >= 88.0 and (max_tile - full_p) >= 25.0) else ((0.85 * full_p) + (0.15 * max_tile))
            sub_scores[key] = round(eff, 2)
            sub_details[key] = f"Full: {full_p:.1f}% | Subject Tile: {max_tile:.1f}%"
            effective_scores.append(eff)
            findings.append(f"{alias}: Full {full_p:.1f}% | Subject {max_tile:.1f}%")

        sorted_eff = sorted(effective_scores, reverse=True)
        b1 = sub_scores.get("brain1", 50.0)
        if b1 < 10.0 and sorted_eff[1] < 85.0:
            ensemble_fake = (0.55 * b1) + (0.30 * sorted_eff[1]) + (0.15 * sorted_eff[0])
        elif sum(1 for s in effective_scores if s >= 65.0) >= 2:
            ensemble_fake = (0.55 * sorted_eff[0]) + (0.45 * sorted_eff[1])
        else:
            ensemble_fake = (0.25 * sorted_eff[0]) + (0.50 * sorted_eff[1]) + (0.25 * sorted_eff[-1])

        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult("3-Brain Spatial AI", round(ensemble_fake, 2), 97.0, "3-Brain local spatial consensus completed.", findings, sub_scores=sub_scores, sub_details=sub_details, execution_ms=elapsed_ms)
    except Exception as exc:
        return AnalyzerResult("3-Brain Spatial AI", 50.0, 10.0, f"Ensemble error: {str(exc)}", [str(exc)], round((time.perf_counter() - start_time) * 1000.0, 2))
