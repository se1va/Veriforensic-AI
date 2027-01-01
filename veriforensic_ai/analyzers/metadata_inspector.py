"""
EXIF, Hardware Telemetry & Provenance Metadata Inspector for VeriForensic AI.

Parses embedded EXIF, TIFF, and XMP headers to verify camera hardware signatures
and detect known generative AI or photo-manipulation software watermarks.
"""

import re
import time
from typing import Dict, List, Tuple

import exifread
from PIL import Image

from veriforensic_ai.config import SETTINGS
from veriforensic_ai.schemas import AnalyzerResult, MetadataBreakdown


def inspect_image_metadata(
    image_path: str,
) -> Tuple[AnalyzerResult, MetadataBreakdown]:
    """
    Extract and audit EXIF hardware telemetry and software generation signatures.

    Args:
        image_path: Path to the uploaded image file.

    Returns:
        Tuple containing the standardized AnalyzerResult and structured MetadataBreakdown.
    """
    start_time = time.perf_counter()

    try:
        with Image.open(image_path) as img:
            width, height = img.size
            color_mode = img.mode
            pil_info = {str(k): str(v) for k, v in img.info.items() if not isinstance(v, (bytes, bytearray, dict)) and "\\x00" not in str(v) and str(k).lower() not in ("exif", "icc_profile", "xmp", "photoshop")}

        raw_tags: Dict[str, str] = {}
        with open(image_path, "rb") as file_handle:
            exif_tags = exifread.process_file(file_handle, details=False)
            for tag_key, tag_val in exif_tags.items():
                raw_tags[str(tag_key)] = str(tag_val).strip()

        # Merge PIL text chunks (PNG parameters / XMP prompts often live here)
        for k, v in pil_info.items():
            if k not in raw_tags:
                raw_tags[f"ImageInfo:{k}"] = v[:300]

        has_exif = len(exif_tags) > 0
        camera_make = raw_tags.get("Image Make", "Unknown / Stripped")
        camera_model = raw_tags.get("Image Model", "Unknown / Stripped")
        software_tag = raw_tags.get("Image Software", pil_info.get("Software", "None Detected"))
        timestamp = raw_tags.get(
            "EXIF DateTimeOriginal",
            raw_tags.get("Image DateTime", "Unavailable"),
        )

        fields = ("image software", "image imagedescription", "image artist", "exif usercomment")
        corpus = " ".join(v for k, v in raw_tags.items()
                          if k.lower() in fields or (k.startswith("ImageInfo:") and k != "ImageInfo:exif")).lower()
        with open(image_path, "rb") as fh:
            blob = fh.read().lower()

        def hits(words):
            return [w for w in words if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", corpus)]

        detected_flags = []
        fake_prob = 35.0
        matched_ai = hits(SETTINGS.AI_SOFTWARE_KEYWORDS)
        matched_edit = hits(SETTINGS.EDITING_SOFTWARE_KEYWORDS)
        composite = b"compositewithtrainedalgorithmicmedia" in blob
        if b"trainedalgorithmicmedia" in blob and not composite:
            matched_ai.append("IPTC trainedAlgorithmicMedia")
        if any(k in pil_info for k in ("parameters", "prompt", "workflow")):
            matched_ai.append("embedded generation prompt")
        camera = camera_make != "Unknown / Stripped" and "EXIF DateTimeOriginal" in raw_tags and any(
            k in raw_tags for k in ("EXIF ExposureTime", "EXIF FNumber", "EXIF ISOSpeedRatings"))

        if matched_ai:
            fake_prob = 96.0
            detected_flags.append(f"CRITICAL: Generative AI signature found ({', '.join(matched_ai)}).")
        elif matched_edit or composite:
            fake_prob = 68.0
            detected_flags.append(f"WARNING: Editing signature found ({', '.join(matched_edit) or 'AI composite tag'}).")
        elif camera:
            fake_prob = 15.0
            detected_flags.append(f"Camera EXIF present ({camera_make} {camera_model}). EXIF can be forged.")
        else:
            detected_flags.append("INFO: Camera EXIF absent or incomplete. This is normal for forwarded images.")

        breakdown = MetadataBreakdown(
            has_exif=has_exif,
            camera_make=camera_make,
            camera_model=camera_model,
            software_tag=software_tag,
            capture_timestamp=timestamp,
            image_dimensions=f"{width} x {height} px",
            color_space=color_mode,
            detected_flags=detected_flags,
            raw_tags=dict(list(raw_tags.items())[:25]),
        )

        summary = detected_flags[0] if detected_flags else "Metadata header inspection completed."
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        result = AnalyzerResult(
            analyzer_name="EXIF & Provenance Metadata",
            fake_probability=round(fake_prob, 2),
            confidence=95.0 if (matched_ai or camera_make != "Unknown / Stripped") else 45.0,
            summary=summary,
            findings=detected_flags,
            execution_ms=elapsed_ms,
        )
        return result, breakdown

    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)
        fallback_breakdown = MetadataBreakdown(
            has_exif=False,
            detected_flags=[f"Metadata parser fallback: {str(exc)}"],
        )
        fallback_result = AnalyzerResult(
            analyzer_name="EXIF & Provenance Metadata",
            fake_probability=40.0,
            confidence=15.0,
            summary="Unable to parse binary metadata headers.",
            findings=fallback_breakdown.detected_flags,
            execution_ms=elapsed_ms,
        )
        return fallback_result, fallback_breakdown
