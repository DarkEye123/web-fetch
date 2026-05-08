import sys
import subprocess
import pytest

sys.path.insert(0, "../")

from web_fetch import fetch_url


class TestBasicFetch:
    def test_product_page_returns_text(self, mock_playwright_product, mocker):
        mock_run = mocker.patch(
            "web_fetch.subprocess.run",
            return_value=subprocess.CompletedProcess(
                args=["html2text"],
                returncode=0,
                stdout="Converted product page text. This is a sufficiently long output to pass the html2text length check.",
                stderr="",
            ),
        )

        result = fetch_url("https://example.com/product")

        mock_run.assert_called()
        assert "Converted product page text" in result
        assert "[content truncated]" not in result

    def test_article_page_returns_text(self, mock_playwright_article, mocker):
        mocker.patch(
            "web_fetch.subprocess.run",
            return_value=subprocess.CompletedProcess(
                args=["html2text"],
                returncode=0,
                stdout="Converted article text with headings. This output is long enough to pass validation safely.",
                stderr="",
            ),
        )

        result = fetch_url("https://example.com/article")

        assert "Converted article text with headings" in result

    def test_bot_challenge_page_returns_text(self, mock_playwright_bot_challenge, mocker):
        mocker.patch(
            "web_fetch.subprocess.run",
            return_value=subprocess.CompletedProcess(
                args=["html2text"],
                returncode=0,
                stdout="Bot challenge page text. This output is long enough to pass validation safely.",
                stderr="",
            ),
        )

        result = fetch_url("https://example.com/bot-protected")

        assert "Bot challenge page text" in result


class TestHtml2textAndFallbacks:
    def test_uses_html2text_when_successful(self, mock_playwright_product, mocker):
        mock_run = mocker.patch(
            "web_fetch.subprocess.run",
            return_value=subprocess.CompletedProcess(
                args=["html2text"],
                returncode=0,
                stdout="HTML2TEXT PRIMARY OUTPUT. This is long enough to pass the length check.",
                stderr="",
            ),
        )

        fetch_url("https://example.com/product")

        mock_run.assert_called_once()

    def test_fallback_to_js_if_html2text_raises(self, mock_playwright_product, mocker):
        mocker.patch(
            "web_fetch.subprocess.run",
            side_effect=RuntimeError("html2text not found"),
        )

        result = fetch_url("https://example.com/product")

        assert "Mocked Markdown Output" in result

    def test_fallback_to_js_if_html2text_returns_too_short(self, mock_playwright_product, mocker):
        mocker.patch(
            "web_fetch.subprocess.run",
            return_value=subprocess.CompletedProcess(
                args=["html2text"],
                returncode=0,
                stdout="Too short",
                stderr="",
            ),
        )

        result = fetch_url("https://example.com/product")

        assert "Mocked Markdown Output" in result

    def test_fallback_to_body_if_js_fails(self, mock_playwright_product, mocker):
        mocker.patch(
            "web_fetch.subprocess.run",
            side_effect=RuntimeError("html2text error"),
        )

        from tests.conftest import MockPage
        original_evaluate = MockPage.evaluate

        def failing_evaluate(js_code):
            raise RuntimeError("JS evaluation failed")

        MockPage.evaluate = failing_evaluate

        try:
            # Should not raise; should fall back to body text
            result = fetch_url("https://example.com/product")
            assert len(result.strip()) > 0
        finally:
            MockPage.evaluate = original_evaluate


class TestTruncationAndNormalization:
    def test_truncation_respected(self, mock_playwright_product, mocker):
        long_text = "A " * 200_000

        mocker.patch(
            "web_fetch.subprocess.run",
            return_value=subprocess.CompletedProcess(
                args=["html2text"],
                returncode=0,
                stdout=long_text,
                stderr="",
            ),
        )

        result = fetch_url("https://example.com/product", max_chars=10_000)

        assert "[content truncated]" in result
        # Content before truncation tag must fit in max_chars
        base = result.split("[content truncated]")[0]
        assert len(base) <= 10_000


class TestCLIBehavior:
    def test_missing_url_exits_nonzero(self, mocker, monkeypatch):
        import runpy
        import os
        script_dir = os.path.dirname(os.path.abspath(__file__))
        script_path = os.path.abspath(os.path.join(script_dir, "..", "web_fetch.py"))
        monkeypatch.setattr(sys, "argv", ["web_fetch.py"])

        with pytest.raises(SystemExit) as exc_info:
            runpy.run_path(script_path, run_name="__main__")

        assert exc_info.value.code == 1

    def test_fetch_handles_internal_error_gracefully(self, mock_playwright_product, mocker):
        mocker.patch(
            "web_fetch.subprocess.run",
            side_effect=RuntimeError("unexpected error"),
        )

        result = fetch_url("https://example.com/broken")
        assert len(result.strip()) > 0
