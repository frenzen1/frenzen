"""
Facebook Marketplace Scraper using Playwright

NOTE: This scraper requires manual setup due to Facebook's anti-bot measures.
You may need to:
1. Login manually first and save cookies
2. Handle 2FA/CAPTCHA challenges
3. Use realistic delays to avoid detection
"""
import time
import random
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("Warning: Playwright not installed. Facebook scraper will not work.")
    print("Install with: pip install playwright && playwright install chromium")
    # Define a dummy Page type for type hints when playwright is not available
    class Page:
        pass

from scrapers.base_scraper import BaseScraper


class FacebookScraper(BaseScraper):
    """Scraper for Facebook Marketplace apartment listings"""
    
    def __init__(self, config: dict):
        if not PLAYWRIGHT_AVAILABLE:
            raise ImportError("Playwright is required for Facebook scraping")
        
        super().__init__(config)
        self.source_name = "facebook"
        self.email = config.get('fb_email', '')
        self.password = config.get('fb_password', '')
        self.cookie_file = Path("data/facebook_cookies.json")
    
    def scrape(self) -> list[dict]:
        """
        Scrape Facebook Marketplace for apartment listings
        
        Returns:
            list of listing dictionaries
        """
        self.log("Starting Facebook Marketplace scrape...")
        
        if not self.email or not self.password:
            self.log("ERROR: Facebook credentials not provided. Skipping.")
            return []
        
        locations = self.config.get('locations', ['Montreal, QC'])
        max_price = self.config.get('max_price', 2000)
        min_price = self.config.get('min_price', 0)
        
        all_listings = []
        
        with sync_playwright() as p:
            # Launch browser - non-headless initially so you can see what's happening
            browser = p.chromium.launch(
                headless=False,  # Set to True after testing
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox'
                ]
            )
            
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            
            page = context.new_page()
            
            try:
                # Try to load cookies if they exist
                if self.cookie_file.exists():
                    self.log("Loading saved cookies...")
                    import json
                    with open(self.cookie_file, 'r') as f:
                        cookies = json.load(f)
                        context.add_cookies(cookies)
                
                # Navigate to Facebook login
                page.goto('https://www.facebook.com/', wait_until='networkidle')
                self.human_delay(2, 4)
                
                # Check if already logged in
                if not self._is_logged_in(page):
                    self.log("Not logged in. Attempting login...")
                    self._login(page)
                
                # Save cookies for future use
                self._save_cookies(context)
                
                # Search each location
                for location in locations:
                    self.log(f"Searching in: {location}")
                    listings = self._search_marketplace(page, location, min_price, max_price)
                    all_listings.extend(listings)
                    self.human_delay(3, 5)
                
            except Exception as e:
                self.log(f"Error during scraping: {str(e)}")
            finally:
                browser.close()
        
        self.listings = self.remove_duplicates(all_listings)
        self.log(f"Found {len(self.listings)} total listings")
        
        return self.listings
    
    def _is_logged_in(self, page: Page) -> bool:
        """Check if user is logged in to Facebook"""
        try:
            # Look for common elements that appear when logged in
            return page.wait_for_selector('[aria-label="Menu"]', timeout=5000) is not None
        except:
            return False
    
    def _login(self, page: Page):
        """Login to Facebook"""
        self.log("Logging in to Facebook...")
        
        try:
            # Find email/phone input
            email_input = page.wait_for_selector('#email', timeout=10000)
            email_input.fill(self.email)
            self.human_delay(1, 2)
            
            # Find password input
            password_input = page.wait_for_selector('#pass')
            password_input.fill(self.password)
            self.human_delay(1, 2)
            
            # Click login button
            login_button = page.wait_for_selector('[type="submit"]')
            login_button.click()
            
            # Wait for navigation after login
            page.wait_for_load_state('networkidle')
            self.human_delay(3, 5)
            
            # Check for 2FA or other challenges
            if 'checkpoint' in page.url:
                self.log("WARNING: Facebook detected unusual activity. Manual verification may be required.")
                # Wait for manual intervention (increase timeout as needed)
                page.wait_for_timeout(30000)  # 30 seconds
            
            self.log("Login successful")
            
        except Exception as e:
            self.log(f"Login failed: {str(e)}")
            raise
    
    def _save_cookies(self, context):
        """Save cookies for future sessions"""
        try:
            cookies = context.cookies()
            with open(self.cookie_file, 'w') as f:
                import json
                json.dump(cookies, f)
            self.log("Cookies saved")
        except Exception as e:
            self.log(f"Failed to save cookies: {str(e)}")
    
    def _search_marketplace(self, page: Page, location: str, min_price: int, max_price: int) -> list[dict]:
        """Search Facebook Marketplace for apartments"""
        listings = []
        
        try:
            # Build search URL for Marketplace
            # Note: Facebook URL structure may change
            search_url = f"https://www.facebook.com/marketplace/search/?query=apartment%20for%20rent&location=%22{location}%22&minPrice={min_price}&maxPrice={max_price}"
            
            page.goto(search_url, wait_until='networkidle')
            self.human_delay(3, 5)
            
            # Scroll to load more listings (repeat a few times)
            for i in range(3):
                page.evaluate('window.scrollBy(0, document.body.scrollHeight)')
                self.human_delay(2, 4)
            
            # Extract listings
            # Note: These selectors may need to be updated as Facebook changes their UI
            listing_elements = page.query_selector_all('[role="article"]')
            
            self.log(f"Found {len(listing_elements)} listing elements")
            
            for element in listing_elements[:20]:  # Limit to first 20 per location
                try:
                    listing = self._extract_listing(element, page)
                    if listing and listing.get('url'):
                        listings.append(listing)
                except Exception as e:
                    self.log(f"Error extracting listing: {str(e)}")
                    continue
            
        except Exception as e:
            self.log(f"Error searching marketplace: {str(e)}")
        
        return listings
    
    def _extract_listing(self, element, page: Page) -> Optional[dict]:
        """Extract data from a single listing element"""
        try:
            # Extract title
            title_elem = element.query_selector('span[dir="auto"]')
            title = title_elem.text_content().strip() if title_elem else ''
            
            # Skip if no title or not an apartment listing
            if not title or 'apartment' not in title.lower() and 'rent' not in title.lower():
                return None
            
            # Extract price
            price_elem = element.query_selector('span[aria-label$="price"]')
            price = price_elem.text_content().strip() if price_elem else ''
            
            # Extract location
            location_elem = element.query_selector('span[data-noscript="true"]')
            location = location_elem.text_content().strip() if location_elem else ''
            
            # Get URL by clicking or finding link
            link_elem = element.query_selector('a[href*="/marketplace/item/"]')
            url = link_elem.get_attribute('href') if link_elem else ''
            
            # Extract bedrooms (if visible)
            bedrooms = ''
            # Try to find bedroom info in the listing
            
            # Get main image if available
            images = []
            img_elem = element.query_selector('img')
            if img_elem:
                img_src = img_elem.get_attribute('src')
                if img_src:
                    images.append(img_src)
            
            # Date posted (relative time like "2 hours ago")
            date_elem = element.query_selector('span[aria-label*="hour"], span[aria-label*="day"]')
            date_posted = date_elem.get_attribute('aria-label') if date_elem else ''
            
            return {
                'title': title,
                'price': price,
                'location': location,
                'url': url,
                'bedrooms': bedrooms,
                'bathrooms': '',
                'area_sqft': '',
                'description': '',
                'images': images,
                'date_posted': date_posted,
                'latitude': None,
                'longitude': None
            }
            
        except Exception as e:
            self.log(f"Error in extract_listing: {str(e)}")
            return None
