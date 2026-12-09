#!/usr/bin/env python3
"""Render Phase 2 HTML deck to exact 5-page 16:9 widescreen PDF."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
HTML_PATH = HERE / "index.html"
OUT_PDF = HERE.parent / "Dar-Al-Oud_Always-Open_Phase2_deck.pdf"


def build_with_playwright() -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        print(f"Playwright import unavailable: {e}")
        return False

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.goto(HTML_PATH.as_uri(), wait_until="load")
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
        print(f"Rendered PDF via Playwright Chromium: {OUT_PDF}")
        return True
    except Exception as e:
        print(f"Playwright render failed ({e}), falling back to WeasyPrint...")
        return False


def build_with_weasyprint() -> bool:
    import weasyprint

    weasyprint.HTML(filename=str(HTML_PATH), base_url=str(HERE)).write_pdf(str(OUT_PDF))
    print(f"Rendered PDF via WeasyPrint: {OUT_PDF}")
    return True


if __name__ == "__main__":
    if "--weasyprint" in sys.argv:
        build_with_weasyprint()
    elif not build_with_playwright():
        build_with_weasyprint()
