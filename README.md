# web-fetch

Fetch web pages using a headless browser (Playwright + Chromium) and return clean, semantic, LLM-friendly text. Designed for bot-protected sites where simple HTTP requests fail (e.g., 403).

## Purpose

- Provide a minimal, reliable “web-fetch” tool that:
  - Fetches a given URL using a real browser.
  - Returns clean, readable text suitable for LLM consumption.
  - Handles bot-protected or challenge-based sites (e.g., Cloudflare-style checks).
- Intended to be used via exec_shell_command in LLM-based systems (e.g., llama-server).

## Architecture

- Single entrypoint: web-fetch.py
- External converter script: dom_to_markdown.js (used as fallback)
- System tool: html2text (used as primary HTML-to-text converter)

Flow:
1. Launch headless Chromium via Playwright.
2. Navigate to the URL.
3. Wait briefly for challenge pages and bot checks.
4. Try to accept cookie/consent buttons.
5. Capture the fully rendered HTML.
6. Convert HTML to structured text using:
   - Primary: html2text (system binary).
   - Fallback 1: dom_to_markdown.js (custom JS-to-Markdown).
   - Fallback 2: plain body text.
7. Normalize output (newlines, control chars).
8. Truncate if over limit (default 150,000 chars).
9. Print result to stdout; errors to stderr.

## Output format

The output is LLM-optimized, not raw HTML:

- Preserves:
  - Headings (as Markdown-style headings)
  - Paragraphs
  - Lists (bulleted/numbered)
  - Links (as [text](url))
  - Tables (as Markdown tables)
  - Image alt text
- Cleans:
  - Scripts, styles, metadata
  - Most navigation / footer noise
  - Repeated UI/button text (e.g., “Do košíku”, “Buy now”, “Ihned k odběru”, etc.)
- Structures:
  - Related/recommended products into a concise section.

The result is structured, readable text that:
- Is easier for LLMs to parse than raw HTML.
- Still retains important semantic information (product info, warnings, dosage, etc.).

If content exceeds max_chars (150,000 by default), it is truncated and the string “\n[content truncated]” is appended.

## Environment and dependencies

Requirements:
- Python 3.9+
- playwright (Python package)
- Playwright Chromium browser
- html2text (system binary; used as primary converter)

One-time setup (Linux):

1. Create and activate virtual environment (recommended):
   - python3 -m venv .venv
   - source .venv/bin/activate

2. Install Python dependencies:
   - pip install -r requirements.txt

3. Install Playwright browser:
   - playwright install chromium

4. Ensure html2text is installed (example):
   - On some systems: pip install html2text (or via system package manager).
   - Confirm: html2text -help or similar.

Usage:

- python3 web-fetch.py "<URL>"
- Example:
  - python3 web-fetch.py "https://example.com"

Exit codes:

- 0: success (text on stdout)
- 1: error or missing URL (message on stderr)

## Integration with llama-server / LLM agents

Use via exec_shell_command in agent instructions:

- Command pattern:
  - python3 ~/projects/web-fetch/web-fetch.py "<URL>"
- Important:
  - Use the absolute path: ~/projects/web-fetch/web-fetch.py
  - Always quote the URL.
  - Tool output (stdout) is the fetched content.
  - Errors on stderr should be shown as tool errors.
- Example agent prompt snippet:
  - “To read web pages, run: python3 ~/projects/web-fetch/web-fetch.py \"URL\""

## Configuration (internal)

Currently configured (can be adjusted in web-fetch.py):

- max_chars (default): 150_000
  - Maximum characters returned before truncation.
- Browser settings:
  - Headless: True
  - Custom user-agent (desktop Chrome)
  - Viewport: 1366x768
  - Locale: cs-CZ
- Timeouts:
  - Navigation timeout: 30 seconds
  - Challenge/networkidle wait: 20 seconds

To change:
- Edit web-fetch.py directly (search for max_chars, timeouts, or user_agent).

## Fallback behavior

To remain robust:

- If html2text:
  - is missing, fails, times out, or returns very short output,
- The script falls back to:
  - Running dom_to_markdown.js in-page,
  - Or (if that also fails) falling back to page.inner_text("body").

This ensures the tool still works if one converter is unavailable or misbehaving.

## Known limitations

- Heavy JS-rendered or highly interactive pages may not fully load within current timeouts.
- Very strict bot protection (e.g., advanced fingerprinting) may still block; no advanced stealth/rotation.
- No specialized parsers for articles, product pages, or docs; behavior is generic but structured.
- Some marketing or repetitive UI text may still appear; it is reduced but not fully eliminated.

## Maintenance notes

- Do NOT convert this into a pure requests/BeautifulSoup tool: it fails on many protected sites.
- Do NOT remove Playwright or headless Chromium without re-verifying behavior on the same sites.
- dom_to_markdown.js should remain as a fallback converter unless replaced with an equivalent.
- Any changes to html2text usage (e.g., flags) should ensure:
  - Output remains structured and LLM-friendly.
  - ASCII mode (-ascii) is kept to avoid encoding noise.
