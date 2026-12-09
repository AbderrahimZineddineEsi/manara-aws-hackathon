#!/usr/bin/env python3
"""Prepare privacy-clean, tightly framed screenshots for the Phase 2 deck."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
ASSETS = Path(__file__).resolve().parent / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

CROPS = [
    # (source_rel, dest_name, (left, top, right, bottom))
    (
        "my-screenshots/1/product_16_translation_arabic.png",
        "product_16_ar.png",
        (420, 58, 1520, 595),
    ),
    (
        "my-screenshots/2/adviser_email.png",
        "adviser_email_clean.png",
        (430, 158, 1340, 828),
    ),
    (
        "my-screenshots/4/cloudshell_guardrails_cropped.png",
        "guardrails_v3.png",
        (0, 5, 893, 109),
    ),
    (
        "my-screenshots/5/pagespeed_screenshot.png",
        "pagespeed_100.png",
        (22, 268, 798, 855),
    ),
    (
        "my-screenshots/6/store_after_card.png",
        "cart_after_failover.png",
        (415, 78, 1280, 485),
    ),
    (
        "my-screenshots/7/auto_scaler_terminating_success.png",
        "asg_activity_clean.png",
        (318, 535, 1465, 815),
    ),
    (
        "my-screenshots/9/aws_budgets.png",
        "budgets_clean.png",
        (305, 326, 1825, 428),
    ),
]

for src_rel, dest_name, box in CROPS:
    src = ROOT / src_rel
    im = Image.open(src)
    cropped = im.crop(box)
    out = ASSETS / dest_name
    cropped.save(out, optimize=True)
    print(f"{dest_name}: {cropped.size[0]}x{cropped.size[1]}")

# Copy architecture diagram without cropping
arch_src = ROOT / "deliverables/phase-2/architecture.png"
arch_im = Image.open(arch_src)
# Slight downscale to 2200px wide for crisp PDF without massive file size
w, h = arch_im.size
target_w = 2200
target_h = int(h * (target_w / w))
arch_im.resize((target_w, target_h), Image.Resampling.LANCZOS).save(
    ASSETS / "architecture.png", optimize=True
)
print(f"architecture.png: {target_w}x{target_h}")
