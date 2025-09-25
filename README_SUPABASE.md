# Dhaka-Flix Media Hub - Supabase Version

A modern web application for browsing and downloading media content, now powered by Supabase PostgreSQL for scalable cloud deployment.

## 🚀 New Features in Supabase Version

- **Cloud Database**: PostgreSQL hosted on Supabase (500MB free tier)
- **Vercel Ready**: Optimized for serverless deployment
- **Environment Variables**: Secure configuration management
- **Scalable**: Handles 200k+ media records efficiently

## 🔧 Setup Instructions

### 1. Environment Configuration

Copy the example environment file:
```bash
cp .env.example .env
```

Update `.env` with your Supabase credentials:
```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_anon_key_here
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key_here
DATABASE_URL=postgresql://postgres.your-project:[PASSWORD]@aws-0-us-west-1.pooler.supabase.com:6543/postgres
```

### 2. Database Setup

1. **Create Supabase Project**: Go to [Supabase Dashboard](https://app.supabase.com)
2. **Run Schema**: Execute `supabase_schema.sql` in SQL Editor
3. **Import Data**: Upload `files_export.csv` via Table Editor
4. **Verify**: Check that ~201k records were imported

### 3. Local Development

```bash
# Install dependencies
pip install -r requirements_supabase.txt

# Run the application
python app_supabase.py
```

Access at: http://localhost:8847

### 4. Vercel Deployment

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Set environment variables in Vercel dashboard
# - SUPABASE_URL
# - SUPABASE_ANON_KEY  
# - SUPABASE_SERVICE_ROLE_KEY
# - DATABASE_URL
```

## 📊 Database Migration

If you have an existing SQLite database:

1. **Export Data**:
   ```bash
   python migrate_to_supabase.py
   ```

2. **Import to Supabase**:
   - Follow instructions in `SUPABASE_IMPORT_INSTRUCTIONS.md`

## 🔒 Security

- All sensitive credentials are in `.env` (not committed to git)
- Uses environment variables for production deployment
- PostgreSQL connection with SSL encryption
- Row Level Security (RLS) enabled on Supabase

## 🆚 Differences from SQLite Version

| Feature | SQLite Version | Supabase Version |
|---------|---------------|------------------|
| Database | Local SQLite file | Cloud PostgreSQL |
| Deployment | Docker required | Serverless ready |
| Scaling | Single instance | Auto-scaling |
| Backup | Manual file backup | Automatic backups |
| Security | File-based | Enterprise security |
| Cost | Free (self-hosted) | Free tier + usage |

## 🔄 Migration from SQLite

The original SQLite version remains in the `main` branch. This Supabase version is designed for:

- **Production deployments** on Vercel/Netlify
- **Team collaboration** with shared database
- **Scalability** beyond single-server limits
- **Reliability** with managed database service

## 📝 Environment Variables Reference

| Variable | Description | Example |
|----------|-------------|---------|
| `SUPABASE_URL` | Your Supabase project URL | `https://abc123.supabase.co` |
| `SUPABASE_ANON_KEY` | Public anon key | `eyJhbGci...` |
| `SUPABASE_SERVICE_ROLE_KEY` | Service role key (admin) | `eyJhbGci...` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://...` |
| `FLASK_ENV` | Flask environment | `production` |
| `PORT` | Server port | `8847` |

## 🤝 Contributing

This version maintains the same contribution guidelines as the main branch. See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

## 📄 License

MIT License - same as the main project.