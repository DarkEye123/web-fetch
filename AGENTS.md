# AGENTS.md - web-fetch

This is a standalone web-fetch tool for AI agents. It fetches web pages using a headless browser and returns clean, LLM-friendly text suitable for reasoning.

## Purpose

- Provide a simple, reliable “web fetch” tool that:
  - Fetches a URL using a real browser (Playwright + Chromium).
  - Handles bot-protected or challenge pages better than plain HTTP.
  - Returns structured, readable text optimized for LLM consumption.
- Designed to be used:
  - As a tool call via exec_shell_command in any AI harness (e.g., opencode, llama-server, custom agents).
  - As a drop-in web content reader instead of raw HTTP requests.

## Core behavior (what an agent must know)

- Command:
  - python3 /root/projects/web-fetch/web_fetch.py "<URL>"
- When to use:
  - Reading a webpage.
  - Verifying content at a URL.
  - Checking current information from the web.
- How to use:
  - Pass a single URL as the first argument.
  - Use double quotes around the URL.
  - Treat the tool’s stdout as the page content.
- Output:
  - Markdown-like, structured text (headings, paragraphs, lists, links, tables).
  - Cleans noise (scripts, styles, most navigation/footer, repeated buttons).
  - If longer than 150,000 characters, truncates and appends “[content truncated]”.
- Errors:
  - On failure, prints to stderr and exits with code 1.
  - If the tool fails:
    - Report a short explanation (e.g., “Failed to fetch page: timeout”) to the user.
    - Do not invent page content.

## Architecture (short)

- Entrypoint: web_fetch.py
  - Launches headless Chromium via Playwright.
  - Navigates to URL, waits for bot checks, clicks common consent buttons.
- Conversion:
  - Primary: html2text (system utility) for robust HTML-to-text conversion.
  - Fallback 1: dom_to_markdown.js (custom JS) executed in-page.
  - Fallback 2: plain body text if both fail.
- Safety:
  - Uses ASCII mode to avoid encoding noise.
  - For very large pages (>4MB HTML), skips html2text and uses JS fallback directly.

## Important constraints

Agents (and developers modifying this tool) must:

- Always call via the exact command above.
- Use its output as the authoritative page content; never guess or fabricate.
- Respect truncation:
  - Treat truncated output as partial; do not assume completeness.
- If changing implementation:
  - Keep:
    - Playwright + headless Chromium usage.
    - html2text as primary converter.
    - LLM-friendly, structured output.
  - Avoid:
    - Switching to a pure requests/BeautifulSoup solution (fails on protected sites).
    - Removing html2text or core fallbacks without re-validation.
