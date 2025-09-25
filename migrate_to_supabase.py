#!/usr/bin/env python3
"""
Migration script to export SQLite data to CSV for Supabase import
"""

import sqlite3
import csv
import os
from datetime import datetime

def export_sqlite_to_csv():
    """Export SQLite data to CSV format for Supabase import."""
    
    print("🔄 Starting SQLite to CSV export...")
    
    # Connect to SQLite database
    conn = sqlite3.connect('links.db')
    cursor = conn.cursor()
    
    # Get total count
    total_count = cursor.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    print(f"📊 Total records to export: {total_count:,}")
    
    # Export to CSV
    csv_filename = 'files_export.csv'
    
    with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        
        # Write header (excluding id since PostgreSQL will auto-generate)
        writer.writerow([
            'title', 'year', 'quality', 'category', 'file_size', 
            'url', 'season', 'episode', 'raw_name', 'seen_this_scan'
        ])
        
        # Export data in batches
        batch_size = 10000
        offset = 0
        exported = 0
        
        while True:
            rows = cursor.execute("""
                SELECT title, year, quality, category, file_size, 
                       url, season, episode, raw_name, seen_this_scan
                FROM files 
                ORDER BY id 
                LIMIT ? OFFSET ?
            """, (batch_size, offset)).fetchall()
            
            if not rows:
                break
            
            writer.writerows(rows)
            exported += len(rows)
            offset += batch_size
            
            print(f"📤 Exported {exported:,} / {total_count:,} records ({exported/total_count*100:.1f}%)")
    
    conn.close()
    
    # Get file size
    file_size = os.path.getsize(csv_filename) / (1024 * 1024)  # MB
    
    print(f"✅ Export complete!")
    print(f"📁 File: {csv_filename}")
    print(f"📊 Size: {file_size:.1f} MB")
    print(f"🎯 Records: {exported:,}")
    
    return csv_filename

def create_supabase_import_instructions():
    """Create instructions for importing to Supabase."""
    
    instructions = """
# Supabase Import Instructions

## Step 1: Create the table in Supabase
1. Go to your Supabase dashboard: https://app.supabase.com/project/melfkeuigdfvcniipurb
2. Navigate to SQL Editor
3. Run the SQL from `supabase_schema.sql`

## Step 2: Import the CSV data
1. Go to Table Editor in Supabase dashboard
2. Select the `files` table
3. Click "Insert" → "Import data from CSV"
4. Upload the `files_export.csv` file
5. Map the columns correctly
6. Start the import

## Step 3: Verify the import
Run this query in SQL Editor to check:
```sql
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT category) as categories,
    MIN(year) as earliest_year,
    MAX(year) as latest_year
FROM files;
```

## Step 4: Update your Flask app
The `app_supabase.py` file has been created with the necessary changes.
"""
    
    with open('SUPABASE_IMPORT_INSTRUCTIONS.md', 'w') as f:
        f.write(instructions)
    
    print("📋 Created import instructions: SUPABASE_IMPORT_INSTRUCTIONS.md")

if __name__ == "__main__":
    try:
        csv_file = export_sqlite_to_csv()
        create_supabase_import_instructions()
        
        print("\n🎉 Migration preparation complete!")
        print("📋 Next steps:")
        print("1. Run the SQL schema in Supabase")
        print("2. Import the CSV file to Supabase")
        print("3. Update your app to use the new database")
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")