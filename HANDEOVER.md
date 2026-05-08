# web-fetch - Handover

Project: ~/projects/web-fetch

- Purpose:
  - Provide a minimal, reliable “web-fetch” tool that:
    - Fetches a given URL using a real browser (Playwright + Chromium).
    - Returns clean, readable text suitable for an LLM.
    - Handles bot-protected sites that block normal HTTP (e.g., 403).
  - Intended to be used by llama-server via exec_shell_command.

- Current architecture:
  - Single entrypoint: web-fetch.py
  - Uses Playwright (sync API) with headless Chromium.
  - Key behaviors:
    - Custom user-agent and viewport to reduce bot detection.
    - Short wait for challenge pages (Cloudflare-style checks).
    - Clicks cookie/consent buttons if detected.
    - Removes non-content elements (scripts, styles, nav, footer, banners).
    - Prefers main/article content where available.
    - Normalizes whitespace and cleans control characters.
    - Truncates output to 150_000 characters if necessary.
  - Output:
    - Stdout: page text.
    - Stderr: error messages (for easier integration).

- Environment and dependencies:
  - Requirements:
    - Python 3.9+
    - playwright (see requirements.txt)
    - Playwright Chromium browser
  - One-time setup (Linux):
    - pip install -r requirements.txt
    - playwright install chromium
  - Virtual environment:
    - Recommended, but not required.

- How to run:
  - Usage:
    - python3 web-fetch.py "<URL>"
  - Example:
    - python3 web-fetch.py "https://example.com"
  - Exit codes:
    - 0: success
    - 1: error or missing URL (message on stderr)

- Integration with llama-server:
  - Use via exec_shell_command in agent instructions:
    - Command pattern:
      - python3 ~/projects/web-fetch/web-fetch.py "<URL>"
    - Important:
      - Use absolute path ~/projects/web-fetch/web-fetch.py.
      - Always quote the URL.
      - Tool output (stdout) is used as fetched content.
      - Errors are on stderr and should be shown as tool errors.

- Current status:
  - Working:
    - Successfully fetches content from typical and bot-protected sites.
    - Returns clean text, not raw HTML.
    - Tested on drmax.cz and similar sites.
  - Codebase:
    - web-fetch.py is the final, committed version.
    - README.md exists with basic usage instructions (partially outdated wording).
    - .gitignore configured for Python/env files.

- Known limitations:
  - Heavy JS-rendered or highly interactive pages may not fully load.
  - Very strict bot protection may still block (rotating fingerprints/advanced stealth not implemented).
  - No specialized parsers for articles or product pages; relies on generic selectors.
  - README.md still says “HTML-inclusive” in one place; needs update to reflect clean text behavior.

- Next steps (recommended, if continued by someone else):
  - Fix README.md to accurately describe:
    - Clean text output behavior.
    - Truncation limit.
  - (Optional) Improve content filtering:
    - Exclude “related products”, “recommended”, “legal”, “footer” blocks when detectable.
  - (Optional) Add:
    - Simple smoke-test script or example commands in README.
    - Timeout/limits tuning for production use.
  - (Optional) Provide a ready-to-use agent prompt snippet for llama-server, e.g.:
    - “To read web pages, run: python3 ~/projects/web-fetch/web-fetch.py \"URL\"”

- Critical notes:
  - Do NOT change this into a pure requests/BeautifulSoup tool: it fails on protected sites.
  - Do NOT remove Playwright or headless Chromium without verifying behavior on the same sites.
