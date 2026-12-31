import os
"""
2D Fast Fourier Transform (FFT) Frequency Spectrum Analyzer for VeriForensic AI.

Reveals periodic grid artifacts, spectral peaks, and unnatural high-frequency
roll-off caused by neural upsampling layers in generative AI models.
"""

import time
from typing import List

import cv2
import numpy as np
from PIL import Image

from veriforensic_ai.config import SETTINGS
from veriforensic_ai.schemas import AnalyzerResult


def analyze_frequency_spectrum(image_path: str, scan_id: str) -> AnalyzerResult:
    """
    Transform image into centered 2D frequency spectrum and detect synthetic artifacts.

    Args:
        image_path: Path to the source image.
        scan_id: Unique forensic identifier for naming output spectrum plot.

    Returns:
        AnalyzerResult with spectral anomaly score and path to FFT spectrum image.
    """
    start_time = time.perf_counter()
    output_filename = f"{scan_id}_fft.jpg"
    output_full_path = SETTINGS.OUTPUT_DIR / output_filename
    web_path = f"{os.getenv('PUBLIC_API_URL', 'http://localhost:8000')}/{SETTINGS.UPLOAD_SUBDIR}/{output_filename}"

    try:
        with Image.open(image_path) as img:
            gray = np.asarray(img.convert("L"), dtype=np.float32)

        # Resize to standardized square resolution for scale-invariant frequency metrics
        resized = cv2.resize(gray, (512, 512), interpolation=cv2.INTER_AREA)

        # Apply Hann window to eliminate edge-discontinuity cross artifacts
        hann_1d = np.hanning(512)
        window_2d = np.outer(hann_1d, hann_1d)
        windowed = resized * window_2d

        # Compute centered 2D FFT log-magnitude spectrum
        fft_complex = np.fft.fft2(windowed)
        fft_shifted = np.fft.fftshift(fft_complex)
        magnitude_spectrum = 20.0 * np.log(np.abs(fft_shifted) + 1e-8)

        # Separate low-frequency structural core from outer high-frequency band
        cy, cx = 256, 256
        y_grid, x_grid = np.ogrid[:512, :512]
        radius_map = np.sqrt((x_grid - cx) ** 2 + (y_grid - cy) ** 2)
        cutoff_radius = 256.0 * SETTINGS.FFT_HIGH_FREQ_RADIUS_RATIO

        high_freq_mask = radius_map > cutoff_radius
        high_freq_values = magnitude_spectrum[high_freq_mask]

        hf_mean = float(np.mean(high_freq_values))
        hf_std = float(np.std(high_freq_values))
        # Periodic checkerboard spikes create sharp outliers (> 3.5 sigma above mean)
        spike_ratio = float(np.mean(high_freq_values > (hf_mean + 3.2 * hf_std)) * 100.0)

        # Normalize spectral anomaly score to 0-100 scale
        raw_score = (spike_ratio * 28.0) + max(0.0, (145.0 - hf_mean) * 0.65)
        fake_prob = min(max(raw_score, 8.0), 96.0)

        # Normalize spectrum to 0-255 and render using VIRIDIS scientific colormap
        norm_spec = cv2.normalize(magnitude_spectrum, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        spectrum_bgr = cv2.applyColorMap(norm_spec, cv2.COLORMAP_VIRIDIS)
        cv2.imwrite(str(output_full_path), spectrum_bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])

        findings: List[str] = [
            f"High-Frequency Spectral Energy Mean: {hf_mean:.2f} dB",
            f"Periodic Spectral Spike Density: {spike_ratio:.3f}%",
            "Centered 2D logarithmic magnitude spectrum computed with Hann windowing.",
        ]

        if fake_prob >= SETTINGS.FFT_ARTIFACT_THRESHOLD:
            summary = (
                "Anomalous high-frequency spectral spikes or unnatural roll-off detected, "
                "consistent with neural network upsampling kernels."
            )
        else:
            summary = (
                "Smooth 1/f radial spectral fall-off observed, characteristic of natural "
                "optical lens capture."
            )

        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult(
            analyzer_name="FFT Frequency Spectrum",
            fake_probability=round(fake_prob, 2),
            confidence=80.0,
            summary=summary,
            findings=findings,
            artifact_web_path=web_path,
            execution_ms=elapsed_ms,
        )

    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        return AnalyzerResult(
            analyzer_name="FFT Frequency Spectrum",
            fake_probability=30.0,
            confidence=15.0,
            summary=f"FFT spectrum analysis encountered an error: {str(exc)}",
            findings=["Frequency domain transform failed."],
            execution_ms=elapsed_ms,
        )
