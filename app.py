#!/usr/bin/env python3
"""
Dhaka-Flix Media Hub - A modern web-based media discovery and download manager

Copyright (c) 2025 Dhaka-Flix Media Hub
Licensed under the MIT License - see LICENSE file for details
"""

import sqlite3
import os
import uuid
import subprocess
import threading
from flask import Flask, request, jsonify, Response, make_response

# --- Configuration ---
DB_NAME = "links.db"  # Simplified to use root directory

# Correctly configure Flask to serve static files from the root directory
app = Flask(__name__, static_folder='.', static_url_path='')

def query_db(search_term, category, year, quality, sort_by):
    """Queries the database with multiple filters and sorting."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = "SELECT * FROM files WHERE title LIKE ?"
    params = [f'%{search_term}%']

    if category:
        query += " AND category = ?"
        params.append(category)
    if year:
        query += " AND year = ?"
        params.append(year)
    if quality:
        query += " AND quality LIKE ?"
        params.append(f'%{quality}%')

    # Sorting logic
    if sort_by == 'title_asc':
        query += " ORDER BY title ASC, season ASC, episode ASC"
    elif sort_by == 'title_desc':
        query += " ORDER BY title DESC, season ASC, episode ASC"
    elif sort_by == 'year_desc':
        query += " ORDER BY year DESC, title ASC, season ASC, episode ASC"
    elif sort_by == 'year_asc':
        query += " ORDER BY year ASC, title ASC, season ASC, episode ASC"
    elif sort_by == 'size_desc':
        query += " ORDER BY LENGTH(file_size) DESC, file_size DESC"
    else:
        query += " ORDER BY title ASC, season ASC, episode ASC"

    results = cursor.execute(query, tuple(params)).fetchall()
    conn.close()
    return [dict(row) for row in results]

def group_tv_shows(files):
    """Group files into TV shows with seasons and episodes using folder structure."""
    grouped = {}
    
    for file in files:
        # Check if this file is from a TV show structure (has Season folder in URL)
        is_tv_show = 'Season' in file['url'] or file['season'] is not None
        
        # Create a unique key for each show
        show_key = f"{file['title']}_{file['year'] or 'unknown'}"
        
        if show_key not in grouped:
            grouped[show_key] = {
                'title': file['title'],
                'year': file['year'],
                'category': file['category'],
                'is_tv_show': is_tv_show,
                'seasons': {},
                'movies': []  # For non-TV content
            }
        
        show = grouped[show_key]
        
        # If any file in this group is a TV show, mark the whole group as TV show
        if is_tv_show:
            show['is_tv_show'] = True
        
        if is_tv_show and file['season'] is not None:
            # It's a TV show episode
            season_num = file['season']
            
            if season_num not in show['seasons']:
                show['seasons'][season_num] = {
                    'season_number': season_num,
                    'episodes': [],
                    'total_episodes': 0
                }
            
            show['seasons'][season_num]['episodes'].append(file)
            show['seasons'][season_num]['total_episodes'] += 1
        else:
            # It's a movie or single file (or TV show file without proper season/episode info)
            show['movies'].append(file)
    
    # Sort episodes within each season
    for show in grouped.values():
        for season in show['seasons'].values():
            season['episodes'].sort(key=lambda x: x['episode'] or 0)
    
    # If a show has both seasons and movies, and the movies are actually episodes
    # (detected by having Season in URL), move them to appropriate seasons
    for show in grouped.values():
        if show['is_tv_show'] and show['movies']:
            movies_to_remove = []
            for movie in show['movies']:
                if 'Season' in movie['url']:
                    # Try to extract season from URL
                    import re
                    from urllib.parse import unquote
                    url_parts = unquote(movie['url']).split('/')
                    for part in url_parts:
                        season_match = re.match(r'Season\s+(\d+)', part, re.IGNORECASE)
                        if season_match:
                            season_num = int(season_match.group(1))
                            if season_num not in show['seasons']:
                                show['seasons'][season_num] = {
                                    'season_number': season_num,
                                    'episodes': [],
                                    'total_episodes': 0
                                }
                            show['seasons'][season_num]['episodes'].append(movie)
                            show['seasons'][season_num]['total_episodes'] += 1
                            movies_to_remove.append(movie)
                            break
            
            # Remove movies that were moved to seasons
            for movie in movies_to_remove:
                show['movies'].remove(movie)
    
    return list(grouped.values())

@app.route('/')
def index():
    """Serves the main index.html page as a static file."""
    # This is the corrected way to serve the file
    return app.send_static_file('index.html')

@app.route('/search', methods=['GET'])
def search():
    """API endpoint for searching files."""
    term = request.args.get('term', '')
    category = request.args.get('category', '')
    year = request.args.get('year', '')
    quality = request.args.get('quality', '')
    sort_by = request.args.get('sort_by', 'title_asc')
    
    results = query_db(term, category, year, quality, sort_by)
    grouped_results = group_tv_shows(results)
    
    return jsonify(grouped_results)

# --- FIX: Changed route from '/filters' to '/get-filters' to match frontend request ---
@app.route('/get-filters', methods=['GET'])
def get_filters():
    """API endpoint to get distinct values for filter dropdowns."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    categories = [row[0] for row in cursor.execute("SELECT DISTINCT category FROM files WHERE category IS NOT NULL ORDER BY category").fetchall()]
    years = [row[0] for row in cursor.execute("SELECT DISTINCT year FROM files WHERE year IS NOT NULL ORDER BY year DESC").fetchall()]
    
    # Get all qualities, split them, and find unique values
    qualities_results = cursor.execute("SELECT DISTINCT quality FROM files WHERE quality IS NOT NULL").fetchall()
    all_qualities = set()
    for row in qualities_results:
        parts = [p.strip() for p in row[0].split(',')]
        all_qualities.update(parts)
    
    conn.close()
    
    return jsonify({
        'categories': categories,
        'years': years,
        'qualities': sorted(list(all_qualities))
    })

