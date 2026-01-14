import pandas as pd
import os
import re
import time
from typing import List, Dict, Any, Optional

try:
    import requests
    from bs4 import BeautifulSoup
    SCRAPING_AVAILABLE = True
except ImportError:
    SCRAPING_AVAILABLE = False

try:
    import cloudscraper
    CLOUDSCRAPER_AVAILABLE = True
except ImportError:
    CLOUDSCRAPER_AVAILABLE = False

try:
    from duckduckgo_search import DDGS
    DDGS_AVAILABLE = True
except ImportError:
    DDGS_AVAILABLE = False

class DataLoader:
    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.df = None
        self.perfumes = []
        self.image_cache = {}  # Cache for image URLs to avoid repeated requests
    
    def format_perfume_name(self, name: str) -> str:
        """Format perfume name: capitalize words and replace hyphens with spaces"""
        if not name or name.lower() == 'nan':
            return ''
        # Replace hyphens with spaces
        name = name.replace('-', ' ')
        # Capitalize each word
        words = name.split()
        formatted_words = [word.capitalize() for word in words]
        return ' '.join(formatted_words)
    
    def format_brand_name(self, brand: str) -> str:
        """Format brand name: capitalize words"""
        if not brand or brand.lower() == 'nan':
            return ''
        # Handle hyphenated brands (e.g., "jean-paul-gaultier" -> "Jean-Paul Gaultier")
        words = brand.replace('-', ' ').split()
        formatted_words = [word.capitalize() for word in words]
        return ' '.join(formatted_words)
    
    def fetch_image_url_from_fragrantica(self, url: str) -> Optional[str]:
        """Fetch the image URL from the Fragrantica perfume page (og:image meta tag)"""
        if not url:
            return None
        
        cache_key = f"fragrantica:{url}"
        
        # Check cache first
        if cache_key in self.image_cache:
            return self.image_cache[cache_key]
        
        try:
            # Use cloudscraper to bypass Cloudflare protection
            if CLOUDSCRAPER_AVAILABLE:
                scraper = cloudscraper.create_scraper(
                    browser={
                        'browser': 'chrome',
                        'platform': 'windows',
                        'desktop': True
                    }
                )
                response = scraper.get(url, timeout=15)
            elif SCRAPING_AVAILABLE:
                # Fallback to regular requests
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                }
                response = requests.get(url, headers=headers, timeout=15)
            else:
                return None
            
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try og:image meta tag (most reliable)
            og_image = soup.find('meta', property='og:image')
            if og_image and og_image.get('content'):
                image_url = og_image.get('content')
                if image_url:
                    # Ensure full URL
                    if image_url.startswith('//'):
                        image_url = 'https:' + image_url
                    self.image_cache[cache_key] = image_url
                    print(f"Found og:image for {url[:50]}...: {image_url[:50]}...")
                    return image_url
            
            # Try to find the main perfume image in the page
            img_tags = soup.find_all('img')
            for img in img_tags:
                src = img.get('src') or img.get('data-src')
                if src and ('perfume' in src.lower() or 'fragrance' in src.lower()):
                    if not any(skip in src.lower() for skip in ['logo', 'icon', 'banner', 'ad']):
                        if src.startswith('//'):
                            src = 'https:' + src
                        elif src.startswith('/'):
                            src = 'https://www.fragrantica.com' + src
                        self.image_cache[cache_key] = src
                        print(f"Found img tag for {url[:50]}...: {src[:50]}...")
                        return src
            
            self.image_cache[cache_key] = None
            return None
            
        except Exception as e:
            print(f"Error fetching from Fragrantica page {url}: {e}")
            self.image_cache[cache_key] = None
            return None
    
    def generate_image_url(self, url: str, brand: str, name: str, fetch_from_web: bool = False) -> str:
        """Get image URL by fetching from Fragrantica page, with fallback to constructed URL
        
        Args:
            url: Fragrantica perfume URL
            brand: Brand name
            name: Perfume name
            fetch_from_web: If True, fetch from actual Fragrantica page (slower). If False, use fallback (faster).
        """
        if not brand and not name:
            return ''
        
        # Try to fetch from Fragrantica page if requested
        if fetch_from_web and url:
            fetched_url = self.fetch_image_url_from_fragrantica(url)
            if fetched_url:
                return fetched_url
        
        # Fallback: construct URL from path (original method - fast)
        if not url or 'fragrantica.com' not in url:
            return ''
        try:
            url_parts = url.split('/perfume/')
            if len(url_parts) > 1:
                path_part = url_parts[1].replace('.html', '')
                path_part = re.sub(r'-\d+$', '', path_part)
                path_part = path_part.strip()
                if path_part:
                    image_name = path_part.lower()
                else:
                    brand_clean = brand.lower().replace(' ', '-').replace("'", '').replace('.', '')
                    name_clean = name.lower().replace(' ', '-').replace("'", '').replace('.', '')
                    image_name = f"{brand_clean}-{name_clean}"
            else:
                brand_clean = brand.lower().replace(' ', '-').replace("'", '').replace('.', '')
                name_clean = name.lower().replace(' ', '-').replace("'", '').replace('.', '')
                image_name = f"{brand_clean}-{name_clean}"
            
            if image_name:
                return f"https://www.fragrantica.com/images/perfume/{image_name}.jpg"
            return ''
        except Exception as e:
            return ''
        
    def load_data(self) -> List[Dict[str, Any]]:
        """Load and preprocess CSV data"""
        # Read CSV with semicolon delimiter
        # Try multiple encodings to handle different file encodings
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        self.df = None
        
        for encoding in encodings:
            try:
                self.df = pd.read_csv(self.csv_path, sep=';', encoding=encoding)
                break
            except UnicodeDecodeError:
                continue
        
        if self.df is None:
            raise ValueError(f"Could not read CSV file with any of the tried encodings: {encodings}")
        
        # Convert to list of dictionaries
        self.perfumes = []
        for idx, row in self.df.iterrows():
            raw_name = str(row.get('Perfume', ''))
            raw_brand = str(row.get('Brand', ''))
            raw_url = str(row.get('url', ''))
            
            # Format names
            formatted_name = self.format_perfume_name(raw_name)
            formatted_brand = self.format_brand_name(raw_brand)
            
            # Generate image URL using fallback method (fast)
            # Actual fetching from Fragrantica pages will be done on-demand via API endpoint
            image_url = self.generate_image_url(raw_url, raw_brand, raw_name, fetch_from_web=False)
            
            perfume = {
                'id': idx,
                'url': raw_url,
                'name': formatted_name if formatted_name else raw_name,
                'name_raw': raw_name,  # Keep raw name for search
                'brand': formatted_brand if formatted_brand else raw_brand,
                'brand_raw': raw_brand,  # Keep raw brand for search
                'image_url': image_url,
                'country': str(row.get('Country', '')),
                'gender': str(row.get('Gender', '')),
                'rating_value': str(row.get('Rating Value', '')),
                'rating_count': str(row.get('Rating Count', '')),
                'year': str(row.get('Year', '')),
                'top_notes': str(row.get('Top', '')),
                'middle_notes': str(row.get('Middle', '')),
                'base_notes': str(row.get('Base', '')),
                'perfumer1': str(row.get('Perfumer1', '')),
                'perfumer2': str(row.get('Perfumer2', '')),
                'mainaccord1': str(row.get('mainaccord1', '')),
                'mainaccord2': str(row.get('mainaccord2', '')),
                'mainaccord3': str(row.get('mainaccord3', '')),
                'mainaccord4': str(row.get('mainaccord4', '')),
                'mainaccord5': str(row.get('mainaccord5', '')),
            }
            
            # Create searchable text field (use raw names for better search)
            searchable_text = ' '.join([
                perfume['name_raw'],
                perfume['brand_raw'],
                perfume['top_notes'],
                perfume['middle_notes'],
                perfume['base_notes'],
                perfume['mainaccord1'],
                perfume['mainaccord2'],
                perfume['mainaccord3'],
                perfume['mainaccord4'],
                perfume['mainaccord5']
            ]).lower()
            perfume['searchable_text'] = searchable_text
            
            # Get all accords
            accords = [
                perfume['mainaccord1'],
                perfume['mainaccord2'],
                perfume['mainaccord3'],
                perfume['mainaccord4'],
                perfume['mainaccord5']
            ]
            perfume['accords'] = [a for a in accords if a and str(a).lower() != 'nan' and str(a).strip()]
            
            self.perfumes.append(perfume)
        
        return self.perfumes
    
    def get_perfume_by_id(self, perfume_id: int) -> Dict[str, Any]:
        """Get perfume by ID"""
        if 0 <= perfume_id < len(self.perfumes):
            return self.perfumes[perfume_id]
        return None
    
    def get_all_perfumes(self) -> List[Dict[str, Any]]:
        """Get all perfumes"""
        return self.perfumes
    
    def get_perfumes_by_ids(self, perfume_ids: List[int]) -> List[Dict[str, Any]]:
        """Get multiple perfumes by their IDs"""
        return [self.perfumes[pid] for pid in perfume_ids if 0 <= pid < len(self.perfumes)]
    
    def refresh_perfume_image(self, perfume_id: int) -> Optional[str]:
        """Fetch and update the image URL for a specific perfume from its Fragrantica page"""
        if 0 <= perfume_id < len(self.perfumes):
            perfume = self.perfumes[perfume_id]
            url = perfume.get('url', '')
            brand = perfume.get('brand_raw', perfume.get('brand', ''))
            name = perfume.get('name_raw', perfume.get('name', ''))
            
            # Fetch the actual image URL from Fragrantica page
            image_url = self.generate_image_url(url, brand, name, fetch_from_web=True)
            
            # Update the perfume's image URL
            if image_url:
                perfume['image_url'] = image_url
                return image_url
        return None
