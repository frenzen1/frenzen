"""
Main orchestrator for the Apartment Hunter system

This script:
1. Loads configuration
2. Runs all enabled scrapers
3. Combines and deduplicates results
4. Geocodes listings
5. Generates maps
6. Sends notifications (if configured)
"""
import json
import sys
from pathlib import Path
from datetime import datetime
import pandas as pd

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv("config/.env")


def load_config() -> dict:
    """Load search criteria from config file"""
    config_path = Path("config/search_criteria.json")
    
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    # Add environment variables to config
    config['fb_email'] = os.getenv('FB_EMAIL', '')
    config['fb_password'] = os.getenv('FB_PASSWORD', '')
    
    return config


def run_scrapers(config: dict) -> list[dict]:
    """Run all enabled scrapers and collect listings"""
    all_listings = []
    sources = config.get('sources', ['kijiji', 'craigslist'])  # Facebook disabled by default
    
    print("\n" + "="*60)
    print("STARTING APARTMENT HUNTER")
    print("="*60)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Sources: {', '.join(sources)}")
    print(f"Locations: {', '.join(config.get('locations', []))}")
    print(f"Price range: ${config.get('min_price', 0)} - ${config.get('max_price', 2000)}")
    print("="*60 + "\n")
    
    # Import scrapers
    from scrapers.kijiji_scraper import KijijiScraper
    from scrapers.craigslist_scraper import CraigslistScraper
    
    # Run Kijiji scraper
    if 'kijiji' in sources:
        try:
            print("\n[1/3] Running Kijiji scraper...")
            kijiji = KijijiScraper(config)
            kijiji_listings = kijiji.scrape()
            all_listings.extend(kijiji_listings)
            print(f"✓ Kijiji: Found {len(kijiji_listings)} listings")
        except Exception as e:
            print(f"✗ Kijiji scraper failed: {e}")
    
    # Run Craigslist scraper
    if 'craigslist' in sources:
        try:
            print("\n[2/3] Running Craigslist scraper...")
            craigslist = CraigslistScraper(config)
            craigslist_listings = craigslist.scrape()
            all_listings.extend(craigslist_listings)
            print(f"✓ Craigslist: Found {len(craigslist_listings)} listings")
        except Exception as e:
            print(f"✗ Craigslist scraper failed: {e}")
    
    # Run Facebook scraper (optional - requires credentials)
    if 'facebook' in sources:
        if config.get('fb_email') and config.get('fb_password'):
            try:
                print("\n[3/3] Running Facebook scraper...")
                from scrapers.facebook_scraper import FacebookScraper
                facebook = FacebookScraper(config)
                facebook_listings = facebook.scrape()
                all_listings.extend(facebook_listings)
                print(f"✓ Facebook: Found {len(facebook_listings)} listings")
            except Exception as e:
                print(f"✗ Facebook scraper failed: {e}")
        else:
            print("\n[3/3] Skipping Facebook (no credentials provided)")
    
    print("\n" + "="*60)
    print(f"TOTAL LISTINGS FOUND: {len(all_listings)}")
    print("="*60 + "\n")
    
    return all_listings


def process_listings(listings: list[dict], config: dict) -> pd.DataFrame:
    """Process and filter listings"""
    from analyzers.filter import ListingFilter
    
    if not listings:
        print("No listings to process")
        return pd.DataFrame()
    
    # Convert to DataFrame
    df = pd.DataFrame(listings)
    
    # Initialize filter
    lf = ListingFilter(config)
    
    # Remove duplicates
    print("Removing duplicates...")
    df = lf.remove_duplicates(df)
    
    # Filter by price
    print("Filtering by price...")
    df = lf.filter_by_price(df)
    
    # Filter by bedrooms
    print("Filtering by bedrooms...")
    df = lf.filter_by_bedrooms(df)
    
    # Enrich with quality scores
    print("Calculating quality scores...")
    df = lf.enrich_listings(df)
    
    # Sort by quality score
    print("Sorting by quality...")
    df = lf.sort_by_date(df)
    
    print(f"\nProcessed listings: {len(df)}")
    
    return df


