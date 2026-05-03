"""
Geocoder module for converting addresses to coordinates
"""
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError
import time
from typing import Optional, Tuple


class Geocoder:
    """Geocode addresses to latitude/longitude coordinates"""
    
    def __init__(self):
        # Nominatim requires a user_agent
        self.geolocator = Nominatim(user_agent="apartment-hunter-bot")
    
    def geocode(self, address: str) -> Optional[Tuple[float, float]]:
        """
        Convert an address to latitude/longitude coordinates
        
        Args:
            address: Full address string
            
        Returns:
            Tuple of (latitude, longitude) or None if geocoding fails
        """
        if not address:
            return None
        
        try:
            # Add rate limiting to respect Nominatim's usage policy
            time.sleep(1)
            
            location = self.geolocator.geocode(address, timeout=10)
            
            if location:
                return (location.latitude, location.longitude)
            else:
                print(f"Could not geocode: {address}")
                return None
                
        except GeocoderTimedOut:
            print(f"Geocoding timed out for: {address}")
            return None
        except GeocoderServiceError as e:
            print(f"Geocoding service error: {e}")
            return None
        except Exception as e:
            print(f"Error geocoding '{address}': {e}")
            return None
    
    def geocode_batch(self, addresses: list[str]) -> dict[str, Optional[Tuple[float, float]]]:
        """
        Geocode multiple addresses
        
        Args:
            addresses: List of address strings
            
        Returns:
            Dictionary mapping addresses to coordinate tuples
        """
        results = {}
        
        for address in addresses:
            coords = self.geocode(address)
            results[address] = coords
        
        return results
