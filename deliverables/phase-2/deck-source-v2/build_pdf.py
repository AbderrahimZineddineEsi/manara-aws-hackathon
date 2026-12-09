#!/usr/bin/env python3
"""Render Phase 2 HTML deck v2 to exact 5-page 16:9 widescreen PDF without overwriting v1."""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
HTML_PATH = HERE / "index.html"
OUT_PDF = HERE.parent / "Dar-Al-Oud_Always-Open_Phase2_deck_v2.pdf"


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(HTML_PATH.as_uri(), wait_until="networkidle")
        page.emulate_media(media="print")
        page.pdf(
            path=str(OUT_PDF),
            width="1280px",
            height="720px",
            margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
            print_background=True,
            prefer_css_page_size=True,
        )
        browser.close()
    print(f"Rendered PDF v2 via Playwright Chromium: {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
