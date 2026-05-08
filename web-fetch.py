#!/usr/bin/env python3
"""
web-fetch-browser.py - Fetch a URL with Playwright (headless Chromium),
return clean, readable text.

Usage:
    python3 web-fetch-browser.py "<URL>"

Install (one-time):
    pip install playwright
    playwright install chromium
"""
import sys
import time
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout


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

            # Go to page, tolerate tricky bot protections
            try:
                page.goto(url, wait_until="load", timeout=30_000)
            except PlaywrightTimeout:
                # continue anyway, content may already be partially loaded
                pass

            # Wait briefly to let challenge pages resolve
            time.sleep(1.5)

            # If on a challenge page, wait for change
            body_text = (page.inner_text("body") or "").lower()
            if any(kw in body_text for kw in ["checking your browser", "verifying", "cloudflare", "secure"]):
                try:
                    page.wait_for_load_state("networkidle", timeout=20_000)
                except PlaywrightTimeout:
                    pass

            # Try to click common consent buttons
            for selector in ["button:has-text(/accept|souhlas|ok|potvrdit|rozeumim/i)", "[data-testid*='accept']"]:
                try:
                    btn = page.locator(selector).first
                    if btn.is_visible(timeout=1000):
                        btn.click(timeout=1000)
                        time.sleep(0.3)
                except Exception:
                    pass

            html = (page.content() or "").strip()
            text = " ".join(html.split())

            # Truncate safely
            if len(text) > max_chars:
                text = text[:max_chars].rsplit(" ", 1)[0]
                text += "\n[content truncated]"

            context.close()
            return text
        finally:
            browser.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: web-fetch-browser.py <URL>", file=sys.stderr)
        sys.exit(1)

    url = sys.argv[1].strip()

    try:
        result = fetch_url(url)
        print(result, end="")
    except Exception as e:
        print(f"Error: failed to fetch {url}: {e}", file=sys.stderr)
        sys.exit(1)