def geocode_listings(df: pd.DataFrame) -> pd.DataFrame:
    """Geocode listings that don't have coordinates"""
    from analyzers.geocoder import Geocoder
    
    if df.empty:
        return df
    
    geocoder = Geocoder()
    
    # Find rows without coordinates
    missing_coords = df[(df['latitude'].isna()) | (df['longitude'].isna())].copy()
    
    if len(missing_coords) == 0:
        print("All listings already have coordinates")
        return df
    
    print(f"Geocoding {len(missing_coords)} listings...")
    
    # Geocode each listing
    for idx, row in missing_coords.iterrows():
        # Try to geocode using location
        location = row.get('location', '')
        if location:
            coords = geocoder.geocode(location)
            if coords:
                df.at[idx, 'latitude'] = coords[0]
                df.at[idx, 'longitude'] = coords[1]
                print(f"  ✓ Geocoded: {location[:50]}")
    
    # Count successful geocodings
    newly_geocoded = df[df['latitude'].notna() & df['longitude'].notna()]
    print(f"Successfully geocoded {len(newly_geocoded)} listings")
    
    return df


def generate_map(df: pd.DataFrame):
    """Generate interactive map"""
    from analyzers.mapper import MapGenerator
    
    if df.empty:
        print("No listings to map")
        return
    
    # Check if we have coordinates
    has_coords = df['latitude'].notna() & df['longitude'].notna()
    if not has_coords.any():
        print("No listings with coordinates - skipping map generation")
        return
    
    print("\nGenerating map...")
    mapper = MapGenerator(center_coords=(45.5017, -73.5673))  # Montreal center
    
    # Create marker map
    map_path = mapper.create_map(df, "data/apartments_map.html")
    print(f"✓ Map saved to {map_path}")
    
    # Create heatmap if enough data points
    if len(df[has_coords]) >= 5:
        heatmap_path = mapper.create_heatmap(df, "data/apartments_heatmap.html")
        print(f"✓ Heatmap saved to {heatmap_path}")


def save_results(df: pd.DataFrame):
    """Save processed listings to CSV"""
    if df.empty:
        print("No data to save")
        return
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save raw data
    raw_path = f"data/raw_listings_{timestamp}.csv"
    df.to_csv(raw_path, index=False)
    print(f"\n✓ Raw listings saved to {raw_path}")
    
    # Also update the main processed file
    processed_path = "data/processed_listings.csv"
    df.to_csv(processed_path, index=False)
    print(f"✓ Processed listings saved to {processed_path}")


def check_for_new_listings(current_df: pd.DataFrame) -> list[dict]:
    """Compare with previous results to find new listings"""
    previous_path = Path("data/previous_listings.csv")
    
    if not previous_path.exists():
        # First run - save current as previous
        current_df.to_csv(previous_path, index=False)
        if not current_df.empty:
            return current_df.to_dict('records')
        return []
    
    # Load previous listings
    previous_df = pd.read_csv(previous_path)
    
    # Check if url column exists
    if 'url' not in current_df.columns or 'url' not in previous_df.columns:
        current_df.to_csv(previous_path, index=False)
        return current_df.to_dict('records')
    
    # Find new listings (by URL)
    previous_urls = set(previous_df['url'].dropna())
    new_listings = current_df[~current_df['url'].isin(previous_urls)]
    
    # Update previous file
    current_df.to_csv(previous_path, index=False)
    
    return new_listings.to_dict('records')


def send_notification(new_listings: list[dict]):
    """Send notification about new listings (placeholder)"""
    if not new_listings:
        print("\nNo new listings since last run")
        return
    
    print(f"\n🎉 FOUND {len(new_listings)} NEW LISTINGS!")
    print("\nTop new listings:")
    
    for i, listing in enumerate(new_listings[:5], 1):
        print(f"\n{i}. {listing.get('title', 'N/A')}")
        print(f"   Price: {listing.get('price', 'N/A')}")
        print(f"   Location: {listing.get('location', 'N/A')}")
        print(f"   URL: {listing.get('url', 'N/A')}")
    
    # TODO: Implement email/SMS notifications
    # This would use the EMAIL_* environment variables


def main():
    """Main entry point"""
    try:
        # Load configuration
        config = load_config()
        
        # Run scrapers
        listings = run_scrapers(config)
        
        if not listings:
            print("No listings found. Check your search criteria.")
            return
        
        # Process listings
        df = process_listings(listings, config)
        
        # Geocode listings
        df = geocode_listings(df)
        
        # Generate map
        generate_map(df)
        
        # Save results
        save_results(df)
        
        # Check for new listings and notify
        new_listings = check_for_new_listings(df)
        send_notification(new_listings)
        
        print("\n" + "="*60)
        print("APARTMENT HUNTER COMPLETE")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
