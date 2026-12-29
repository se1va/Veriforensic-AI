"""Strongly-typed data contracts for VeriForensic AI forensic pipelines."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional

class VerdictCategory(str, Enum):
    """Clear, public-friendly forensic classification verdicts."""

    AUTHENTIC = "REAL — AUTHENTIC PHOTO"
    SUSPICIOUS = "FAKE / EDITED — AI-MODIFIED"
    SYNTHETIC = "FAKE — AI-GENERATED"

@dataclass
class AnalyzerResult:
    """Standardized output returned by each individual forensic module."""

    analyzer_name: str
    fake_probability: float
    confidence: float
    summary: str
    findings: List[str] = field(default_factory=list)
    sub_scores: Dict[str, float] = field(default_factory=dict)
    sub_details: Dict[str, str] = field(default_factory=dict)
    artifact_web_path: Optional[str] = None
    execution_ms: float = 0.0

@dataclass
class MetadataBreakdown:
    """Structured camera hardware and software provenance report."""

    has_exif: bool
    camera_make: str = "Unknown / Stripped"
    camera_model: str = "Unknown / Stripped"
    software_tag: str = "None Detected"
    capture_timestamp: str = "Unavailable"
    image_dimensions: str = "Unknown"
    color_space: str = "RGB"
    detected_flags: List[str] = field(default_factory=list)
    raw_tags: Dict[str, str] = field(default_factory=dict)

@dataclass
class ForensicReport:
    """Complete multi-layered forensic dossier for a single analyzed image."""

    scan_id: str
    original_filename: str
    sha256_hash: str
    file_size_kb: float
    created_at_utc: str = field(
        default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    )

    verdict: VerdictCategory = VerdictCategory.AUTHENTIC
    overall_fake_score: float = 0.0
    executive_summary: str = ""
    total_processing_ms: float = 0.0

    original_web_path: str = ""
    marked_web_path: str = ""
    marked_web_path: str = ""
    gradcam_web_path: str = ""
    ela_web_path: str = ""
    fft_web_path: str = ""
    noise_web_path: str = ""

    ai_result: Optional[AnalyzerResult] = None
    gradcam_result: Optional[AnalyzerResult] = None
    ela_result: Optional[AnalyzerResult] = None
    fft_result: Optional[AnalyzerResult] = None
    noise_result: Optional[AnalyzerResult] = None
    metadata_result: Optional[AnalyzerResult] = None
    metadata_details: Optional[MetadataBreakdown] = None
