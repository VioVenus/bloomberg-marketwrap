import asyncio
import os
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        print("Opening Bloomberg login page...")
        await page.goto('https://www.bloomberg.com/account/signin')

        print("Please log in manually (including 2FA/Captcha).")
        print("Waiting for login to complete...")

        # Wait for the login to complete. We can detect this by checking if the URL changes
        # away from the signin page, or if specific elements appear.
        # Alternatively, we just give the user a long timeout to log in and press Enter in the console.

        # For a robust approach, we'll wait until the URL is no longer the signin URL and contains bloomberg.com
        try:
            await page.wait_for_url(lambda url: "bloomberg.com" in url and "account/signin" not in url, timeout=300000) # 5 minutes timeout
            print("Login detected based on URL change.")
        except Exception:
            print("Timeout waiting for URL change or navigation.")

        input("Press Enter in the console ONCE you have fully logged in and the main page has loaded...")

        os.makedirs("auth", exist_ok=True)
        await context.storage_state(path="auth/storage_state.json")
        print("Session state saved to auth/storage_state.json")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
