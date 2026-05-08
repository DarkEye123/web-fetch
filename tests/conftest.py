import re
import os
import pytest

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures", "html")


def load_html(filename: str) -> str:
    path = os.path.join(FIXTURES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()


def html_to_plain_text(html: str) -> str:
    text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def html_to_mock_markdown(html: str) -> str:
    text = html_to_plain_text(html)
    if not text.startswith("#"):
        text = "# Mocked Markdown Output\n\n" + text
    return text.strip()


class MockLocator:
    def __init__(self):
        self.first = self

    def is_visible(self, timeout=None):
        return False


class MockElement:
    def __init__(self, html: str, tag: str = "DIV"):
        self._html = html
        self.tag = tag

    def inner_text(self):
        inner = re.sub(r"<[^>]+>", " ", self._html, flags=re.DOTALL).strip()
        return re.sub(r"\s+", " ", inner).strip()


class MockPage:
    def __init__(self, html: str):
        self._html = html

    def goto(self, url, wait_until=None, timeout=None):
        pass

    def inner_text(self, selector):
        if selector == "body":
            return html_to_plain_text(self._html)
        return ""

    def content(self):
        return self._html

    def evaluate(self, js_code):
        return html_to_mock_markdown(self._html)

    def query_selector(self, selector):
        if "main" in self._html or "article" in self._html:
            return MockElement("<main>main content</main>", "MAIN")
        return None

    def wait_for_load_state(self, state, timeout=None):
        pass

    def locator(self, selector):
        return MockLocator()

    def close(self):
        pass


class MockContext:
    def __init__(self, html: str):
        self._html = html

    def new_page(self):
        return MockPage(self._html)

    def close(self):
        pass


class MockBrowser:
    def __init__(self, html: str):
        self._html = html

    def new_context(self, **kwargs):
        return MockContext(self._html)

    def close(self):
        pass


class MockChromium:
    def __init__(self, html: str):
        self._html = html

    def launch(self, headless=None, args=None):
        return MockBrowser(self._html)


class MockPlaywright:
    def __init__(self, html: str):
        self._html = html
        self.chromium = MockChromium(html)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass


def _make_sync_playwright(html: str):
    mock = MockPlaywright(html)
    return lambda: mock


@pytest.fixture
def mock_playwright_product(mocker):
    html = load_html("product.html")
    mocker.patch("web_fetch.sync_playwright", _make_sync_playwright(html))
    yield


@pytest.fixture
def mock_playwright_article(mocker):
    html = load_html("article.html")
    mocker.patch("web_fetch.sync_playwright", _make_sync_playwright(html))
    yield


@pytest.fixture
def mock_playwright_bot_challenge(mocker):
    html = load_html("bot_challenge.html")
    mocker.patch("web_fetch.sync_playwright", _make_sync_playwright(html))
    yield
