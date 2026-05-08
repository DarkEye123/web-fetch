# AGENTS.md - web-fetch

This document describes how to use and maintain the web-fetch tool.

## Project overview

- Purpose:
  - Fetch web pages using a headless browser (Playwright + Chromium).
  - Return clean, semantic, LLM-friendly text suitable for consumption by LLMs.
  - Handle bot-protected sites where plain HTTP requests fail.
- Intended use:
  - Used via exec_shell_command in LLM agents (e.g., llama-server).
  - Called as a “web-fetch” tool to read and verify web content on demand.

## Core files

- web_fetch.py:
  - Main entrypoint; launches headless browser, fetches URL, runs conversion and fallbacks.
- dom_to_markdown.js:
  - Fallback DOM-to-Markdown script run inside the page if html2text fails or is skipped.
- requirements.txt:
  - Python dependencies (playwright, test tools, etc.).
- README.md:
  - Human-readable documentation, setup, and integration instructions.
- tests/:
  - Offline test suite (no network) using mocked Playwright and HTML fixtures.

## How to run

- Basic usage:
  - python3 /root/projects/web-fetch/web_fetch.py "<URL>"
- Requirements:
  - Python 3.9+
  - Playwright + Chromium
  - html2text utility (primary HTML-to-text converter)
- Install (one-time):
  - pip install -r requirements.txt
  - playwright install chromium
  - pip install html2text (or system package equivalent)

## How agents should use this tool

Use web_fetch when:
- Reading a webpage.
- Checking current information.
- Verifying content at a URL.

Rules:
- Always use this exact command:
  - python3 /root/projects/web-fetch/web_fetch.py "<URL>"
- Use double quotes around the URL.
- Only fetch URLs clearly relevant to the user’s request.
- Use the returned text as the page content.
- If it fails or returns an error, report a short explanation to the user.
- Never fabricate page content; rely solely on what web_fetch.py outputs.

Example (internal pattern; do not show to user):
- Tool call:
  - exec_shell_command("python3 /root/projects/web-fetch/web_fetch.py \"https://example.com\"")
- Then:
  - Reason using the fetched text as the authoritative page content.

## Behavior summary

- Converts HTML using:
  - Primary: html2text (structured, LLM-optimized).
  - Fallback 1: dom_to_markdown.js (in-page).
  - Fallback 2: page body text.
- Output:
  - Markdown-like, structured, readable text.
  - Truncated at 150,000 characters with “[content truncated]” if needed.
- Errors:
  - Logged to stderr with exit code 1 on failure.

## Important constraints

- Do not remove Playwright or headless Chromium without re-verifying behavior.
- Do not switch to a plain requests/BeautifulSoup-only solution.
- Do not remove html2text; it is critical for output quality.
- Any changes to conversion logic must maintain:
  - Clean, structured text suitable for LLMs.
  - Safe handling of large and complex pages.
