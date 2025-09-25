#!/bin/bash

echo "🎬 Starting Dhaka-Flix Media Hub..."
echo "=================================="

# No additional setup needed

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Start the application
echo "🚀 Starting containers..."
docker-compose up -d

# Wait a moment for the container to start
sleep 3

# Check if container is running
if docker-compose ps | grep -q "Up"; then
    echo "✅ Dhaka-Flix is now running!"
    echo "🌐 Access the app at: http://localhost:8847"
    echo "📁 Crawljob files will download to your browser"
    echo ""
    echo "📋 Useful commands:"
    echo "   View logs:    docker-compose logs -f"
    echo "   Stop app:     docker-compose down"
    echo "   Restart:      docker-compose restart"
else
    echo "❌ Failed to start the application"
    echo "📋 Check logs with: docker-compose logs"
    exit 1
fi