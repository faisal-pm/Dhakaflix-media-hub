# Dhaka-Flix Media Hub

A modern web application for browsing and downloading media content from DHAKA-FLIX servers.

## Features

- 🎬 **Media Discovery** - Browse movies and TV shows with advanced search
- 📺 **TV Show Grouping** - Organized by seasons and episodes
- ⬇️ **JDownloader Integration** - Direct download to JDownloader
- 🔄 **Database Updates** - Refresh content with one click
- 📱 **Responsive Design** - Works on all devices
- 🎯 **Smart Filtering** - Filter by category, year, quality

## Prerequisites

### Required Software
- **Docker & Docker Compose** - For running the application
- **JDownloader2** - For downloading files ([Download here](https://jdownloader.org/jdownloader2))

### Network Requirements
- **Access to DHAKA-FLIX/SAM-FTP servers** - Required to download content
- **Internet connection** - For database updates and web interface

### First Time Setup
1. **Update Database** - Click "Update Database" button (takes up to 2 hours)
2. **Install JDownloader2** - Download and install from official website
3. **Network Access** - Ensure you can access the DHAKA-FLIX servers

## Quick Start with Docker

### Using Docker Compose (Recommended)

1. **Clone/Download the files**
2. **Run the application:**
   ```bash
   docker-compose up -d
   ```
3. **Access the app:** http://localhost:8847
4. **Update database:** Click "Update Database" button (first time only)

### Using Docker directly

1. **Build the image:**
   ```bash
   docker build -t dhaka-flix .
   ```

2. **Run the container:**
   ```bash
   docker run -d \
     --name dhaka-flix-app \
     -p 8847:8847 \
     -v $(pwd)/links.db:/app/links.db \
     dhaka-flix
   ```

## Configuration

### JDownloader2 Integration

The app generates `.crawljob` files that are downloaded directly to your browser:

1. Click any download button in the web interface
2. A `.crawljob` file will be downloaded to your browser's download folder
3. Open JDownloader2
4. Import the `.crawljob` file (drag & drop or File → Load Container)
5. Downloads will start automatically

### Environment Variables

- `FLASK_ENV` - Flask environment (default: `production`)

## Usage

1. **Search** - Use the search bar to find content
2. **Filter** - Use dropdowns to filter by category, year, quality
3. **Browse** - Click on items to see details and download options
4. **Download** - Choose what to download (entire series, seasons, or episodes)
5. **Update** - Click "Update Database" to refresh content

## Database Updates

The app includes a built-in scraper that can update the database:

- Click the "🔄 Update Database" button in the web interface
- The scraper runs in the background
- New content becomes available automatically
- Process may take several minutes depending on server response

## File Structure

```
dhaka-flix-app/
├── app.py              # Flask web application
├── index.html          # Frontend interface
├── scrapper_fixed.py   # Database scraper
├── links.db           # SQLite database
├── requirements.txt    # Python dependencies
├── Dockerfile         # Docker build instructions
├── docker-compose.yml # Docker Compose configuration
└── README.md          # This file
```

## Development

### Local Development

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the application:**
   ```bash
   python app.py
   ```

3. **Access:** http://localhost:8847

### Manual Database Update

```bash
python scrapper_fixed.py
```

## Troubleshooting

### Container won't start
- Check if port 8847 is available
- Verify Docker is running
- Check logs: `docker-compose logs dhaka-flix`

### Downloads not working
- Check if crawljob files are being downloaded to your browser
- Ensure JDownloader2 is installed and running
- Try manually importing the crawljob file into JDownloader2
- Verify the URLs in the crawljob file are accessible

### Database is empty or outdated
- Click "Update Database" button in the web interface
- Wait for the process to complete (up to 2 hours)
- Check Docker logs: `docker-compose logs -f dhaka-flix`

### Cannot access DHAKA-FLIX servers
- Verify you're on the correct network
- Check if the server URLs are accessible in your browser
- Contact your network administrator if needed

### JDownloader2 not importing files
- Ensure JDownloader2 is running
- Try dragging the .crawljob file directly into JDownloader2
- Check JDownloader2 settings for file association
- Restart JDownloader2 if needed

### Database is empty
- Run the database update from the web interface
- Or manually run: `docker-compose exec dhaka-flix python scrapper_fixed.py`

## Building Your Own App

This project is designed to be a foundation for other media management applications. You can:

### 🔧 **Extend the Backend:**
- Add new media sources beyond DHAKA-FLIX
- Implement different download formats (torrents, direct links)
- Add user authentication and personal libraries
- Create APIs for mobile apps

### 🎨 **Customize the Frontend:**
- Change the theme and styling
- Add new UI components
- Implement different layouts
- Create mobile-responsive designs

### 📊 **Add New Features:**
- Watchlist and favorites
- Rating and review systems
- Streaming integration
- Social features and sharing

### 🔌 **Integration Examples:**
- **Plex/Jellyfin** - Auto-add downloaded content
- **Sonarr/Radarr** - Media management integration
- **Discord/Slack** - Download notifications
- **Mobile Apps** - Use the API endpoints

## Contributing

This project is open source and welcomes contributions! Feel free to:

- 🐛 Report bugs or issues
- 💡 Suggest new features
- 🔧 Submit pull requests
- 📖 Improve documentation
- 🎨 Enhance the UI/UX

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

### What this means:
- ✅ Use it for personal or commercial projects
- ✅ Modify and distribute freely
- ✅ Build your own apps on top of it
- ✅ No need to open-source your modifications
- ✅ Just keep the copyright notice

## Support

For issues or questions, check the application logs:
```bash
docker-compose logs -f dhaka-flix
```