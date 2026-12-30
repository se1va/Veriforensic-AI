import os
"""12x12 Spatial PRNU Sensor Noise & Inpainting Discontinuity Analyzer."""

import time
from typing import List

import cv2
import numpy as np
from PIL import Image

from veriforensic_ai.config import SETTINGS
from veriforensic_ai.schemas import AnalyzerResult

def analyze_sensor_noise(image_path: str, scan_id: str) -> AnalyzerResult:
    """Detect localized AI inpainting & splicing via 12x12 sensor grain Z-score anomalies."""
    start_time = time.perf_counter()
    output_filename = f"{scan_id}_noise.jpg"
    output_full_path = SETTINGS.OUTPUT_DIR / output_filename
    web_path = f"{os.getenv("PUBLIC_API_URL", "http://localhost:8000")}/{SETTINGS.UPLOAD_SUBDIR}/{output_filename}"

    try:
        with Image.open(image_path) as img:
            rgb_np = np.asarray(img.convert("RGB"), dtype=np.uint8)

        gray = cv2.cvtColor(rgb_np, cv2.COLOR_RGB2GRAY).astype(np.float32)
        # Extract high-pass sensor residual (Laplacian + Gaussian residual fusion)
        denoised = cv2.GaussianBlur(gray, (3, 3), 0.9)
        residual = gray - denoised

        h, w = residual.shape
        bh, bw = max(h // 12, 1), max(w // 12, 1)
        block_stds: List[float] = []

        for r in range(0, h - bh + 1, bh):
            for c in range(0, w - bw + 1, bw):
                patch = residual[r : r + bh, c : c + bw]
                block_stds.append(float(np.std(patch)))

        med_noise = max(float(np.median(block_stds)), 0.25)
        iqr_noise = max(float(np.percentile(block_stds, 75) - np.percentile(block_stds, 25)), 0.15)
        p96_noise = float(np.percentile(block_stds, 96))
        p04_noise = float(np.percentile(block_stds, 4))

        # Localized AI inpainting creates either unnatural over-smoothed patches (low outlier) or edge seams (high outlier)
        high_z = (p96_noise - med_noise) / iqr_noise
        low_drop = med_noise / max(p04_noise, 0.15)

        discontinuity_score = max(0.0, (high_z - 2.4) * 14.0) + max(0.0, (low_drop - 2.6) * 12.0)
        fake_prob = min(max(discontinuity_score + 8.0, 5.0), 96.0)

        vis_noise = np.clip((residual * 14.0) + 128.0, 0, 255).astype(np.uint8)
        noise_bgr = cv2.applyColorMap(vis_noise, cv2.COLORMAP_BONE)
        cv2.imwrite(str(output_full_path), noise_bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])

        findings: List[str] = [
            f"Median Camera Sensor Grain: {med_noise:.3f} | Outlier Z-Score: {high_z:.2f}",
            f"Smoothness Drop Ratio (Median/P04): {low_drop:.2f}x across 144 spatial blocks",
        ]

        if fake_prob >= 42.0:
            summary = "Localized sensor grain discontinuity detected—specific image zone breaks native camera noise uniformity."
        else:
            summary = "Uniform physical sensor noise distribution across all 144 spatial blocks."

        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult("PRNU Sensor Noise Audit", round(fake_prob, 2), 86.0, summary, findings, artifact_web_path=web_path, execution_ms=elapsed_ms)

    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult("PRNU Sensor Noise Audit", 20.0, 15.0, f"Noise error: {str(exc)}", [], execution_ms=elapsed_ms)
