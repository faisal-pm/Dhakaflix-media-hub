#!/usr/bin/env python3
"""
Fixed Fast Scraper - Properly targets media files only
This version correctly identifies and parses actual media files.
"""

import requests
import sqlite3
import re
import os
import time
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, unquote
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Configuration
BASE_URLS = [
    "http://172.16.50.7/DHAKA-FLIX-7/",
    "http://172.16.50.14/DHAKA-FLIX-14/",
    "http://172.16.50.12/DHAKA-FLIX-12/",
    "http://172.16.50.9/DHAKA-FLIX-9/"
]

EXCLUDED_URLS = [
    "http://172.16.50.9/DHAKA-FLIX-9/Documentary/",
    "http://172.16.50.9/DHAKA-FLIX-9/WWE%20%26%20AEW%20Wrestling/",
    "http://172.16.50.9/DHAKA-FLIX-9/Tutorial/"
]

DB_NAME = "links.db"
MAX_WORKERS = 8
TIMEOUT = 15
BATCH_SIZE = 200

# Media file extensions we care about
MEDIA_EXTENSIONS = {
    '.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm', '.m4v',
    '.mpg', '.mpeg', '.3gp', '.ts', '.vob', '.rmvb', '.divx', '.xvid'
}

# Extensions to ignore completely
IGNORE_EXTENSIONS = {
    '.txt', '.log', '.nfo', '.srt', '.sub', '.idx', '.jpg', '.jpeg', 
    '.png', '.gif', '.bmp', '.ico', '.css', '.js', '.html', '.htm',
    '.xml', '.json', '.md', '.pdf', '.doc', '.docx', '.zip', '.rar',
    '.7z', '.tar', '.gz', '.exe', '.msi', '.dmg', '.iso'
}

# Thread-safe globals
file_batch = []
batch_lock = threading.Lock()
stats = {'files': 0, 'dirs': 0, 'errors': 0, 'skipped': 0}
stats_lock = threading.Lock()

