#!/usr/bin/env python3
"""
web-fetch.py - Fetch a URL with Playwright and return clean, semantic, LLM-friendly text.

Usage:
    python3 web-fetch.py "<URL>"

Install (one-time):
    pip install playwright
    playwright install chromium
"""
import sys
import time
import os
import re
import subprocess
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DOM_MD_PATH = os.path.join(SCRIPT_DIR, "dom_to_markdown.js")

with open(DOM_MD_PATH, "r", encoding="utf-8") as f:
    DOM_TO_MARKDOWN_JS = f.read()


def fetch_url(url: str, max_chars: int = 150_000):
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-blink-features=Automation"],
        )
        try:
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/134.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1366, "height": 768},
                locale="cs-CZ",
            )

            page = context.new_page()

            # Navigate
            try:
                page.goto(url, wait_until="load", timeout=30_000)
            except PlaywrightTimeout:
                pass

            # Wait for challenge pages
            time.sleep(1.5)
            body_text = (page.inner_text("body") or "").lower()
            if any(kw in body_text for kw in ["checking your browser", "verifying", "cloudflare", "secure"]):
                try:
                    page.wait_for_load_state("networkidle", timeout=20_000)
                except PlaywrightTimeout:
                    pass

            # Accept cookies if present
            for selector in [
                "button:has-text(/accept|souhlas|ok|potvrdit|rozeumim/i)",
                "[data-testid*='accept']",
            ]:
                try:
                    btn = page.locator(selector).first
                    if btn.is_visible(timeout=1000):
                        btn.click(timeout=1000)
                        time.sleep(0.3)
                except Exception:
                    pass

            # Primary: use html2text on rendered HTML
            html = (page.content() or "").strip()
            text = ""
            if html:
                try:
                    proc = subprocess.run(
                        ["html2text", "-ascii"],
                        input=html,
                        text=True,
                        capture_output=True,
                        timeout=15,
                    )
                    if proc.returncode == 0 and len((proc.stdout or "").strip()) > 50:
                        text = proc.stdout.strip()
                except Exception:
                    text = ""

            # Fallback: custom JS-to-Markdown if html2text failed/missing
            if not text:
                try:
                    text = page.evaluate(DOM_TO_MARKDOWN_JS).strip()
                except Exception:
                    text = ""

            # Final fallback: plain body text
            if not text:
                text = (page.inner_text("body") or "").strip()

            markdown_text = text

            # Final normalization (safe for LLM)
            markdown_text = re.sub(r"\n{3,}", "\n\n", markdown_text)
            markdown_text = markdown_text.strip()

            # Truncate safely
            if len(markdown_text) > max_chars:
                markdown_text = markdown_text[:max_chars].rsplit(" ", 1)[0]
                markdown_text += "\n[content truncated]"

            context.close()
            return markdown_text
        finally:
            browser.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: web-fetch.py <URL>", file=sys.stderr)
        sys.exit(1)

    url = sys.argv[1].strip()

    try:
        result = fetch_url(url)
        print(result, end="")
    except Exception as e:
        print(f"Error: failed to fetch {url}: {e}", file=sys.stderr)
        sys.exit(1)
