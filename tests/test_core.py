import os
import base64
import pytest
from bs4 import BeautifulSoup
from unittest.mock import patch, MagicMock

# Adjust sys.path for tests
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.scraper import _is_ad_or_promo, check_session_expired, SessionExpiredError, ArticleExtractionError
from src.secrets_loader import load_storage_state_from_env

def test_is_ad_or_promo():
    html1 = '<p data-component="paragraph">Read more: This is an ad</p>'
    html2 = '<p data-component="paragraph">Listen to our podcast</p>'
    html3 = '<p data-component="paragraph">Sign up for the newsletter</p>'
    html_ok = '<p data-component="paragraph">The market went up today due to tech stocks.</p>'

    soup1 = BeautifulSoup(html1, 'html.parser')
    soup2 = BeautifulSoup(html2, 'html.parser')
    soup3 = BeautifulSoup(html3, 'html.parser')
    soup_ok = BeautifulSoup(html_ok, 'html.parser')

    assert _is_ad_or_promo(soup1.find('p')) is True
    assert _is_ad_or_promo(soup2.find('p')) is True
    assert _is_ad_or_promo(soup3.find('p')) is True
    assert _is_ad_or_promo(soup_ok.find('p')) is False

@pytest.mark.asyncio
async def test_check_session_expired():
    from unittest.mock import AsyncMock
    mock_page = AsyncMock()
    mock_page.content.return_value = "<html><body>Sign In</body></html>"

    # locator returns a sync mock but count is async
    locator_mock = MagicMock()
    locator_mock.count = AsyncMock(return_value=0)
    mock_page.locator = MagicMock(return_value=locator_mock)

    # Very short text, no Sign Out, has Sign In -> Expired
    with pytest.raises(SessionExpiredError):
        await check_session_expired(mock_page, "<html><body>Sign In<p>Short text</p></body></html>")

def test_load_storage_state():
    test_json = '{"cookies": [], "origins": []}'
    b64_str = base64.b64encode(test_json.encode('utf-8')).decode('utf-8')
    os.environ["TEST_B64_SECRET"] = b64_str

    output_path = "tests/test_storage_state.json"
    result = load_storage_state_from_env("TEST_B64_SECRET", output_path)

    assert result is True
    assert os.path.exists(output_path)
    with open(output_path, "r") as f:
        assert f.read() == test_json

    os.remove(output_path)

@pytest.mark.asyncio
async def test_scrape_extraction_logic():
    from src.scraper import scrape_market_wrap
    from unittest.mock import AsyncMock

    mock_context = AsyncMock()
    mock_page = AsyncMock()
    mock_article_page = AsyncMock()

    # Context will yield main page then article page
    mock_context.new_page.side_effect = [mock_page, mock_article_page]

    # Setup mock_page (Search results page)
    # No cloudflare challenge
    mock_page.title.return_value = "Search Results"
    mock_page.content.return_value = "<html><body></body></html>"

    # locator to find article link
    first_link_locator = MagicMock()
    first_link_locator.count = AsyncMock(return_value=1)
    first_link_locator.get_attribute = AsyncMock(return_value="/news/articles/2024-05-24/market-wrap")

    # We need mock_locator to act as both the initial return value and have a `.first` property that returns first_link_locator
    mock_locator = MagicMock()
    mock_locator.count = AsyncMock(return_value=1)
    mock_locator.first = first_link_locator
    # In async playwright, page.locator() returns a Locator which is synchronous, but its methods are async.
    # AsyncMock for page returns an AsyncMock for locator which makes it a coroutine. We need a MagicMock.
    mock_page.locator = MagicMock(return_value=mock_locator)

    # Setup mock_article_page (Article page)
    mock_article_page.title.return_value = "Bloomberg - Market Wrap"

    # Provide fake HTML for extraction. Need enough text to bypass the <500 char length check.
    long_text = "The market went up significantly today. " * 20
    fake_html = f"""
    <html>
        <body>
            <h1>Stocks Rise on Earnings Beat</h1>
            <time datetime="2024-05-24T12:00:00Z">May 24, 2024</time>
            <address>John Doe</address>
            <div data-component="article-body">
                <p data-component="paragraph">{long_text}</p>
                <p data-component="paragraph">Tech stocks led the rally.</p>
                <p data-component="paragraph">Read more: another article</p>
            </div>
            <!-- Prevent session expired error -->
            <button>Sign Out</button>
        </body>
    </html>
    """
    mock_article_page.content.return_value = fake_html

    # Also locator count for paywall check
    paywall_locator = MagicMock()
    paywall_locator.count = AsyncMock(return_value=0)
    mock_article_page.locator.return_value = paywall_locator

    # Mock stealth_async because playwright_stealth imports pkg_resources which fails with our mock setup/environment without it installed properly with older setup tools
    with patch('src.scraper.setup_page_stealth', new_callable=AsyncMock):
        # Run the extraction function
        result = await scrape_market_wrap(mock_context)

    assert result['title'] == "Stocks Rise on Earnings Beat"
    assert result['published_time'] == "2024-05-24T12:00:00Z"
    assert result['author'] == "John Doe"
    assert result['url'] == "https://www.bloomberg.com/news/articles/2024-05-24/market-wrap"

    # The ad "Read more:" should be filtered out
    assert long_text.strip() + "\n\nTech stocks led the rally." == result['content']