@app.route('/show/<show_title>/<int:year>', methods=['GET'])
def get_show_details(show_title, year):
    """Get detailed information about a specific TV show."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Get all files for this show
    results = cursor.execute("""
        SELECT * FROM files 
        WHERE title = ? AND (year = ? OR year IS NULL)
        ORDER BY season ASC, episode ASC
    """, (show_title, year)).fetchall()
    
    conn.close()
    
    if not results:
        return jsonify({'error': 'Show not found'}), 404
    
    files = [dict(row) for row in results]
    grouped = group_tv_shows(files)
    
    return jsonify(grouped[0] if grouped else {})

@app.route('/download', methods=['POST'])
def download():
    """API endpoint to create and send a .crawljob file for JDownloader2."""
    data = request.get_json()
    urls_to_download = data.get('urls') # Expecting a list of URLs
    download_name = data.get('name', 'download')  # Optional name for the download

    if not urls_to_download or not isinstance(urls_to_download, list):
        return jsonify({'status': 'error', 'message': 'No URLs provided or invalid format'}), 400

    try:
        # Create crawljob content (simple text format that JDownloader definitely supports)
        crawljob_lines = []
        
        # Add header comment
        crawljob_lines.append(f"# Dhaka-Flix Media Hub - {download_name}")
        crawljob_lines.append(f"# Generated on {uuid.uuid4()}")
        crawljob_lines.append("")
        
        # Add package settings
        crawljob_lines.append("autoStart=TRUE")
        crawljob_lines.append("autoConfirm=TRUE")
        crawljob_lines.append(f"packageName={download_name}")
        crawljob_lines.append("")
        
        # Add all URLs
        for url in urls_to_download:
            crawljob_lines.append(f"text={url}")
        
        # Join all lines
        crawljob_content = "\n".join(crawljob_lines)
        
        # Create filename for download
        safe_name = "".join(c for c in download_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        filename = f"{safe_name}.crawljob"
        
        # Create response with crawljob file for download
        response = make_response(crawljob_content)
        response.headers['Content-Type'] = 'text/plain'
        response.headers['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.headers['Content-Length'] = len(crawljob_content.encode('utf-8'))
        
        print(f"Sending crawljob file '{download_name}' with {len(urls_to_download)} link(s) to browser.")
        return response
        
    except Exception as e:
        print(f"ERROR: Could not create .dlc file: {e}")
        return jsonify({'status': 'error', 'message': 'Failed to create download file.'}), 500

@app.route('/update-database', methods=['POST'])
def update_database():
    """API endpoint to trigger database update using scrapper_fixed.py."""
    import subprocess
    import threading
    
    def run_scraper():
        """Run the scraper in a separate thread."""
        try:
            print("🔄 Starting database update...")
            result = subprocess.run(['python3', 'scrapper_fixed.py'], 
                                  capture_output=True, text=True, timeout=3600)  # 1 hour timeout
            
            if result.returncode == 0:
                print("✅ Database update completed successfully")
            else:
                print(f"❌ Database update failed: {result.stderr}")
        except subprocess.TimeoutExpired:
            print("⏰ Database update timed out after 1 hour")
        except Exception as e:
            print(f"❌ Error running scraper: {e}")
    
    # Start scraper in background thread
    scraper_thread = threading.Thread(target=run_scraper, daemon=True)
    scraper_thread.start()
    
    return jsonify({
        'status': 'success', 
        'message': 'Database update started in background. This may take several minutes to complete.'
    })

if __name__ == '__main__':
    # Ensure the DB file exists before starting
    if not os.path.exists(DB_NAME):
        print(f"Database not found at {DB_NAME}. Please run the scraper first.")
        # You could optionally run the scraper here automatically
        # from scraper import run_scraper
        # run_scraper()
    
    app.run(host='0.0.0.0', port=8847, debug=True)

