-- Supabase PostgreSQL Schema for Dhaka-Flix Media Hub
-- This creates the same structure as your SQLite database

CREATE TABLE IF NOT EXISTS files (
    id SERIAL PRIMARY KEY,
    title TEXT,
    year INTEGER,
    quality TEXT,
    category TEXT,
    file_size TEXT,
    url TEXT NOT NULL UNIQUE,
    season INTEGER,
    episode INTEGER,
    raw_name TEXT NOT NULL,
    seen_this_scan INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_files_url ON files(url);
CREATE INDEX IF NOT EXISTS idx_files_title ON files(title);
CREATE INDEX IF NOT EXISTS idx_files_category ON files(category);
CREATE INDEX IF NOT EXISTS idx_files_year ON files(year);
CREATE INDEX IF NOT EXISTS idx_files_season_episode ON files(season, episode);

-- Enable Row Level Security (RLS) - optional but recommended
ALTER TABLE files ENABLE ROW LEVEL SECURITY;

-- Create a policy to allow read access (adjust as needed)
CREATE POLICY "Allow read access to files" ON files
    FOR SELECT USING (true);

-- Create a policy to allow insert/update (adjust as needed)
CREATE POLICY "Allow insert/update access to files" ON files
    FOR ALL USING (true);