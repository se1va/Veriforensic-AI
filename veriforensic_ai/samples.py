"""In-Memory Forensic Sample Evidence Generator for One-Click Public Demos."""

import io
from typing import Tuple

import numpy as np
from PIL import Image, ImageDraw, PngImagePlugin

def generate_sample_evidence(sample_type: str) -> Tuple[bytes, str]:
    """Build deterministic demo imagery in RAM so first-time visitors can test immediately."""
    import os as _os
    custom_dir = _os.path.join("assets", "custom_samples")
    custom_map = {
        "real": (_os.path.join(custom_dir, "sample_real.jpg"), "Custom_Sample_Real_Photo.jpg"),
        "ai": (_os.path.join(custom_dir, "sample_ai.jpg"), "Custom_Sample_AI_Generated.jpg"),
        "edited": (_os.path.join(custom_dir, "sample_edited.jpg"), "Custom_Sample_Edited_Evidence.jpg"),
        "screenshot": (_os.path.join(custom_dir, "sample_edited.jpg"), "Custom_Sample_Edited_Evidence.jpg"),
    }
    if sample_type in custom_map and _os.path.isfile(custom_map[sample_type][0]):
        with open(custom_map[sample_type][0], "rb") as _cf:
            return _cf.read(), custom_map[sample_type][1]

    if sample_type == "real":
        rng = np.random.default_rng(42)
        # Natural camera-like gradient + realistic CMOS sensor noise grain
        y, x = np.mgrid[0:512, 0:512]
        r = np.clip((x * 0.35 + y * 0.25 + rng.normal(0, 4.5, (512, 512))), 0, 255).astype(np.uint8)
        g = np.clip((110 + y * 0.22 + rng.normal(0, 4.5, (512, 512))), 0, 255).astype(np.uint8)
        b = np.clip((175 - x * 0.18 + rng.normal(0, 4.5, (512, 512))), 0, 255).astype(np.uint8)
        img = Image.fromarray(np.stack([r, g, b], axis=-1), mode="RGB")
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=92)
        return buf.getvalue(), "Sample_Authentic_Camera_Capture.jpg"

    if sample_type == "ai":
        y, x = np.mgrid[0:512, 0:512]
        # Ultra-smooth synthetic harmonic pattern + embedded IPTC/XMP AI provenance tag
        r = (127 + 120 * np.sin(x / 18.0) * np.cos(y / 18.0)).astype(np.uint8)
        g = (127 + 120 * np.cos(x / 24.0)).astype(np.uint8)
        b = (140 + 110 * np.sin(y / 14.0)).astype(np.uint8)
        img = Image.fromarray(np.stack([r, g, b], axis=-1), mode="RGB")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("Credit", "Made with Google AI / Imagen")
        meta.add_text("Software", "Generative Diffusion Engine")
        buf = io.BytesIO()
        img.save(buf, format="PNG", pnginfo=meta)
        return buf.getvalue(), "Sample_AI_Generated_Artwork.png"

    # Default: "screenshot" (Doctored Payment Receipt with pasted cover-up patch)
    img = Image.new("RGB", (600, 420), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([30, 30, 570, 390], outline=(203, 213, 225), width=2)
    draw.text((55, 60), "INSTANT UPI PAYMENT RECEIPT", fill=(15, 23, 42))
    draw.text((55, 105), "Transaction ID: UTR948271645012", fill=(71, 85, 105))
    draw.text((55, 145), "Status: COMPLETED", fill=(22, 163, 74))
    # Simulate forged amount cover-up rectangle (#F3F4F6 off-white patch)
    draw.rectangle([50, 195, 360, 245], fill=(241, 242, 244))
    draw.text((60, 210), "Amount Paid: INR 85,000.00", fill=(15, 23, 42))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    return buf.getvalue(), "Sample_Doctored_Payment_Screenshot.jpg"
