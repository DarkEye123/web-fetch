# web-fetch

Fetch web pages using a headless browser (Playwright + Chromium).
Designed to work on bot-protected sites where simple HTTP requests get 403.

Usage:
    python3 web-fetch.py "<URL>"

Requirements:
    - Python 3.9+
    - Playwright + Chromium (installed once)

Install (on a new system):

    # 1. Create and activate a virtual environment (recommended)
    python3 -m venv .venv
    source .venv/bin/activate

    # 2. Install Python dependencies
    pip install -r requirements.txt

    # 3. Install Playwright browser (Chromium)
    playwright install chromium

Run:

    source .venv/bin/activate
    python3 web-fetch.py "https://example.com"

Notes:
    - Uses headless Chromium to bypass basic bot protection.
    - Output is raw page text (HTML-inclusive). Adjust script if you need cleaner extraction.
