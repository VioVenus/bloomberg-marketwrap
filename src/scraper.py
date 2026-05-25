import asyncio
import os
import re
from datetime import datetime
from bs4 import BeautifulSoup
from src.browser_factory import setup_page_stealth, random_delay

class SessionExpiredError(Exception):
    pass

class CloudflareChallengeError(Exception):
    pass

class ArticleExtractionError(Exception):
    pass

async def handle_cloudflare_challenge(page):
    """
    Checks if Cloudflare challenge is present and waits for it to pass.
    """
    title = await page.title()
    body_content = await page.content()

    if "Just a moment" in title or "cf-challenge" in body_content or "challenge-running" in body_content:
        print("Cloudflare challenge detected. Waiting...")
        try:
            # Wait up to 30 seconds for the challenge to disappear
            # The title will change, or specific elements will disappear
            await page.wait_for_function(
                "() => document.title.indexOf('Just a moment') === -1 && document.body.innerHTML.indexOf('cf-challenge') === -1",
                timeout=30000
            )
            print("Cloudflare challenge passed automatically.")
            await random_delay(2000, 4000)
        except Exception:
            raise CloudflareChallengeError("Timeout waiting for Cloudflare challenge to pass.")

async def check_session_expired(page, content):
    """
    Check if the Bloomberg session has expired.
    """
    # Look for "Sign In" button, paywall meta tags, or short content
    page_content = await page.content()
    if "Sign In" in page_content and not "Sign Out" in page_content:
         # Naive check, might need refinement
         # Better to check for paywall elements
         locator = page.locator('[data-testid="paywall"]')
         paywall_elements = await locator.count()
         if paywall_elements > 0:
             raise SessionExpiredError("Paywall detected. Session likely expired.")

    # Check text length as a proxy for paywall if elements aren't clear
    soup = BeautifulSoup(content, 'html.parser')
    paragraphs = soup.find_all('p', attrs={'data-component': 'paragraph'})
    text = " ".join([p.get_text() for p in paragraphs])
    if len(text.split()) < 200: # Less than 200 words might indicate paywall truncation
         # But maybe market wraps are short? Usually they are longer.
         # Let's rely on specific paywall indicators or text length < 500 chars
         if len(text) < 500:
             raise SessionExpiredError(f"Article content too short ({len(text)} chars). Session likely expired or extraction failed.")

async def scrape_market_wrap(context) -> dict:
    page = await context.new_page()
    await setup_page_stealth(page)

    search_url = "https://www.bloomberg.com/search?query=market%20wrap"
    print(f"Navigating to {search_url}...")

    try:
        await page.goto(search_url, wait_until="domcontentloaded", timeout=45000)
    except Exception as e:
        print(f"Navigation timeout, retrying... ({e})")
        await random_delay(3000, 6000)
        await page.goto(search_url, wait_until="domcontentloaded", timeout=60000)

    # First navigation wait to let Cloudflare do its thing
    await asyncio.sleep(4)

    try:
        await handle_cloudflare_challenge(page)
    except CloudflareChallengeError:
        # Retry once
        print("Retrying navigation and challenge...")
        await random_delay(3000, 6000)
        await page.reload()
        await asyncio.sleep(5)
        await handle_cloudflare_challenge(page)

    # Wait for search results
    print("Waiting for search results...")
    try:
        await page.wait_for_selector('a[data-testid="story-package-card-headline"]', timeout=45000)
    except Exception:
        # Fallback selector if needed
        await page.wait_for_selector('.story-list-story a, article a', timeout=45000)

    await random_delay()

    # Get first result URL
    locator = page.locator('a[data-testid="story-package-card-headline"]')
    if await locator.count() == 0:
        locator = page.locator('.story-list-story a, article a')

    first_link_locator = locator.first

    if await first_link_locator.count() == 0:
        raise ArticleExtractionError("Could not find any article links in search results.")

    article_url = await first_link_locator.get_attribute('href')
    if not article_url:
        raise ArticleExtractionError("Found article link element, but no href attribute.")

    if article_url.startswith('/'):
        article_url = f"https://www.bloomberg.com{article_url}"

    print(f"Found article URL: {article_url}")

    # Navigate to article
    await random_delay(1500, 3000)
    article_page = await context.new_page()
    await setup_page_stealth(article_page)

    print(f"Navigating to article...")
    try:
        await article_page.goto(article_url, wait_until="domcontentloaded", timeout=45000)
    except Exception as e:
        print(f"Navigation timeout for article, retrying... ({e})")
        await random_delay(3000, 6000)
        await article_page.goto(article_url, wait_until="domcontentloaded", timeout=60000)

    await asyncio.sleep(4)

    try:
        await handle_cloudflare_challenge(article_page)
    except CloudflareChallengeError:
         # Retry once for article
        print("Retrying article navigation and challenge...")
        await random_delay(3000, 6000)
        await article_page.reload()
        await asyncio.sleep(5)
        await handle_cloudflare_challenge(article_page)

    # Wait for article content
    try:
        await article_page.wait_for_selector('article, [data-component="article-body"]', timeout=30000)
    except Exception:
        pass # Try to extract anyway

    content = await article_page.content()
    await check_session_expired(article_page, content)

    # Extract data using BeautifulSoup
    soup = BeautifulSoup(content, 'html.parser')

    # Title
    title_el = soup.find('h1')
    title = title_el.get_text(strip=True) if title_el else "Unknown Title"

    # Published Time
    time_el = soup.find('time', attrs={'datetime': True})
    published_time = "Unknown Time"
    if time_el:
        dt_str = time_el['datetime']
        try:
            # Parse ISO format and we'll format it later in main
            published_time = dt_str
        except Exception:
            pass

    # Author
    author_el = soup.find(attrs={'data-component': 'byline'}) or soup.find('address')
    author = author_el.get_text(strip=True) if author_el else "Unknown Author"

    # Content paragraphs
    paragraphs = soup.find_all('p', attrs={'data-component': 'paragraph'})
    if not paragraphs:
        # Fallback
        article_body = soup.find(attrs={'data-component': 'article-body'})
        if article_body:
            paragraphs = article_body.find_all('p')

    content_text = "\n\n".join([p.get_text(strip=True) for p in paragraphs if not _is_ad_or_promo(p)])

    if not content_text:
        raise ArticleExtractionError("Could not extract any content paragraphs.")

    await article_page.close()
    await page.close()

    return {
        "title": title,
        "url": article_url,
        "published_time": published_time,
        "author": author,
        "content": content_text
    }

def _is_ad_or_promo(p_tag):
    # Basic filtering of promo text.
    text = p_tag.get_text(strip=True).lower()
    if text.startswith("read more:"): return True
    if text.startswith("sign up for"): return True
    if text.startswith("listen to"): return True
    return False
