#!/bin/bash

# LiveKit + Pipecat Demo Cleanup Script
# Stops all services and cleans up resources

echo "🧹 Cleaning up LiveKit + Pipecat Demo"
echo "====================================="

# Stop Docker services
echo "🛑 Stopping Docker services..."
docker-compose down

# Remove any lingering containers
echo "🗑️  Removing containers..."
docker-compose rm -f

# Kill any remaining Python processes (be careful!)
echo "🔍 Looking for Python agent processes..."
PIDS=$(pgrep -f "spawn_agent.py")
if [ ! -z "$PIDS" ]; then
    echo "🛑 Stopping Python agent processes: $PIDS"
    kill $PIDS 2>/dev/null || true
    sleep 2
    # Force kill if still running
    kill -9 $PIDS 2>/dev/null || true
fi

# Optional: Clean up Python virtual environment
read -p "🤔 Remove Python virtual environment? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🗑️  Removing virtual environment..."
    rm -rf venv
fi

# Optional: Clean up logs
read -p "🤔 Clear log files? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🗑️  Clearing logs..."
    rm -f logs/*.log
    rm -f logs/*.json
fi

echo ""
echo "✅ Cleanup complete!"
echo ""
echo "💡 To restart the demo:"
echo "   ./run_demo.sh"