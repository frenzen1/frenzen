"""
Mapper module for generating interactive maps of apartment listings
"""
import folium
import pandas as pd
from typing import Optional, Tuple
from pathlib import Path


class MapGenerator:
    """Generate interactive Folium maps with apartment listings"""
    
    def __init__(self, center_coords: Tuple[float, float] = None, zoom_start: int = 11):
        """
        Initialize map generator
        
        Args:
            center_coords: Center coordinates (lat, lon) for the map
            zoom_start: Initial zoom level
        """
        # Default to Montreal if no coordinates provided
        self.center_coords = center_coords or (45.5017, -73.5673)
        self.zoom_start = zoom_start
    
    def create_map(self, df: pd.DataFrame, output_path: str = "data/apartments_map.html") -> str:
        """
        Create an interactive map with all listings
        
        Args:
            df: DataFrame with listings (must have latitude/longitude columns)
            output_path: Path to save the HTML map
            
        Returns:
            Path to the generated map file
        """
        # Create base map
        m = folium.Map(
            location=self.center_coords,
            zoom_start=self.zoom_start,
            tiles='OpenStreetMap'
        )
        
        # Filter to only rows with valid coordinates
        df_valid = df.dropna(subset=['latitude', 'longitude'])
        
        if len(df_valid) == 0:
            print("Warning: No listings with valid coordinates found")
            # Still save the empty map
            m.save(output_path)
            return output_path
        
        # Add markers for each listing
        for idx, row in df_valid.iterrows():
            self._add_marker(m, row)
        
        # Ensure output directory exists
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Save map
        m.save(output_path)
        print(f"Map saved to {output_path}")
        
        return output_path
    
    def _add_marker(self, map_obj: folium.Map, row: pd.Series):
        """Add a single marker to the map"""
        lat = row['latitude']
        lon = row['longitude']
        
        # Create popup content
        title = row.get('title', 'Apartment Listing')
        price = row.get('price', '')
        bedrooms = row.get('bedrooms', '')
        location = row.get('location', '')
        url = row.get('url', '#')
        source = row.get('source', '')
        
        # Calculate quality score color if available
        quality_score = row.get('quality_score', 0)
        if quality_score >= 70:
            color = 'green'
        elif quality_score >= 40:
            color = 'orange'
        else:
            color = 'blue'
        
        # Create popup HTML
        popup_html = f"""
        <div style="min-width: 200px;">
            <h4 style="margin-bottom: 5px;">{title}</h4>
            <p><strong>Price:</strong> {price}</p>
            <p><strong>Bedrooms:</strong> {bedrooms}</p>
            <p><strong>Location:</strong> {location}</p>
            <p><strong>Source:</strong> {source}</p>
            {'<p><strong>Quality Score:</strong> ' + str(round(quality_score, 1)) + '</p>' if quality_score > 0 else ''}
            <a href="{url}" target="_blank" style="display: inline-block; margin-top: 5px; padding: 5px 10px; background-color: #007bff; color: white; text-decoration: none; border-radius: 3px;">View Listing</a>
        </div>
        """
        
        # Create tooltip
        tooltip = f"{title[:50]}..." if len(title) > 50 else title
        
        # Add marker
        folium.Marker(
            location=[lat, lon],
            popup=folium.Popup(popup_html, max_width=300),
            tooltip=tooltip,
            icon=folium.Icon(color=color, icon='home', prefix='fa')
        ).add_to(map_obj)
    
    def create_heatmap(self, df: pd.DataFrame, output_path: str = "data/apartments_heatmap.html") -> str:
        """
        Create a heatmap showing density of listings
        
        Args:
            df: DataFrame with listings
            output_path: Path to save the HTML map
            
        Returns:
            Path to the generated map file
        """
        from folium.plugins import HeatMap
        
        # Create base map
        m = folium.Map(
            location=self.center_coords,
            zoom_start=self.zoom_start,
            tiles='OpenStreetMap'
        )
        
        # Filter to only rows with valid coordinates
        df_valid = df.dropna(subset=['latitude', 'longitude'])
        
        if len(df_valid) == 0:
            print("Warning: No listings with valid coordinates found")
            m.save(output_path)
            return output_path
        
        # Prepare data for heatmap
        heat_data = df_valid[['latitude', 'longitude']].values.tolist()
        
        # Add heatmap layer
        HeatMap(heat_data, radius=15, blur=10, max_zoom=1).add_to(m)
        
        # Save map
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        m.save(output_path)
        print(f"Heatmap saved to {output_path}")
        
        return output_path
    
    def add_neighborhood_boundaries(self, map_obj: folium.Map, neighborhoods: dict = None):
        """
        Add neighborhood boundaries to the map
        
        Args:
            map_obj: Folium map object
            neighborhoods: Dictionary of neighborhood names and their polygons
        """
        # This is a placeholder - you would need actual GeoJSON data for neighborhoods
        # Example implementation if you have GeoJSON:
        # folium.GeoJson(geojson_data, name='Neighborhoods').add_to(map_obj)
        pass