def setup_database():
    """Setup clean database."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Performance settings
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA cache_size=20000")
    cursor.execute("PRAGMA temp_store=MEMORY")
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, year INTEGER, quality TEXT, category TEXT,
            file_size TEXT, url TEXT NOT NULL UNIQUE, season INTEGER,
            episode INTEGER, raw_name TEXT NOT NULL,
            seen_this_scan INTEGER DEFAULT 0
        )
    ''')
    
    cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_url ON files(url)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_title ON files(title)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_category ON files(category)")
    
    conn.commit()
    conn.close()
    print("✅ Database ready")

def is_media_file(filename):
    """Check if filename is a media file."""
    if not filename:
        return False
    
    # Get extension
    ext = os.path.splitext(filename.lower())[1]
    
    # Skip ignored extensions
    if ext in IGNORE_EXTENSIONS:
        return False
    
    # Accept known media extensions
    if ext in MEDIA_EXTENSIONS:
        return True
    
    # Accept files without extensions that look like media
    if not ext:
        # Check if it looks like a media file based on content
        name_lower = filename.lower()
        media_indicators = ['1080p', '720p', '480p', 'bluray', 'webrip', 'hdrip', 'dvdrip', 'brrip']
        return any(indicator in name_lower for indicator in media_indicators)
    
    return False

def should_skip_directory(url):
    """Check if directory should be skipped."""
    if url in EXCLUDED_URLS:
        return True
    
    # Skip common non-media directories
    skip_patterns = [
        'sample', 'trailer', 'subtitle', 'extra', 'bonus',
        'documentary', 'tutorial', 'wwe', 'wrestling'
    ]
    
    url_lower = url.lower()
    return any(pattern in url_lower for pattern in skip_patterns)

def extract_metadata(filename, url):
    """Extract metadata from filename and URL using folder structure."""
    # Parse URL path
    path_parts = [unquote(part) for part in urlparse(url).path.strip('/').split('/')]
    path_parts = [p for p in path_parts if p and 'DHAKA-FLIX' not in p]
    
    # Initialize metadata
    info = {
        'title': None,
        'year': None,
        'quality': None,
        'category': 'Unknown',
        'file_size': 'N/A',
        'url': url,
        'season': None,
        'episode': None,
        'raw_name': filename
    }
    
    # Extract category (first folder after server name)
    if path_parts:
        info['category'] = path_parts[0]
    
    # Look for show folder with year info
    # Pattern: "Show Name (TV Series YYYY–YYYY) Quality"
    show_folder = None
    for part in path_parts:
        if 'TV Series' in part or '(' in part:
            show_folder = part
            break
    
    if show_folder:
        # Extract title and year from show folder
        # Pattern: "2 Broke Girls (TV Series 2011–2017) 720p"
        title_match = re.match(r'^(.+?)\s*\((?:TV Series\s*)?(\d{4})(?:[–-]\d{4})?\)', show_folder)
        if title_match:
            info['title'] = title_match.group(1).strip()
            info['year'] = int(title_match.group(2))
        else:
            # Fallback: use the whole folder name as title
            info['title'] = re.sub(r'\s*\(.*?\)', '', show_folder).strip()
        
        # Extract quality from show folder
        quality_match = re.search(r'\b(2160p|1080p|720p|480p|BluRay|WebRip|WebDL|HDRip|DVDRip|BRRip)\b', show_folder, re.IGNORECASE)
        if quality_match:
            info['quality'] = quality_match.group(1)
    
    # Extract season from folder structure
    # Look for "Season X" folder
    for part in path_parts:
        season_match = re.match(r'Season\s+(\d+)', part, re.IGNORECASE)
        if season_match:
            info['season'] = int(season_match.group(1))
            break
    
    # Extract episode from filename
    # Pattern: S01E01, s01e01, etc.
    episode_match = re.search(r'[Ss](\d{1,2})[Ee](\d{1,2})', filename)
    if episode_match:
        # Verify season matches folder structure
        file_season = int(episode_match.group(1))
        if info['season'] is None:
            info['season'] = file_season
        elif info['season'] != file_season:
            # Use filename season if different from folder
            info['season'] = file_season
        
        info['episode'] = int(episode_match.group(2))
    
    # Extract additional quality info from filename if not found in folder
    if not info['quality']:
        filename_lower = filename.lower()
        quality_patterns = [
            (r'\b2160p\b', '2160p'),
            (r'\b1080p\b', '1080p'),
            (r'\b720p\b', '720p'),
            (r'\b480p\b', '480p'),
            (r'\bbluray\b', 'BluRay'),
            (r'\bweb-?rip\b', 'WebRip'),
            (r'\bweb-?dl\b', 'WebDL'),
            (r'\bhdrip\b', 'HDRip'),
            (r'\bdvdrip\b', 'DVDRip'),
            (r'\bbrrip\b', 'BRRip')
        ]
        
        for pattern, qual in quality_patterns:
            if re.search(pattern, filename_lower):
                info['quality'] = qual
                break
    
    # Fallback title extraction from filename if not found in folder
    if not info['title']:
        # Clean filename
        title = filename.replace('.', ' ').replace('_', ' ').replace('-', ' ')
        
        # Remove extension
        title = os.path.splitext(title)[0]
        
        # Remove season/episode info
        title = re.sub(r'[Ss]\d{1,2}[Ee]\d{1,2}.*', '', title).strip()
        
        # Remove quality info
        title = re.sub(r'\b(2160p|1080p|720p|480p|BluRay|WebRip|WebDL|HDRip|DVDRip|BRRip)\b.*', '', title, flags=re.IGNORECASE).strip()
        
        # Remove year
        title = re.sub(r'\b(19[89]\d|20[0-2]\d)\b', '', title).strip()
        
        # Clean up extra spaces
        title = re.sub(r'\s+', ' ', title).strip()
        
        info['title'] = title if title else filename
    
    # Extract year from filename if not found in folder
    if not info['year']:
        year_match = re.search(r'\b(19[89]\d|20[0-2]\d)\b', filename)
        if year_match:
            info['year'] = int(year_match.group(1))
    
    return info

def scrape_directory(url, session):
    """Scrape a directory and return files and subdirectories."""
    if should_skip_directory(url):
        with stats_lock:
            stats['skipped'] += 1
        return [], []
    
    try:
        response = session.get(url, timeout=TIMEOUT)
        if response.status_code != 200:
            with stats_lock:
                stats['errors'] += 1
            return [], []
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        files = []
        directories = []
        
        # Look for file listing tables (common in directory listings)
        rows = soup.find_all('tr')
        
        for row in rows:
            # Find link in the row
            link = row.find('a')
            if not link or not link.get('href'):
                continue
            
            href = link.get('href')
            if href.startswith('?') or href == '../' or href.startswith('#'):
                continue
            
            absolute_url = urljoin(url, href)
            link_text = link.get_text(strip=True)
            
            # Skip empty or navigation links
            if not link_text or link_text in ['Parent Directory', 'Name', 'Last modified', 'Size', 'Description']:
                continue
            
            if href.endswith('/'):
                # It's a directory
                if link_text and not should_skip_directory(absolute_url):
                    directories.append(absolute_url)
            else:
                # It's a file - check if it's a media file
                if is_media_file(link_text):
                    # Try to extract file size from the same row
                    size_text = "N/A"
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 3:  # Usually: name, date, size
                        size_cell = cells[-1]  # Last cell is usually size
                        size_text = size_cell.get_text(strip=True)
                        # Clean up size text
                        if size_text and not re.match(r'^\d+(\.\d+)?\s*[KMGT]?B?$', size_text, re.IGNORECASE):
                            size_text = "N/A"
                    
                    file_info = extract_metadata(link_text, absolute_url)
                    file_info['file_size'] = size_text
                    files.append(file_info)
        
        with stats_lock:
            stats['files'] += len(files)
            stats['dirs'] += 1
        
        return files, directories
        
    except Exception as e:
        print(f"❌ Error scraping {url}: {e}")
        with stats_lock:
            stats['errors'] += 1
        return [], []

def process_url_tree(start_urls, session, max_depth=6):
    """Process URL tree breadth-first with threading."""
    current_level = list(start_urls)
    depth = 0
    
    while current_level and depth < max_depth:
        print(f"📂 Level {depth + 1}: Processing {len(current_level)} directories...")
        
        next_level = []
        level_files = []
        
        # Process current level in parallel
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_to_url = {executor.submit(scrape_directory, url, session): url for url in current_level}
            
            for future in as_completed(future_to_url):
                try:
                    files, dirs = future.result()
                    level_files.extend(files)
                    next_level.extend(dirs)
                except Exception as e:
                    print(f"❌ Error: {e}")
        
        # Add files to batch
        if level_files:
            with batch_lock:
                file_batch.extend(level_files)
            
            print(f"✅ Level {depth + 1}: Found {len(level_files)} media files")
        
        current_level = next_level
        depth += 1
        
        # Show progress
        with stats_lock:
            print(f"📊 Total: {stats['files']} files, {stats['dirs']} dirs, {stats['errors']} errors")

def save_to_database():
    """Save all files to database."""
    if not file_batch:
        print("⚠️ No files to save")
        return
    
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Clear old data
    print("🧹 Clearing old data...")
    cursor.execute("DELETE FROM files")
    
    # Insert new data in batches
    print(f"💾 Saving {len(file_batch)} files...")
    
    for i in range(0, len(file_batch), BATCH_SIZE):
        batch = file_batch[i:i + BATCH_SIZE]
        
        cursor.executemany("""
            INSERT INTO files 
            (title, year, quality, category, file_size, url, season, episode, raw_name, seen_this_scan)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, [
            (f['title'], f['year'], f['quality'], f['category'], f['file_size'],
             f['url'], f['season'], f['episode'], f['raw_name'])
            for f in batch
        ])
        
        if i % (BATCH_SIZE * 5) == 0:
            print(f"💾 Saved {i + len(batch)} files...")
    
    conn.commit()
    final_count = cursor.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    conn.close()
    
    print(f"✅ Database updated: {final_count:,} media files saved")

