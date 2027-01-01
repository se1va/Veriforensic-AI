"""Enterprise Security, Decompression Bomb, Rate-Limit & Retention Shield."""

import io
import re
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Deque, Dict, Tuple

from PIL import Image, UnidentifiedImageError

from veriforensic_ai.config import SETTINGS

# Prevent Decompression Bomb (Zip Bomb) RAM exhaustion attacks (Max 25 Megapixels)
Image.MAX_IMAGE_PIXELS = 51_000_000
MAX_SAFE_DIMENSION = 8700

# In-memory sliding-window rate limiter (Max 8 scans per 60 seconds per client session)
_RATE_WINDOW_SEC = 60.0
_MAX_SCANS_PER_WINDOW = 8
_CLIENT_REQUEST_LOG: Dict[str, Deque[float]] = defaultdict(deque)

def check_rate_limit(client_key: str, limit: int = _MAX_SCANS_PER_WINDOW) -> Tuple[bool, str]:
    """Enforce sliding-window rate limiting to prevent CPU/GPU inference abuse."""
    now = time.monotonic()
    history = _CLIENT_REQUEST_LOG[client_key]
    while history and (now - history[0]) > _RATE_WINDOW_SEC:
        history.popleft()

    if len(history) >= limit:
        wait_sec = int(_RATE_WINDOW_SEC - (now - history[0])) + 1
        return False, f"Rate limit reached (max {limit} scans/min). Try again in {wait_sec}s."

    history.append(now)
    return True, "OK"

def sanitize_filename(raw_filename: str) -> str:
    """Strip path traversal sequences and XML/HTML injection characters from filenames."""
    base = Path(raw_filename or "evidence_image.jpg").name
    cleaned = re.sub(r"[^a-zA-Z0-9._\- ]", "_", base).strip()
    return cleaned[:100] or "evidence_image.jpg"

def validate_image_binary(file_bytes: bytes, declared_ext: str) -> Tuple[bool, str]:
    """Verify magic-byte signature, decompression bomb limits, and pixel decode integrity."""
    if not file_bytes or len(file_bytes) < 12:
        return False, "Rejected: File is empty or corrupted (< 12 bytes)."

    header = file_bytes[:12]
    is_jpeg = header.startswith(b"\xff\xd8\xff")
    is_png = header.startswith(b"\x89PNG\r\n\x1a\n")
    is_webp = header[:4] == b"RIFF" and header[8:12] == b"WEBP"

    if not (is_jpeg or is_png or is_webp):
        return (
            False,
            f"Security Alert: Spoofed file blocked! Binary header does not match JPG, PNG, or WEBP (extension '{declared_ext}' is fake).",
        )

    try:
        with Image.open(io.BytesIO(file_bytes)) as img:
            w, h = img.size
            if w > MAX_SAFE_DIMENSION or h > MAX_SAFE_DIMENSION:
                return False, f"Security Alert: Image dimensions ({w}x{h}) exceed safe {MAX_SAFE_DIMENSION}px ceiling."
            if img.format != "JPEG" and w * h > 25_000_000:
                return False, "Rejected: PNG/WEBP images are limited to 25 megapixels."
            img.draft("RGB", (1024, 1024))
            img.load()
    except Image.DecompressionBombError:
        return False, "Security Alert: Decompression bomb payload blocked."
    except (UnidentifiedImageError, OSError, Exception) as exc:
        return False, f"Rejected: Corrupted or unreadable image data ({str(exc)})."

    return True, "OK"

def cleanup_expired_artifacts(max_age_hours: int = 24) -> int:
    """Purge generated heatmaps and PDFs older than max_age_hours to prevent disk exhaustion."""
    if not SETTINGS.OUTPUT_DIR.exists():
        return 0
    cutoff = time.time() - (max_age_hours * 3600)
    removed = 0
    for item in SETTINGS.OUTPUT_DIR.iterdir():
        try:
            if item.is_file() and item.stat().st_mtime < cutoff:
                item.unlink()
                removed += 1
        except OSError:
            continue
    return removed
