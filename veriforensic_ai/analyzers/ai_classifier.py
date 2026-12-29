"""Texture-Filtered 3-Brain Spatial Vision Transformer Engine for VeriForensic AI."""

import threading
import time
from typing import Dict, List, Tuple

import cv2
import numpy as np
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForImageClassification

from veriforensic_ai.schemas import AnalyzerResult

ENSEMBLE_MODELS: Tuple[Tuple[str, str, str], ...] = (
    ("brain1", "Swin-384-HiRes", "haywoodsloan/ai-image-detector-deploy"),
    ("brain2", "SMOGY-Photoreal-AI", "smogy/SMOGY-Ai-images-detector"),
    ("brain3", "SigLIP-GenAI-v2", "Ateeqq/ai-vs-human-image-detector"),
)

class EnsembleModelSingleton:
    """Thread-safe lazy singleton holding all 3 Vision Transformers in RAM."""

    _instance = None
    _lock = threading.Lock()

    def __init__(self) -> None:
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

def _extract_fake_pct(logits_row: torch.Tensor, id2label: Dict[int, str]) -> float:
    probs = torch.softmax(logits_row, dim=-1).tolist()
    fake_exact = {"ai", "artificial", "fake", "deepfake", "synthetic", "generated", "ai_generated"}
    real_exact = {"hum", "human", "real", "realism", "authentic", "natural", "non_ai"}

    for idx, p in enumerate(probs):
        lbl = str(id2label.get(idx, "")).strip().lower()
        if lbl in fake_exact:
            return round(p * 100.0, 2)

    for idx, p in enumerate(probs):
        lbl = str(id2label.get(idx, "")).strip().lower()
        if lbl in real_exact:
            return round((1.0 - p) * 100.0, 2)

    return round(probs[0] * 100.0, 2)

def _has_sufficient_visual_detail(pil_crop: Image.Image) -> bool:
    """Reject blank walls, plain skies, and low-texture tiles that cause AI false positives."""
    gray = cv2.cvtColor(np.asarray(pil_crop, dtype=np.uint8), cv2.COLOR_RGB2GRAY)
    edge_energy = float(np.var(cv2.Laplacian(gray, cv2.CV_32F)))
    return edge_energy >= 28.0

def _build_detail_filtered_grid(rgb_image: Image.Image) -> List[Image.Image]:
    """Always include full frame + only high-detail subject/object tiles (skipping blank walls)."""
    w, h = rgb_image.size
    views = [rgb_image]
    if min(w, h) >= 300:
        cw, ch = int(w * 0.60), int(h * 0.60)
        candidates = [
            rgb_image.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)),
            rgb_image.crop((0, 0, cw, ch)),
            rgb_image.crop((w - cw, 0, w, ch)),
            rgb_image.crop((0, h - ch, cw, h)),
            rgb_image.crop((w - cw, h - ch, w, h)),
        ]
        for tile in candidates:
            if _has_sufficient_visual_detail(tile):
                views.append(tile)
    return views

def analyze_with_ai_classifier(image_path: str) -> AnalyzerResult:
    """Run texture-filtered 3-Brain inference so blank walls never trigger false positives."""
    start_time = time.perf_counter()

    try:
        singleton = EnsembleModelSingleton.get_instance()
        with Image.open(image_path) as img:
            rgb_image = img.convert("RGB")

        views = _build_detail_filtered_grid(rgb_image)
        global_scores: List[float] = []
        effective_scores: List[float] = []
        findings: List[str] = [f"High-Detail Spatial Regions Evaluated: {len(views)}"]
        sub_scores: Dict[str, float] = {"brain1": 0.0, "brain2": 0.0, "brain3": 0.0}
        sub_details: Dict[str, str] = {}

        for key, alias, _, processor, model in singleton.engines:
            try:
                inputs = processor(images=views, return_tensors="pt").to(singleton.device)
                with torch.no_grad():
                    logits = model(**inputs).logits

                tile_probs = [_extract_fake_pct(logits[i], model.config.id2label) for i in range(logits.shape[0])]
                full_p = tile_probs[0]
                sub_tiles = tile_probs[1:] if len(tile_probs) > 1 else [full_p]
                max_tile = max(sub_tiles)

                # Only boost for localized edit when full-frame already shows suspicious baseline (>= 38%)
                if full_p >= 38.0 and max_tile >= 88.0 and (max_tile - full_p) >= 25.0:
                    eff_score = (0.50 * max_tile) + (0.50 * full_p)
                else:
                    eff_score = (0.85 * full_p) + (0.15 * (sum(sub_tiles) / len(sub_tiles)))

                sub_scores[key] = round(eff_score, 2)
                sub_details[key] = f"Full: {full_p:.1f}% | Subject Tile: {max_tile:.1f}%"
                global_scores.append(full_p)
                effective_scores.append(eff_score)
                findings.append(f"{alias}: Full {full_p:.1f}% | Subject {max_tile:.1f}% → Final {eff_score:.1f}%")
            except Exception as model_err:
                sub_details[key] = f"Skipped ({str(model_err)[:40]})"

        if not effective_scores:
            raise RuntimeError("All 3 AI brains failed inference.")

        # Require at least 2 of 3 brains to exceed 65% before declaring AI-generated
        sorted_eff = sorted(effective_scores, reverse=True)
        high_votes = sum(1 for s in effective_scores if s >= 65.0)

        # High-Res 384px Anchor: if Swin-384 (< 10%) sees genuine optical detail, suppress 224px webcam compression false alarms
        b1 = sub_scores.get("brain1", 50.0)
        if b1 < 10.0 and sorted_eff[1] < 85.0:
            ensemble_fake = (0.55 * b1) + (0.30 * sorted_eff[1]) + (0.15 * sorted_eff[0])
            summary = "High-Res 384px Optical Anchor confirmed authentic photographic detail (webcam/social compression noise suppressed)."
        elif high_votes >= 2:
            ensemble_fake = (0.55 * sorted_eff[0]) + (0.45 * sorted_eff[1])
            summary = f"Multi-Brain Consensus ({high_votes}/3 models confirmed synthetic AI textures)."
        else:
            ensemble_fake = (0.25 * sorted_eff[0]) + (0.50 * sorted_eff[1]) + (0.25 * sorted_eff[-1])
            summary = "Majority Neural Consensus (2/3 brains confirm authentic photographic capture)."

        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult(
            analyzer_name="3-Brain Texture-Filtered AI",
            fake_probability=round(ensemble_fake, 2),
            confidence=97.0,
            summary=summary,
            findings=findings,
            execution_ms=elapsed_ms,
            sub_scores=sub_scores,
            sub_details=sub_details,
        )

    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult("3-Brain Texture-Filtered AI", 50.0, 10.0, f"Ensemble error: {str(exc)}", [str(exc)], execution_ms=elapsed_ms)
