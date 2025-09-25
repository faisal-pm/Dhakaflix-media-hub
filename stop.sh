#!/bin/bash

echo "🛑 Stopping Dhaka-Flix Media Hub..."
echo "=================================="

# Stop the containers
docker-compose down

echo "✅ Dhaka-Flix has been stopped."
echo "💡 To start again, run: ./start.sh"