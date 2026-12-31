"""
Centralized configuration and forensic thresholds for VeriForensic AI.

All scoring weights, model identifiers, file upload constraints, and filesystem
paths are defined here to ensure deterministic behavior across environments.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import FrozenSet, Tuple


@dataclass(frozen=True)
class ForensicConfig:
    """Immutable application configuration for image forensic analysis."""

    APP_NAME: str = "VeriForensic AI"
    APP_VERSION: str = "1.0.0"

    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    ASSETS_DIR: Path = BASE_DIR / "assets"
    UPLOAD_SUBDIR: str = "forensic_runs"
    OUTPUT_DIR: Path = BASE_DIR / "uploaded_files" / UPLOAD_SUBDIR

    MAX_FILE_SIZE_BYTES: int = 30 * 1024 * 1024
    ALLOWED_EXTENSIONS: FrozenSet[str] = frozenset({".jpg", ".jpeg", ".png", ".webp"})
    MAX_ANALYSIS_DIMENSION: int = 1024

    HF_MODEL_ID: str = "Organika/sdxl-detector"

    ELA_JPEG_QUALITY: int = 90
    ELA_AMPLIFICATION_SCALE: float = 18.0
    ELA_TAMPER_THRESHOLD: float = 32.0

    FFT_HIGH_FREQ_RADIUS_RATIO: float = 0.25
    FFT_ARTIFACT_THRESHOLD: float = 55.0

    NOISE_LAPLACIAN_THRESHOLD: float = 28.0

    WEIGHT_AI_CLASSIFIER: float = 0.45
    WEIGHT_ELA_ANALYSIS: float = 0.20
    WEIGHT_FFT_SPECTRUM: float = 0.15
    WEIGHT_NOISE_RESIDUAL: float = 0.10
    WEIGHT_METADATA_SIGNALS: float = 0.10

    VERDICT_FAKE_THRESHOLD: float = 65.0
    VERDICT_SUSPICIOUS_THRESHOLD: float = 38.0

    AI_SOFTWARE_KEYWORDS: Tuple[str, ...] = (
        "midjourney",
        "stable diffusion",
        "automatic1111",
        "comfyui",
        "dall-e",
        "firefly",
        "imagen",
        "flux",
        "novelai",
        "invokeai",
        "generative diffusion",
    )
    EDITING_SOFTWARE_KEYWORDS: Tuple[str, ...] = (
        "photoshop",
        "gimp",
        "lightroom",
        "snapseed",
        "picsart",
        "canva",
        "affinity",
        "pixelmator",
        "facetune",
    )


SETTINGS = ForensicConfig()
SETTINGS.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
