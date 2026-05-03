"""
Base scraper class with common functionality
"""
import time
import random
import csv
from datetime import datetime
from abc import ABC, abstractmethod
from pathlib import Path


class BaseScraper(ABC):
    """Abstract base class for all apartment scrapers"""
    
    def __init__(self, config: dict):
        self.config = config
        self.listings = []
        self.source_name = self.__class__.__name__.replace('Scraper', '').lower()
        
    @abstractmethod
    def scrape(self) -> list[dict]:
        """Main scraping method - must be implemented by subclasses"""
        pass
    
    def save_to_csv(self, filename: str = None):
        """Save listings to CSV file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"raw_listings_{timestamp}.csv"
        
        output_path = Path("data") / filename
        
        if not self.listings:
            print(f"No listings to save for {self.source_name}")
            return output_path
        
        # Ensure data directory exists
        Path("data").mkdir(exist_ok=True)
        
        # Define CSV columns
        fieldnames = [
            'source', 'title', 'price', 'location', 'url', 
            'bedrooms', 'bathrooms', 'area_sqft', 'description',
            'images', 'date_posted', 'date_scraped', 'latitude', 'longitude'
        ]
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for listing in self.listings:
                # Convert images list to string
                if isinstance(listing.get('images'), list):
                    listing['images'] = '|'.join(listing['images'])
                
                # Add source and scraped date
                listing['source'] = self.source_name
                listing['date_scraped'] = datetime.now().isoformat()
                
                writer.writerow(listing)
        
        print(f"Saved {len(self.listings)} listings from {self.source_name} to {output_path}")
        return output_path
    
    def human_delay(self, min_seconds: float = 1.0, max_seconds: float = 3.0):
        """Add random delay to mimic human behavior"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
    
    def log(self, message: str):
        """Log messages with source name"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [{self.source_name}] {message}")
    
    def filter_by_criteria(self, listings: list[dict] = None) -> list[dict]:
        """Filter listings based on config criteria"""
        if listings is None:
            listings = self.listings
        
        filtered = []
        min_price = self.config.get('min_price', 0)
        max_price = self.config.get('max_price', float('inf'))
        keywords = self.config.get('keywords', [])
        bedrooms = self.config.get('bedrooms', [])
        
        for listing in listings:
            # Price filter
            price = self._parse_price(listing.get('price', ''))
            if price < min_price or price > max_price:
                continue
            
            # Bedroom filter
            if bedrooms:
                listing_bedrooms = str(listing.get('bedrooms', '')).lower()
                if not any(bed.lower() in listing_bedrooms for bed in bedrooms):
                    continue
            
            # Keyword filter (optional - only filter if keywords exist in title/description)
            if keywords:
                text = (listing.get('title', '') + ' ' + listing.get('description', '')).lower()
                if not any(kw.lower() in text for kw in keywords):
                    # Don't filter out, just note it
                    pass
            
            filtered.append(listing)
        
        return filtered
    
    def _parse_price(self, price_str: str) -> float:
        """Parse price string to float"""
        if not price_str:
            return 0.0
        
        # Remove currency symbols and commas
        import re
        clean_price = re.sub(r'[^\d.]', '', str(price_str))
        
        try:
            return float(clean_price)
        except ValueError:
            return 0.0
    
    def remove_duplicates(self, listings: list[dict]) -> list[dict]:
        """Remove duplicate listings based on URL"""
        seen_urls = set()
        unique_listings = []
        
        for listing in listings:
            url = listing.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_listings.append(listing)
        
        duplicates_removed = len(listings) - len(unique_listings)
        if duplicates_removed > 0:
            self.log(f"Removed {duplicates_removed} duplicate listings")
        
        return unique_listings
