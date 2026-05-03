"""
Craigslist Apartments Scraper

Craigslist has a simple HTML structure and is the easiest to scrape.
No login required and minimal JavaScript.
"""
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Optional
import re
import time
import random

from scrapers.base_scraper import BaseScraper


class CraigslistScraper(BaseScraper):
    """Scraper for Craigslist apartment listings"""
    
    def __init__(self, config: dict):
        super().__init__(config)
        self.source_name = "craigslist"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
        })
    
    def scrape(self) -> list[dict]:
        """
        Scrape Craigslist for apartment listings
        
        Returns:
            list of listing dictionaries
        """
        self.log("Starting Craigslist scrape...")
        
        locations = self.config.get('locations', ['montreal'])
        max_price = self.config.get('max_price', 2000)
        min_price = self.config.get('min_price', 0)
        
        all_listings = []
        
        # Map locations to Craigslist sites
        craigslist_sites = self._get_craigslist_sites(locations)
        
        for site in craigslist_sites:
            self.log(f"Searching Craigslist site: {site}")
            
            # Build search URL for apartments/housing
            url = f"https://{site}.craigslist.org/search/apa"
            
            # Add price parameters
            params = {
                'max_price': max_price,
                'min_price': min_price if min_price > 0 else None,
                'search_distance': self.config.get('radius_km', 15),
            }
            
            # Filter out None values
            params = {k: v for k, v in params.items() if v is not None}
            
            try:
                response = self.session.get(url, params=params, timeout=30)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Find all listing items
                listing_elements = soup.find_all('li', class_='cl-static-search-result')
                
                self.log(f"Found {len(listing_elements)} listings on {site}")
                
                for element in listing_elements:
                    listing = self._extract_listing(element, site)
                    if listing:
                        all_listings.append(listing)
                
                self.human_delay(2, 4)
                
            except requests.RequestException as e:
                self.log(f"Error fetching {site}: {str(e)}")
            except Exception as e:
                self.log(f"Error parsing {site}: {str(e)}")
        
        self.listings = self.remove_duplicates(all_listings)
        self.log(f"Found {len(self.listings)} total listings")
        
        return self.listings
    
    def _get_craigslist_sites(self, locations: list) -> list:
        """Map location names to Craigslist site URLs"""
        location_map = {
            'montreal': 'montreal',
            'montreal, qc': 'montreal',
            'vaudreuil': 'montreal',  # Vaudreuil is in Montreal Craigslist
            'vaudreuil-dorion': 'montreal',
            'laval': 'montreal',
            'longueuil': 'montreal',
            'ottawa': 'ottawa',
            'gatineau': 'ottawa',
        }
        
        sites = set()
        for location in locations:
            location_lower = location.lower().strip()
            site = location_map.get(location_lower)
            if site:
                sites.add(site)
        
        # Default to montreal if no matches
        if not sites:
            sites.add('montreal')
        
        return list(sites)
    
    def _extract_listing(self, element, site: str) -> Optional[dict]:
        """Extract data from a single Craigslist listing element"""
        try:
            # Extract title and URL
            title_elem = element.find('a')
            if not title_elem:
                return None
            
            # Get full text content which includes price
            full_text = title_elem.text.strip()
            
            # Split by newlines to separate title, price, location
            lines = [line.strip() for line in full_text.split('\n') if line.strip()]
            
            # First line is typically the title
            title = lines[0] if lines else ''
            
            # Second line often contains price
            price = ''
            location = ''
            if len(lines) > 1:
                for line in lines[1:]:
                    if '$' in line:
                        price = line
                    elif not price and 'Montreal' in line or not price and line:
                        location = line
            
            relative_url = title_elem.get('href', '')
            
            # Construct full URL
            if relative_url.startswith('http'):
                url = relative_url
            else:
                url = f"https://{site}.craigslist.org{relative_url}"
            
            # Skip if no title
            if not title:
                return None
            
            # Extract bedrooms using regex from title
            bedrooms = ''
            bed_match = re.search(r'(\d+)\s*br(?:edrooms?)?|(\d+)\s+1/2|studio', title, re.IGNORECASE)
            if bed_match:
                if bed_match.group(1):
                    bedrooms = f"{bed_match.group(1)} bedroom(s)"
                elif bed_match.group(2):
                    bedrooms = f"{bed_match.group(2)} bedroom(s)"
                else:
                    bedrooms = 'Studio'
            
            # Extract main image
            images = []
            img_elem = element.find('img')
            if img_elem and img_elem.get('src'):
                images.append(img_elem['src'])
            
            # Date posted - Craigslist usually shows this separately
            date_posted = ''
            time_elem = element.find('time')
            if time_elem:
                date_posted = time_elem.get('datetime', '')
            
            # Additional details
            bathrooms = ''
            area_sqft = ''
            description = ''
            
            # Try to extract square footage if present
            area_match = re.search(r'(\d+)\s*(?:sq\.?\s*ft|ft²)', title, re.IGNORECASE)
            if area_match:
                area_sqft = area_match.group(1)
            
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
