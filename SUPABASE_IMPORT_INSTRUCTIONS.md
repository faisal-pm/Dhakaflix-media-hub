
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
