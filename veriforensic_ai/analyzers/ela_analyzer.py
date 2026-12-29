import os
"""
Error Level Analysis (ELA) Forensic Engine for VeriForensic AI.

Detects localized image tampering, object splicing, and airbrushing by comparing
original pixel compression levels against a known JPEG re-compression baseline.
"""

import io
import time
from typing import List

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageEnhance

from veriforensic_ai.config import SETTINGS
from veriforensic_ai.schemas import AnalyzerResult


def analyze_error_level(image_path: str, scan_id: str) -> AnalyzerResult:
    """
    Generate an amplified Error Level Analysis (ELA) tamper map and risk score.

    Args:
        image_path: Path to the source image.
        scan_id: Unique forensic identifier for naming output heatmap artifacts.

    Returns:
        AnalyzerResult with fake probability score and path to the ELA heatmap.
    """
    start_time = time.perf_counter()
    output_filename = f"{scan_id}_ela.jpg"
    output_full_path = SETTINGS.OUTPUT_DIR / output_filename
    web_path = f"{os.getenv("PUBLIC_API_URL", "http://localhost:8000")}/{SETTINGS.UPLOAD_SUBDIR}/{output_filename}"

    try:
        with Image.open(image_path) as img:
            original_rgb = img.convert("RGB")

        # Re-compress image into an in-memory buffer at reference JPEG quality
        buffer = io.BytesIO()
        original_rgb.save(buffer, format="JPEG", quality=SETTINGS.ELA_JPEG_QUALITY)
        buffer.seek(0)
        recompressed_rgb = Image.open(buffer).convert("RGB")

        # Calculate absolute pixel-wise compression residual
        diff_image = ImageChops.difference(original_rgb, recompressed_rgb)
        diff_np = np.asarray(diff_image, dtype=np.float32)

        # Compute spatial statistics to detect localized high-error anomalies
        max_diff = float(np.max(diff_np))
        mean_diff = float(np.mean(diff_np))
        std_diff = float(np.std(diff_np))

        # High variance / localized bright spikes indicate pasted or altered regions
        hotspot_ratio = float(np.mean(diff_np > 18.0) * 100.0)
        raw_score = (std_diff * 3.8) + (hotspot_ratio * 2.2)
        fake_prob = min(max(raw_score, 5.0), 98.0)

        # Render false-color INFERNO heatmap for clear visual forensic inspection
        amplified = np.clip(diff_np * SETTINGS.ELA_AMPLIFICATION_SCALE, 0, 255).astype(np.uint8)
        gray_residual = cv2.cvtColor(amplified, cv2.COLOR_RGB2GRAY)
        heatmap_bgr = cv2.applyColorMap(gray_residual, cv2.COLORMAP_INFERNO)
        cv2.imwrite(str(output_full_path), heatmap_bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])

        findings: List[str] = [
            f"Mean Compression Residual: {mean_diff:.2f} | Peak Residual: {max_diff:.1f}",
            f"Compression Variance (StdDev): {std_diff:.2f}",
            f"High-Error Tamper Hotspot Coverage: {hotspot_ratio:.2f}%",
        ]

        if fake_prob >= SETTINGS.ELA_TAMPER_THRESHOLD:
            summary = (
                "Non-uniform compression residuals detected; localized regions exhibit "
                "inconsistent JPEG quantization typical of splicing or retouching."
            )
        else:
            summary = (
                "Uniform compression error distribution across the frame; no obvious "
                "localized splicing boundaries detected."
            )

        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult(
            analyzer_name="Error Level Analysis (ELA)",
            fake_probability=round(fake_prob, 2),
            confidence=84.0,
            summary=summary,
            findings=findings,
            artifact_web_path=web_path,
            execution_ms=elapsed_ms,
        )

    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult(
            analyzer_name="Error Level Analysis (ELA)",
            fake_probability=25.0,
            confidence=15.0,
            summary=f"ELA computation encountered an error: {str(exc)}",
            findings=["Unable to compute JPEG quantization differential."],
            execution_ms=elapsed_ms,
        )
