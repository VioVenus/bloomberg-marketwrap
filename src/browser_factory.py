import os
import random
import asyncio
from playwright.async_api import Browser, BrowserContext, async_playwright

CHROME_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"

async def create_stealth_context(browser: Browser, storage_state_path: str = None) -> BrowserContext:
    """Creates a stealthy Playwright context."""

    context_options = {
        "user_agent": CHROME_USER_AGENT,
        "viewport": {"width": 1440, "height": 900},
        "locale": "en-US",
        "timezone_id": "Asia/Taipei",
        "extra_http_headers": {
            "Accept-Language": "en-US,en;q=0.9"
        }
    }

    if storage_state_path and os.path.exists(storage_state_path):
        context_options["storage_state"] = storage_state_path

    context = await browser.new_context(**context_options)

    # Initialize playwright-stealth
    from playwright_stealth import stealth_async

    # We will need to apply stealth to each page created in this context.
    # A common approach is to hook into page creation, but playwright-stealth
    # needs to be applied per page. We'll return a wrapped context or a helper.

    return context

async def setup_page_stealth(page):
    from playwright_stealth import stealth_async
    await stealth_async(page)

async def random_delay(min_ms: int = 800, max_ms: int = 2000):
    """Wait for a random amount of time to simulate human behavior."""
    delay = random.uniform(min_ms / 1000, max_ms / 1000)
    await asyncio.sleep(delay)
