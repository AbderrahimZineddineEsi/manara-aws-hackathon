#!/usr/bin/env python3
"""Render deliverables/phase-2/live-verification-and-scenarios.html to A4 landscape PDF via Playwright."""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
HTML_PATH = HERE / "live-verification-and-scenarios.html"
OUT_PDF = HERE / "live-verification-and-scenarios.pdf"


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        page.goto(HTML_PATH.as_uri(), wait_until="networkidle")
        page.emulate_media(media="print")
        page.pdf(
            path=str(OUT_PDF),
            format="A4",
            landscape=True,
            margin={"top": "8.5mm", "right": "9.5mm", "bottom": "9.5mm", "left": "9.5mm"},
            print_background=True,
            prefer_css_page_size=True,
            display_header_footer=False,
        )
        browser.close()
    print(f"Rendered {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
