# Apartment Hunter - Automated Apartment Listing Scraper

A comprehensive apartment hunting system that automatically scrapes rental listings from multiple sources (Craigslist, Kijiji, Facebook Marketplace), processes them, and generates interactive maps.

## 🏠 Features

- **Multi-source scraping**: Craigslist, Kijiji, and Facebook Marketplace
- **Automated filtering**: Filter by price, bedrooms, keywords
- **Quality scoring**: Automatic ranking of listings based on value
- **Interactive maps**: Folium-based visualization with markers and heatmaps
- **Duplicate detection**: Automatically removes duplicate listings
- **New listing alerts**: Detects and notifies about new listings
- **Scheduled runs**: Can be set up to run automatically twice daily

## 📁 Project Structure

```
apartment-hunter/
├── scrapers/
│   ├── base_scraper.py       # Base class with common functionality
│   ├── facebook_scraper.py   # Facebook Marketplace scraper (Playwright)
│   ├── kijiji_scraper.py     # Kijiji scraper (requests + BeautifulSoup)
│   └── craigslist_scraper.py # Craigslist scraper (requests + BeautifulSoup)
├── analyzers/
│   ├── geocoder.py           # Address to coordinates conversion
│   ├── filter.py             # Listing filtering and processing
│   └── mapper.py             # Interactive map generation
├── config/
│   ├── search_criteria.json  # Search parameters
│   └── .env                  # Environment variables (credentials)
├── data/
│   ├── raw_listings_*.csv    # Raw scraped data
│   ├── processed_listings.csv # Filtered and enriched data
│   ├── previous_listings.csv  # For tracking new listings
│   ├── apartments_map.html   # Interactive map
│   └── apartments_heatmap.html # Density heatmap
├── main.py                   # Main orchestrator script
└── requirements.txt          # Python dependencies
```

## 🚀 Quick Start

### 1. Setup Environment

```bash
cd apartment-hunter
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Search Criteria

Edit `config/search_criteria.json`:

```json
{
  "locations": ["Vaudreuil-Dorion, QC", "Montreal, QC"],
  "max_price": 1800,
  "min_price": 800,
  "bedrooms": ["1 bedroom", "2 bedrooms"],
  "keywords": ["parking", "pets allowed"],
  "sources": ["kijiji", "craigslist", "facebook"],
  "radius_km": 15
}
```

### 3. Set Up Credentials (Optional)

Edit `config/.env` for Facebook scraping and email notifications:

```bash
FB_EMAIL=your_email@example.com
FB_PASSWORD=your_password
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USER=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
```

### 4. Run the Scraper

```bash
python main.py
```

## 🔧 Configuration Options

### Search Criteria (`config/search_criteria.json`)

| Field | Type | Description |
|-------|------|-------------|
| `locations` | array | Cities/areas to search |
| `max_price` | number | Maximum monthly rent |
| `min_price` | number | Minimum monthly rent |
| `bedrooms` | array | Desired bedroom counts (e.g., "1 bedroom", "2 bedrooms") |
| `keywords` | array | Keywords to look for in listings |
| `sources` | array | Which scrapers to use: "facebook", "kijiji", "craigslist" |
| `radius_km` | number | Search radius in kilometers |

## 📊 Output

After running, you'll get:

1. **CSV Files**: 
   - `data/raw_listings_TIMESTAMP.csv` - All scraped listings
   - `data/processed_listings.csv` - Filtered and enriched listings

2. **Interactive Maps**:
   - `data/apartments_map.html` - Clickable markers with listing details
   - `data/apartments_heatmap.html` - Density visualization

3. **Console Output**: Summary of findings and new listings

## ⚙️ Automation

### Option A: Simple Manual Run
```bash
python main.py
```

### Option B: Scheduled with Python
Add to `main.py`:
```python
import schedule
import time

schedule.every().day.at("08:00").do(main)
schedule.every().day.at("18:00").do(main)

while True:
    schedule.run_pending()
    time.sleep(60)
```

### Option C: Cron Job (Linux/Mac)
```bash
crontab -e
# Add:
0 8,18 * * * /path/to/venv/bin/python /path/to/main.py
```

### Option D: Windows Task Scheduler
Create a scheduled task to run `main.py` twice daily.

## 🌐 Source-Specific Notes

### Craigslist ✅
- Works out of the box
- No login required
- Simple HTML structure

### Kijiji ⚠️
- May return 403 errors due to bot protection
- Consider using residential proxies for production
- No login required

### Facebook Marketplace 🔐
- Requires Playwright: `pip install playwright && playwright install chromium`
- Requires valid Facebook credentials
- May need manual CAPTCHA solving on first run
- Cookies are saved for subsequent runs
- Use non-headless mode initially to handle challenges

## 🛠️ Troubleshooting

### Kijiji returns 403 Forbidden
- Kijiji has anti-bot measures
- Try reducing request frequency
- Consider using proxies for production use

### Facebook scraper fails
- Ensure Playwright is installed: `pip install playwright && playwright install chromium`
- Add your credentials to `config/.env`
- First run may require manual CAPTCHA solving
- Check for 2FA prompts

### No listings found
- Check your search criteria in `config/search_criteria.json`
- Verify locations match the target websites' supported areas
- Try widening price range or bedroom options

### Geocoding fails
- The built-in geocoder uses free Nominatim service
- Rate limited to 1 request/second
- Consider using Google Maps API for better accuracy

## 📝 Maintenance

- **Weekly**: Check if scrapers still work (websites change their HTML)
- **Monthly**: Update dependencies with `pip install --upgrade -r requirements.txt`
- **As needed**: Adjust search criteria based on market conditions

## ⚠️ Legal & Ethical Considerations

1. **Respect robots.txt**: Check each website's robots.txt file
2. **Rate limiting**: Built-in delays prevent overwhelming servers
3. **Terms of Service**: Review each site's ToS before scraping
4. **Data usage**: Use scraped data for personal use only
5. **Privacy**: Don't redistribute personal information from listings

## 🎯 Next Steps

1. **Run initial scrape**: `python main.py`
2. **Review results**: Check `data/processed_listings.csv`
3. **Open map**: Open `data/apartments_map.html` in browser
4. **Set up automation**: Choose scheduling option above
5. **Monitor**: Check logs and adjust criteria as needed

## 📞 Support

For issues:
1. Check the troubleshooting section above
2. Review error messages in console output
3. Verify configuration files are correct
4. Ensure all dependencies are installed

---

**Happy apartment hunting! 🏡**
