# web-fetch

Fetch web pages using a headless browser (Playwright + Chromium) and return clean, semantic, LLM-friendly text. Designed for bot-protected sites where simple HTTP requests fail (e.g., 403).

## Purpose

- Provide a minimal, reliable “web-fetch” tool that:
  - Fetches a given URL using a real browser.
  - Returns clean, readable text suitable for LLM consumption.
  - Handles bot-protected or challenge-based sites (e.g., Cloudflare-style checks).
- Intended to be used via exec_shell_command in LLM-based systems (e.g., opencode, llama-server, or any AI harness).

## Architecture

- Entrypoint: web_fetch.py
- Fallback converter: dom_to_markdown.js
- Primary HTML-to-text converter: html2text (system utility)

Flow:
1. Launch headless Chromium via Playwright.
2. Navigate to the URL.
3. Wait briefly for challenge pages and bot checks.
4. Try to accept cookie/consent buttons.
5. Capture the fully rendered HTML.
6. Convert HTML to structured text using:
   - Primary: html2text.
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
- html2text (system utility; used as primary converter)

One-time setup (Linux):

1. Create and activate virtual environment (recommended):
   - python3 -m venv .venv
   - source .venv/bin/activate

2. Install Python dependencies:
   - pip install -r requirements.txt

3. Install Playwright browser:
   - playwright install chromium

4. Install html2text:
   - html2text is a required utility for converting HTML to readable text.
   - Recommended (via pip):
     - pip install html2text
   - Or via system package manager (examples):
     - Debian/Ubuntu: apt-get update && apt-get install -y html2text
     - Fedora: dnf install html2text
   - Confirm installation:
     - html2text -h
     - If recognized, it is installed correctly.

Usage:

- python3 web_fetch.py "<URL>"
- Example:
  - python3 web_fetch.py "https://example.com"

Exit codes:

- 0: success (text on stdout)
- 1: error or missing URL (message on stderr)

## Example system message for AI agents

You can use the following as a ready-to-paste “system message” or tool instruction for opencode, llama-server, or similar AI harnesses:

- You have a web-fetch tool that can read web pages.
- When you need to:
  - read a webpage,
  - check current information,
  - verify a URL's content,
  use this tool via exec_shell_command.
- Command (must match exactly):
  - python3 /root/projects/web-fetch/web_fetch.py "<URL>"
- Use double quotes around the URL.
- Only fetch URLs that are clearly relevant to the user's request.
- Use the returned text (stdout) as the page content.
- If the fetch fails or returns an error, tell the user briefly and explain what went wrong.
- Do not invent page content; rely only on what web_fetch.py outputs.

Example (internal; do not show to user):
- When you need info from a page:
  - Tool call: exec_shell_command("python3 /root/projects/web-fetch/web_fetch.py \"https://example.com\"")
  - Then reason based on the fetched text.

## Configuration (internal)

Currently configured (can be adjusted in web_fetch.py):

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
- Edit web_fetch.py directly (search for max_chars, timeouts, or user_agent).

## Fallback behavior

To remain robust:

- If html2text:
  - is missing, fails, times out, or returns only whitespace/control characters,
- The script falls back to:
  - Running dom_to_markdown.js in-page,
  - Or (if that also fails) falling back to page.inner_text("body").
- For very large pages (>4MB HTML), html2text is skipped and JS fallback is used directly.

This ensures the tool still works if html2text is unavailable or misbehaving.

## Known limitations

- Heavy JS-rendered or highly interactive pages may not fully load within current timeouts.
- Very strict bot protection (e.g., advanced fingerprinting) may still block; no advanced stealth/rotation.
- No specialized parsers for articles, product pages, or docs; behavior is generic but structured.
- Some marketing or repetitive UI text may still appear; it is reduced but not fully eliminated.

## Maintenance notes

- Do NOT convert this into a pure requests/BeautifulSoup tool: it fails on many protected sites.
- Do NOT remove Playwright or headless Chromium without re-verifying behavior on the same sites.
- dom_to_markdown.js should remain as a fallback converter unless replaced with an equivalent.
- html2text is critical for high-quality output:
  - Keep it installed.
  - Any changes to its usage (flags, mode) must preserve structured, LLM-friendly output.
  - ASCII mode (-ascii) must be kept to avoid encoding noise.
