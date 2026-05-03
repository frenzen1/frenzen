"""
Kijiji Apartments Scraper

Kijiji is easier to scrape than Facebook as it has less JavaScript
and doesn't require login.
"""
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Optional
import re
import time
import random

from scrapers.base_scraper import BaseScraper


class KijijiScraper(BaseScraper):
    """Scraper for Kijiji apartment listings"""
    
    def __init__(self, config: dict):
        super().__init__(config)
        self.source_name = "kijiji"
        self.base_url = "https://www.kijiji.ca"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
        })
    
    def scrape(self) -> list[dict]:
        """
        Scrape Kijiji for apartment listings
        
        Returns:
            list of listing dictionaries
        """
        self.log("Starting Kijiji scrape...")
        
        locations = self.config.get('locations', ['Montreal, QC'])
        max_price = self.config.get('max_price', 2000)
        min_price = self.config.get('min_price', 0)
        bedrooms = self.config.get('bedrooms', [])
        
        all_listings = []
        
        for location in locations:
            self.log(f"Searching in: {location}")
            
            # Map location to Kijiji URL format
            kijiji_location = self._get_kijiji_location(location)
            
            if not kijiji_location:
                self.log(f"Could not map location '{location}' to Kijiji URL")
                continue
            
            # Build search URL
            url = self._build_search_url(kijiji_location, min_price, max_price, bedrooms)
            
            # Get listings from first few pages
            for page_num in range(1, 4):  # First 3 pages
                page_url = f"{url}&page={page_num}"
                listings = self._scrape_page(page_url)
                
                if not listings:
                    break  # No more results
                
                all_listings.extend(listings)
                self.human_delay(2, 4)
            
            self.human_delay(3, 5)
        
        self.listings = self.remove_duplicates(all_listings)
        self.log(f"Found {len(self.listings)} total listings")
        
        return self.listings
    
    def _get_kijiji_location(self, location: str) -> Optional[str]:
        """Map common location names to Kijiji URL slugs"""
        location_map = {
            'montreal': 'montreal',
            'montreal, qc': 'montreal',
            'vaudreuil-dorion': 'vaudreuil-soulanges',
            'vaudreuil-dorion, qc': 'vaudreuil-soulanges',
            'laval': 'laval',
            'longueuil': 'longueuil',
            'south-shore': 'south-shore',
            'west-island': 'west-island',
        }
        
        location_lower = location.lower().strip()
        return location_map.get(location_lower)
    
    def _build_search_url(self, location: str, min_price: int, max_price: int, bedrooms: list) -> str:
        """Build Kijiji search URL with filters"""
        # Kijiji apartment rentals URL structure
        base = f"{self.base_url}/b-apartments-condos-for-rent/{location}/k0c30349001"
        
        # Add price filter
        params = []
        if min_price > 0:
            params.append(f"price={min_price}__{max_price}")
        else:
            params.append(f"price=__{max_price}")
        
        # Add bedroom filter
        if bedrooms:
            bed_map = {
                '1 bedroom': '1',
                '2 bedrooms': '2',
                '3 bedrooms': '3',
                '4 bedrooms': '4',
            }
            bed_values = [bed_map.get(bed.lower(), bed) for bed in bedrooms]
            params.append(f"bedrooms={'|'.join(bed_values)}")
        
        url = base
        if params:
            url += "?" + "&".join(params)
        
        return url
    
    def _scrape_page(self, url: str) -> list[dict]:
        """Scrape a single Kijiji search results page"""
        listings = []
        
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all listing items
            # Kijiji uses article tags for listings
            listing_elements = soup.find_all('article', class_='regular-ad')
            
            self.log(f"Found {len(listing_elements)} listings on page")
            
            for element in listing_elements:
                listing = self._extract_listing(element)
                if listing:
                    listings.append(listing)
            
        except requests.RequestException as e:
            self.log(f"Error fetching page {url}: {str(e)}")
        except Exception as e:
            self.log(f"Error parsing page: {str(e)}")
        
        return listings
    
    def _extract_listing(self, element) -> Optional[dict]:
        """Extract data from a single Kijiji listing element"""
        try:
            # Extract title and URL
            title_elem = element.find('a', class_='title')
            if not title_elem:
                return None
            
            title = title_elem.text.strip()
            url = self.base_url + title_elem['href'] if title_elem.get('href') else ''
            
            # Skip if not an apartment listing
            if 'apartment' not in title.lower() and 'condo' not in title.lower() and 'rent' not in title.lower():
                return None
            
            # Extract price
            price_elem = element.find('div', class_='price')
            price = price_elem.text.strip() if price_elem else ''
            
            # Extract location
            location_elem = element.find('div', class_='location')
            location = location_elem.text.strip() if location_elem else ''
            
            # Extract bedrooms (if visible)
            bedrooms = ''
            bed_elem = element.find('span', class_='number-bedrooms')
            if bed_elem:
                bedrooms = bed_elem.text.strip()
            
            # Extract main image
            images = []
            img_elem = element.find('img')
            if img_elem and img_elem.get('src'):
                images.append(img_elem['src'])
            
            # Extract date posted
            date_elem = element.find('span', class_='date-posted')
            date_posted = date_elem.text.strip() if date_elem else ''
            
            # Get additional details by visiting the listing page (optional)
            description = ''
            bathrooms = ''
            area_sqft = ''
            
            # Could add code here to visit individual listing pages for more details
            # but that would significantly slow down scraping
            
            return {
                'title': title,
                'price': price,
                'location': location,
                'url': url,
                'bedrooms': bedrooms,
                'bathrooms': bathrooms,
                'area_sqft': area_sqft,
                'description': description,
                'images': images,
                'date_posted': date_posted,
                'latitude': None,
                'longitude': None
            }
            
        except Exception as e:
            self.log(f"Error extracting listing: {str(e)}")
            return None
