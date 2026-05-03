"""
Filter module for processing and filtering apartment listings
"""
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional


class ListingFilter:
    """Filter and process apartment listings"""
    
    def __init__(self, config: dict):
        self.config = config
    
    def load_listings(self, csv_path: str) -> pd.DataFrame:
        """Load listings from CSV file"""
        return pd.read_csv(csv_path)
    
    def filter_by_price(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter listings by price range"""
        min_price = self.config.get('min_price', 0)
        max_price = self.config.get('max_price', float('inf'))
        
        # Parse price column
        df['price_numeric'] = df['price'].apply(self._parse_price)
        
        filtered = df[(df['price_numeric'] >= min_price) & (df['price_numeric'] <= max_price)]
        return filtered
    
    def filter_by_bedrooms(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter listings by number of bedrooms"""
        bedrooms = self.config.get('bedrooms', [])
        
        if not bedrooms:
            return df
        
        # Convert bedroom specifications to comparable format
        def normalize_bedrooms(row):
            bed_str = str(row.get('bedrooms', '')).lower()
            title_str = str(row.get('title', '')).lower()
            combined = bed_str + ' ' + title_str
            
            # Check for various bedroom patterns
            for bed_spec in bedrooms:
                bed_lower = bed_spec.lower()
                # Handle "1 bedroom", "2 bedrooms" etc.
                if bed_lower in combined:
                    return True
                # Also check numeric patterns like "1 br", "2 br", "3 1/2", "4 1/2"
                if '1' in bed_lower and ('br' in combined or '1/2' in combined or 'studio' in combined):
                    return True
                if '2' in bed_lower and ('br' in combined or '2/2' in combined or '3 1/2' in combined):
                    return True
            
            return False
        
        filtered = df[df.apply(normalize_bedrooms, axis=1)]
        return filtered
    
    def filter_by_keywords(self, df: pd.DataFrame) -> pd.DataFrame:
        """Filter listings that contain specific keywords"""
        keywords = self.config.get('keywords', [])
        
        if not keywords:
            return df
        
        def has_keywords(row):
            text = f"{row.get('title', '')} {row.get('description', '')}".lower()
            return any(kw.lower() in text for kw in keywords)
        
        # Note: This filters TO include only listings with keywords
        # You might want to just flag them instead
        filtered = df[df.apply(has_keywords, axis=1)]
        return filtered
    
    def filter_by_date(self, df: pd.DataFrame, days: int = 7) -> pd.DataFrame:
        """Filter listings posted within the last N days"""
        # Parse date_posted or date_scraped column
        df['date_parsed'] = pd.to_datetime(df['date_scraped'], errors='coerce')
        
        cutoff_date = datetime.now() - timedelta(days=days)
        filtered = df[df['date_parsed'] >= cutoff_date]
        
        return filtered
    
    def remove_duplicates(self, df: pd.DataFrame, subset: list[str] = None) -> pd.DataFrame:
        """Remove duplicate listings"""
        if subset is None:
            subset = ['url', 'title']  # Use URL and title to identify duplicates
        
        # Keep first occurrence
        deduplicated = df.drop_duplicates(subset=subset, keep='first')
        
        duplicates_removed = len(df) - len(deduplicated)
        if duplicates_removed > 0:
            print(f"Removed {duplicates_removed} duplicate listings")
        
        return deduplicated
    
    def sort_by_date(self, df: pd.DataFrame) -> pd.DataFrame:
        """Sort listings by date (newest first)"""
        if 'date_scraped' not in df.columns:
            df['date_scraped'] = datetime.now().isoformat()
        
        df['date_parsed'] = pd.to_datetime(df['date_scraped'], errors='coerce')
        sorted_df = df.sort_values('date_parsed', ascending=False)
        return sorted_df
    
    def sort_by_price(self, df: pd.DataFrame, ascending: bool = True) -> pd.DataFrame:
        """Sort listings by price"""
        df['price_numeric'] = df['price'].apply(self._parse_price)
        sorted_df = df.sort_values('price_numeric', ascending=ascending)
        return sorted_df
    
    def enrich_listings(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived fields to listings"""
        # Ensure required columns exist
        if 'price' not in df.columns:
            df['price'] = ''
        if 'area_sqft' not in df.columns:
            df['area_sqft'] = ''
        
        # Price per square foot (if area available)
        df['price_numeric'] = df['price'].apply(self._parse_price)
        df['area_numeric'] = pd.to_numeric(df['area_sqft'], errors='coerce')
        
        # Calculate price per sqft
        df['price_per_sqft'] = df.apply(
            lambda row: row['price_numeric'] / row['area_numeric'] 
            if row['area_numeric'] and row['area_numeric'] > 0 else None,
            axis=1
        )
        
        # Add quality score (custom formula)
        df['quality_score'] = self._calculate_quality_score(df)
        
        return df
    
    def _calculate_quality_score(self, df: pd.DataFrame) -> pd.Series:
        """
        Calculate a quality score for each listing
        Higher score = better deal
        """
        scores = []
        
        for idx, row in df.iterrows():
            score = 0
            
            # Lower price = higher score
            price = row.get('price_numeric', 0)
            if price > 0:
                max_price = self.config.get('max_price', 2000)
                price_score = max(0, (max_price - price) / max_price * 50)
                score += price_score
            
            # More bedrooms = higher score (up to a point)
            bedrooms = str(row.get('bedrooms', ''))
            if '2' in bedrooms or 'two' in bedrooms.lower():
                score += 20
            elif '1' in bedrooms or 'one' in bedrooms.lower():
                score += 10
            
            # Has images = higher score
            images = row.get('images', '')
            if images and str(images) != 'nan':
                score += 15
            
            # Recent posting = higher score
            date_str = row.get('date_scraped', '')
            if date_str:
                try:
                    post_date = datetime.fromisoformat(date_str)
                    days_old = (datetime.now() - post_date).days
                    if days_old <= 1:
                        score += 15
                    elif days_old <= 3:
                        score += 10
                    elif days_old <= 7:
                        score += 5
                except:
                    pass
            
            scores.append(score)
        
        return pd.Series(scores)
    
    def _parse_price(self, price_str) -> float:
        """Parse price string to numeric value"""
        if pd.isna(price_str) or not price_str:
            return 0.0
        
        import re
        # Remove currency symbols and commas
        clean_price = re.sub(r'[^\d.]', '', str(price_str))
        
        try:
            return float(clean_price)
        except ValueError:
            return 0.0
    
    def save_processed(self, df: pd.DataFrame, output_path: str):
        """Save processed listings to CSV"""
        # Remove temporary columns before saving
        cols_to_drop = ['price_numeric', 'area_numeric', 'date_parsed']
        existing_cols = [col for col in cols_to_drop if col in df.columns]
        
        df_final = df.drop(columns=existing_cols, errors='ignore')
        df_final.to_csv(output_path, index=False)
        print(f"Saved {len(df_final)} processed listings to {output_path}")
