#!/usr/bin/env python3
"""Generate tightly cropped, red-annotated evidence PNGs for the Architecture Decision Record."""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "evidence-assets"
OUT.mkdir(parents=True, exist_ok=True)

FONT_PATH = "/usr/share/fonts/noto/NotoSans-Bold.ttf"
RED = (220, 38, 38, 255)        # #DC2626
RED_FILL = (220, 38, 38, 26)    # subtle highlight fill
WHITE = (255, 255, 255, 255)
SHADOW = (15, 23, 42, 95)


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_PATH, size)


def draw_rect(
    img: Image.Image,
    box: tuple[int, int, int, int],
    width: int = 3,
    radius: int = 6,
    fill=RED_FILL,
    outline=RED,
) -> None:
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    img.alpha_composite(overlay)


def draw_arrow(
    img: Image.Image,
    start: tuple[int, int],
    end: tuple[int, int],
    width: int = 3,
    head_len: int = 13,
    head_w: int = 9,
    color=RED,
) -> None:
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    sx, sy = start
    ex, ey = end
    angle = math.atan2(ey - sy, ex - sx)
    lx = ex - (head_len - 2) * math.cos(angle)
    ly = ey - (head_len - 2) * math.sin(angle)
    d.line([(sx, sy), (lx, ly)], fill=WHITE, width=width + 3)
    d.line([(sx, sy), (lx, ly)], fill=color, width=width)
    p1 = (ex, ey)
    p2 = (
        ex - head_len * math.cos(angle) + (head_w / 2) * math.sin(angle),
        ey - head_len * math.sin(angle) - (head_w / 2) * math.cos(angle),
    )
    p3 = (
        ex - head_len * math.cos(angle) - (head_w / 2) * math.sin(angle),
        ey - head_len * math.sin(angle) + (head_w / 2) * math.cos(angle),
    )
    d.polygon([p1, p2, p3], fill=color, outline=WHITE)
    img.alpha_composite(overlay)


def draw_label(
    img: Image.Image,
    xy: tuple[int, int],
    text: str,
    size: int = 18,
    anchor: str = "lt",
    bg=RED,
    fg=WHITE,
    pad_x: int = 10,
    pad_y: int = 5,
) -> tuple[int, int, int, int]:
    """Draw a high-contrast rounded callout label badge and return its bounding box."""
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    f = font(size)
    bbox = d.multiline_textbbox((0, 0), text, font=f, spacing=3)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    bw = tw + pad_x * 2
    bh = th + pad_y * 2

    x, y = xy
    if "r" in anchor:
        x = x - bw
    elif anchor[0] == "m":
        x = x - bw // 2
    if "b" in anchor:
        y = y - bh
    elif len(anchor) > 1 and anchor[1] == "m":
        y = y - bh // 2

    x = max(4, min(img.size[0] - bw - 4, int(x)))
    y = max(4, min(img.size[1] - bh - 4, int(y)))

    d.rounded_rectangle((x + 2, y + 3, x + bw + 2, y + bh + 3), radius=7, fill=SHADOW)
    d.rounded_rectangle((x - 1, y - 1, x + bw + 1, y + bh + 1), radius=8, fill=WHITE)
    d.rounded_rectangle((x, y, x + bw, y + bh), radius=7, fill=bg)
    d.multiline_text(
        (x + pad_x - bbox[0], y + pad_y - bbox[1]),
        text,
        font=f,
        fill=fg,
        spacing=3,
    )
    img.alpha_composite(overlay)
    return (x, y, x + bw, y + bh)


def load_crop(rel_path: str, box: tuple[int, int, int, int]) -> Image.Image:
    im = Image.open(ROOT / rel_path).convert("RGBA")
    return im.crop(box)


def save_out(im: Image.Image, name: str, max_w: int = 1280) -> None:
    if im.size[0] > max_w:
        h = int(im.size[1] * (max_w / im.size[0]))
        im = im.resize((max_w, h), Image.Resampling.LANCZOS)
    out = OUT / name
    im.convert("RGB").save(out, optimize=True)
    print(f"Saved {name}: {im.size[0]}x{im.size[1]}")