def main():
    """Main function."""
    start_time = time.time()
    
    print("🎬 FIXED MEDIA SCRAPER")
    print("=" * 50)
    print(f"🔧 Workers: {MAX_WORKERS}, Timeout: {TIMEOUT}s")
    print(f"🎯 Target: Media files only (.mp4, .mkv, .avi, etc.)")
    
    setup_database()
    
    # Setup session
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (compatible; MediaScraper/1.0)'
    })
    
    adapter = requests.adapters.HTTPAdapter(
        pool_connections=MAX_WORKERS,
        pool_maxsize=MAX_WORKERS * 2,
        max_retries=1
    )
    session.mount('http://', adapter)
    
    try:
        # Process all base URLs
        process_url_tree(BASE_URLS, session)
        
        # Save to database
        save_to_database()
        
    except KeyboardInterrupt:
        print("\n⚠️ Interrupted by user")
        if file_batch:
            print("💾 Saving collected files...")
            save_to_database()
    
    finally:
        session.close()
        
        duration = time.time() - start_time
        
        print(f"\n🎉 SCRAPING COMPLETE!")
        print(f"⏱️  Duration: {duration // 60:.0f}m {duration % 60:.1f}s")
        print(f"📊 Media files found: {stats['files']:,}")
        print(f"📂 Directories processed: {stats['dirs']:,}")
        print(f"❌ Errors: {stats['errors']:,}")
        
        if stats['files'] > 0:
            rate = stats['files'] / duration
            print(f"🚀 Rate: {rate:.1f} files/second")

if __name__ == "__main__":
    main()