def stack_vertical(top: Image.Image, bottom: Image.Image, gap: int = 10, bg=(241, 245, 249, 255)) -> Image.Image:
    w = max(top.size[0], bottom.size[0])
    if top.size[0] != w:
        top = top.resize((w, int(top.size[1] * (w / top.size[0]))), Image.Resampling.LANCZOS)
    if bottom.size[0] != w:
        bottom = bottom.resize((w, int(bottom.size[1] * (w / bottom.size[0]))), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (w, top.size[1] + gap + bottom.size[1]), bg)
    canvas.paste(top, (0, 0), top)
    canvas.paste(bottom, (0, top.size[1] + gap), bottom)
    return canvas


def main() -> None:
    # ------------------------------------------------------------------
    # E1: RAM Headroom (465/916 MiB) + MySQL 1142 PDPL PII Block (bonus/15.png)
    # ------------------------------------------------------------------
    e1 = load_crop("my-screenshots/bonus/15.png", (0, 224, 1080, 324))
    e1_pad = Image.new("RGBA", (1120, 196), (0, 0, 0, 255))
    e1_pad.paste(e1, (14, 14))
    draw_rect(e1_pad, (10, 20, 660, 77), width=3)
    draw_rect(e1_pad, (10, 81, 988, 120), width=3)
    b1 = draw_label(e1_pad, (705, 16), "465 / 916 MiB used (303 MiB free)\nt4g.nano (512 MiB) would OOM", size=17)
    draw_arrow(e1_pad, (b1[0], (b1[1] + b1[3]) // 2), (664, 48))
    b2 = draw_label(e1_pad, (20, 145), "PDPL hard boundary: 'adviser' reads 70-row view, blocked on raw orders (Error 1142)", size=17)
    draw_arrow(e1_pad, (380, b2[1]), (380, 122))
    save_out(e1_pad, "e01_ram_and_pii_block.png")

    # ------------------------------------------------------------------
    # E2: Auto Scaling 2->3->2 + Stop-a-Server Self-Heal (7/auto_scaler_terminating_success.png)
    # ------------------------------------------------------------------
    e2_raw = load_crop("my-screenshots/7/auto_scaler_terminating_success.png", (316, 420, 1875, 934))
    e2 = Image.new("RGBA", (e2_raw.size[0], e2_raw.size[1] + 58), (255, 255, 255, 255))
    e2.paste(e2_raw, (0, 0))
    draw_rect(e2, (12, 114, 1545, 366), width=4)
    draw_rect(e2, (12, 372, 1545, 508), width=4)
    l1 = draw_label(e2, (1535, 16), "Ramadan Elasticity: Auto-scaled 2 -> 3 -> 2 (7 min 33 s)", size=22, anchor="rt")
    draw_arrow(e2, (1180, l1[3]), (1180, 112))
    l2 = draw_label(e2, (1150, 566), "Stop-a-Server Self-Heal: Terminated dead EC2 & launched replacement automatically", size=21, anchor="rb")
    draw_arrow(e2, (820, l2[1]), (820, 510))
    save_out(e2, "e02_asg_elasticity_and_selfheal.png")

    # ------------------------------------------------------------------
    # E3: Ramadan Peak Load Test (7/terminal_output.png)
    # ------------------------------------------------------------------
    e3 = load_crop("my-screenshots/7/terminal_output.png", (62, 140, 960, 520))
    draw_rect(e3, (156, 47, 495, 320), width=3)
    draw_rect(e3, (4, 344, 445, 370), width=3)
    l1 = draw_label(e3, (545, 115), "0 errors across all 18 windows\nSteady ~182 req/s & ~439 ms", size=19)
    draw_arrow(e3, (l1[0], (l1[1] + l1[3]) // 2), (499, 155))
    l2 = draw_label(e3, (505, 326), "53,137 HTTP 200 · 186.1 req/s", size=20)
    draw_arrow(e3, (l2[0], (l2[1] + l2[3]) // 2), (449, 357))
    save_out(e3, "e03_load_test_53k.png")

    # ------------------------------------------------------------------
    # E4: Stop-a-Server Recovery — Surviving Node -> New Replacement Joins (6/terminal_4_back_to_two.png)
    # ------------------------------------------------------------------
    e4 = load_crop("my-screenshots/6/terminal_4_back_to_two.png", (62, 260, 940, 636))
    draw_rect(e4, (4, 3, 520, 149), width=3)
    draw_rect(e4, (4, 153, 520, 368), width=3)
    l1 = draw_label(e4, (555, 48), "100% HTTP 200 on surviving\nnode (ip-10-0-47-88)", size=18)
    draw_arrow(e4, (l1[0], (l1[1] + l1[3]) // 2), (524, 76))
    l2 = draw_label(e4, (555, 222), "New EC2 (ip-10-0-4-221)\njoins ALB at 02:24:08\n(2 min 27 s full recovery)", size=18)
    draw_arrow(e4, (l2[0], (l2[1] + l2[3]) // 2), (524, 255))
    save_out(e4, "e04_failover_recovery_terminal.png")

    # ------------------------------------------------------------------
    # E5: Google PageSpeed Insights Mobile Slow 4G (5/pagespeed_screenshot.png)
    # ------------------------------------------------------------------
    e5 = load_crop("my-screenshots/5/pagespeed_screenshot.png", (18, 252, 804, 908))
    draw_rect(e5, (165, 22, 248, 98), width=3)
    draw_rect(e5, (356, 22, 444, 98), width=3)
    draw_rect(e5, (400, 428, 635, 494), width=3)
    draw_rect(e5, (280, 632, 412, 654), width=3)
    l1 = draw_label(e5, (478, 118), "100/100 Perf & Best Practices", size=17)
    draw_arrow(e5, (490, l1[1]), (426, 100))
    l2 = draw_label(e5, (535, 520), "1.0 s LCP (< 2.5 s target)", size=17)
    draw_arrow(e5, (560, l2[1]), (520, 496))
    save_out(e5, "e05_pagespeed_mobile_100.png")

    # ------------------------------------------------------------------
    # E6: Origin Lock — Direct ALB Blocked vs. CloudFront HTTPS (bonus/12-2.png)
    # ------------------------------------------------------------------
    e6_crop = load_crop("my-screenshots/bonus/12-2.png", (62, 148, 1075, 305))
    e6 = Image.new("RGBA", (1040, 212), (30, 32, 34, 255))
    e6.paste(e6_crop, (14, 14))
    draw_rect(e6, (16, 52, 470, 70), width=3)
    draw_rect(e6, (16, 82, 175, 101), width=3)
    l1 = draw_label(e6, (520, 46), "Direct ALB bypass blocked (CF prefix list + header)", size=18)
    draw_arrow(e6, (l1[0], (l1[1] + l1[3]) // 2), (474, 61))
    l2 = draw_label(e6, (420, 128), "CloudFront HTTPS succeeds: HTTP/2 200", size=18)
    draw_arrow(e6, (l2[0], (l2[1] + l2[3]) // 2), (179, 92))
    save_out(e6, "e06_origin_lock_https.png")

    # ------------------------------------------------------------------
    # E7: Auto Photo Cache Refresh — S3 -> Lambda -> CloudFront Invalidations
    # ------------------------------------------------------------------
    e7_top = load_crop("my-screenshots/bonus/17-2.png", (100, 95, 1480, 425))
    draw_rect(e7_top, (24, 114, 638, 294), width=4)
    l1 = draw_label(e7_top, (760, 250), "S3 images/ upload triggers Lambda automatically", size=22)
    draw_arrow(e7_top, (l1[0], (l1[1] + l1[3]) // 2), (642, 215))

    e7_bot = load_crop("my-screenshots/bonus/17-1.png", (358, 332, 1810, 535))
    draw_rect(e7_bot, (16, 118, 1290, 195), width=4)
    l2 = draw_label(e7_bot, (1010, 18), "2 live CloudFront invalidations Completed (~5 s)", size=22)
    draw_arrow(e7_bot, (1080, l2[3]), (800, 116))

    e7 = stack_vertical(e7_top, e7_bot, gap=10)
    save_out(e7, "e07_s3_lambda_invalidation.png")

    # ------------------------------------------------------------------
    # E8: Multi-AZ Encrypted RDS MySQL 8.4.11 (10/dar_al_oud_db_configuration.png)
    # ------------------------------------------------------------------
    e8 = load_crop("my-screenshots/10/dar_al_oud_db_configuration.png", (305, 150, 1875, 815))
    draw_rect(e8, (402, 482, 625, 622), width=4)
    draw_rect(e8, (802, 96, 980, 218), width=4)
    draw_rect(e8, (1200, 82, 1525, 152), width=4)
    l1 = draw_label(e8, (1535, 535), "Synchronous Multi-AZ standby\n(automatic failover)", size=21, anchor="rm")
    draw_arrow(e8, (l1[0], (l1[1] + l1[3]) // 2), (629, 555))
    l2 = draw_label(e8, (1015, 255), "KMS Encrypted + Free Standard Monitoring", size=20)
    draw_arrow(e8, (1045, l2[1]), (945, 220))
    draw_arrow(e8, (1330, l2[1]), (1330, 155))
    save_out(e8, "e08_rds_multiaz_encrypted.png")

    # ------------------------------------------------------------------
    # E9: 3-AZ VPC with 0 NAT Gateways (bonus/11.png)
    # ------------------------------------------------------------------
    e9 = load_crop("my-screenshots/bonus/11.png", (330, 508, 1830, 935))
    draw_rect(e9, (396, 32, 725, 412), width=4)
    draw_rect(e9, (1110, 32, 1445, 178), width=4)
    l1 = draw_label(e9, (755, 360), "3 Public + 3 Private Subnets (3 AZs)", size=20)
    draw_arrow(e9, (l1[0], (l1[1] + l1[3]) // 2), (729, 365))
    l2 = draw_label(e9, (1115, 248), "IGW only -> 0 NAT Gateways\n(saves $29-$95/mo)", size=21)
    draw_arrow(e9, (1280, l2[1]), (1280, 182))
    save_out(e9, "e09_vpc_3az_zero_nat.png")

    # ------------------------------------------------------------------
    # E10: Zero-SSH 3-Tier Security Group Chain (bonus/13.png)
    # ------------------------------------------------------------------
    e10 = load_crop("my-screenshots/bonus/13.png", (12, 132, 820, 483))
    draw_rect(e10, (4, 4, 260, 118), width=3)
    draw_rect(e10, (4, 120, 260, 232), width=3)
    draw_rect(e10, (4, 234, 260, 348), width=3)
    l1 = draw_label(e10, (315, 28), "db-sg: TCP 3306 from app-sg ONLY\nCIDRs: [] (zero internet, zero SSH)", size=18)
    draw_arrow(e10, (l1[0], (l1[1] + l1[3]) // 2), (264, 58))
    l2 = draw_label(e10, (315, 148), "app-sg: TCP 80 from alb-sg ONLY\nCIDRs: [] (zero SSH / port 22)", size=18)
    draw_arrow(e10, (l2[0], (l2[1] + l2[3]) // 2), (264, 174))
    l3 = draw_label(e10, (315, 268), "alb-sg: TCP 80 from CloudFront\nPrefix List pl-3b927c52 ONLY", size=18)
    draw_arrow(e10, (l3[0], (l3[1] + l3[3]) // 2), (264, 294))
    save_out(e10, "e10_zero_ssh_sg_chain.png")

    # ------------------------------------------------------------------
    # E11: 6 Encrypted SSM Parameter Store SecureStrings (bonus/14.png)
    # ------------------------------------------------------------------
    e11 = load_crop("my-screenshots/bonus/14.png", (228, 312, 1690, 705))
    draw_rect(e11, (54, 112, 745, 366), width=4)
    l1 = draw_label(e11, (820, 200), "All 6 credentials encrypted as SecureString\n(zero passwords in code, Git, or EB console)", size=22)
    draw_arrow(e11, (l1[0], (l1[1] + l1[3]) // 2), (750, 238))
    save_out(e11, "e11_ssm_securestrings.png")

    # ------------------------------------------------------------------
    # E12: Least-Privilege IAM Inline Policy (bonus/19-2.png)
    # ------------------------------------------------------------------
    e12 = load_crop("my-screenshots/bonus/19-2.png", (270, 118, 1605, 758))
    draw_rect(e12, (52, 168, 835, 392), width=4)
    draw_rect(e12, (52, 412, 680, 566), width=4)
    l1 = draw_label(e12, (885, 225), "Reads ONLY 5 app secrets\n(excludes cloudfront-secret)", size=20)
    draw_arrow(e12, (l1[0], (l1[1] + l1[3]) // 2), (839, 275))
    l2 = draw_label(e12, (745, 455), "Publishes ONLY to 3 app topics\n(excludes critical alarm topic)", size=20)
    draw_arrow(e12, (l2[0], (l2[1] + l2[3]) // 2), (684, 488))
    save_out(e12, "e12_iam_least_privilege.png")

    # ------------------------------------------------------------------
    # E13: 5 CloudWatch Alarms (OK) + 4 Role-Separated SNS Topics
    # ------------------------------------------------------------------
    e13_top = load_crop("my-screenshots/bonus/16.png", (236, 232, 1895, 628))
    draw_rect(e13_top, (14, 138, 1645, 388), width=4)
    l1 = draw_label(e13_top, (980, 14), "5 custom alarms active & OK (incl. CloudFront 5xx >= 75% & scaling > 2)", size=22)
    draw_arrow(e13_top, (1240, l1[3]), (1240, 135))

    e13_bot = load_crop("my-screenshots/bonus/18.png", (345, 155, 1845, 428))
    draw_rect(e13_bot, (16, 118, 1485, 265), width=4)
    l2 = draw_label(e13_bot, (810, 14), "4 role-separated SNS topics (owner vs. Khalid)", size=22)
    draw_arrow(e13_bot, (980, l2[3]), (980, 115))

    e13 = stack_vertical(e13_top, e13_bot, gap=10)
    save_out(e13, "e13_cloudwatch_and_sns.png")

    # ------------------------------------------------------------------
    # E14: AWS Budgets Guardrail ($30 Cap, 0.00% Used) (9/aws_budgets.png)
    # ------------------------------------------------------------------
    e14 = load_crop("my-screenshots/9/aws_budgets.png", (300, 245, 1895, 455))
    draw_rect(e14, (20, 130, 1530, 178), width=4)
    l1 = draw_label(e14, (650, 12), "$30/mo sandbox cap · 4 Actual alerts (20/50/80/100%) · $0.00 used", size=22)
    draw_arrow(e14, (980, l1[3]), (980, 127))
    save_out(e14, "e14_aws_budgets.png")

    # ------------------------------------------------------------------
    # E15: Weekly Arabic AI Sales Adviser Email (2/adviser_email.png)
    # ------------------------------------------------------------------
    e15_raw = load_crop("my-screenshots/2/adviser_email.png", (435, 155, 1420, 822))
    e15 = Image.new("RGBA", (985, 728), (255, 255, 255, 255))
    e15.paste(e15_raw, (0, 0))
    draw_rect(e15, (65, 12, 745, 108), width=3)
    draw_rect(e15, (72, 518, 912, 662), width=3)
    l1 = draw_label(e15, (972, 136), "Delivered via SNS\n(Nova Pro + Guardrail v3)", size=18, anchor="rt")
    draw_arrow(e15, (l1[0], (l1[1] + l1[3]) // 2), (748, 84))
    l2 = draw_label(e15, (492, 720), "15% discount cap + owner approval required (human-in-the-loop)", size=18, anchor="mb")
    draw_arrow(e15, (492, l2[1]), (492, 664))
    save_out(e15, "e15_arabic_ai_adviser.png")

    # ------------------------------------------------------------------
    # E16: 8-Language Storefront (Zero app.py Edits) + Bedrock Guardrail v3 (3/3 Blocked)
    # ------------------------------------------------------------------
    e16_top = load_crop("my-screenshots/1/product_16_translation_arabic.png", (420, 62, 1535, 588))
    draw_rect(e16_top, (535, 168, 1085, 265), width=4)
    l1 = draw_label(e16_top, (555, 395), "210 Bedrock descriptions (8 langs)\nZero edits to app.py", size=22)
    draw_arrow(e16_top, (760, l1[1]), (760, 268))

    g_raw = load_crop("my-screenshots/4/cloudshell_guardrails_cropped.png", (0, 8, 893, 95))
    e16_bot = Image.new("RGBA", (1115, 132), (17, 17, 17, 255))
    e16_bot.paste(g_raw, (18, 16))
    draw_rect(e16_bot, (35, 43, 868, 97), width=3)
    l2 = draw_label(e16_bot, (1098, 22), "Guardrail v3:\n3/3 probes\nBLOCKED", size=18, anchor="rt")
    draw_arrow(e16_bot, (l2[0], (l2[1] + l2[3]) // 2), (872, 70))

    e16 = stack_vertical(e16_top, e16_bot, gap=10)
    save_out(e16, "e16_multilingual_and_guardrail.png")


if __name__ == "__main__":
    main()
