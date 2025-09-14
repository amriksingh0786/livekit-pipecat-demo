#!/bin/bash

# LiveKit + Pipecat Demo Runner
# This script sets up and runs the complete demo system

set -e  # Exit on any error

echo "🎯 LiveKit + Pipecat Demo Setup"
echo "================================"

# Check if Docker is running
if ! docker info >/dev/null 2>&1; then
    echo "❌ Error: Docker is not running. Please start Docker Desktop and try again."
    exit 1
fi

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed. Please install Python 3 and try again."
    exit 1
fi

echo "✅ Prerequisites check passed"

# Create logs directory if it doesn't exist
mkdir -p logs

# Function to cleanup on exit
cleanup() {
    echo "🧹 Cleaning up..."
    docker compose down
    if [ ! -z "$AGENT_PID" ]; then
        kill $AGENT_PID 2>/dev/null || true
    fi
    if [ ! -z "$TOKEN_SERVER_PID" ]; then
        kill $TOKEN_SERVER_PID 2>/dev/null || true
    fi
    exit 0
}

# Set up signal handlers
trap cleanup SIGINT SIGTERM

echo ""
echo "📦 Setting up LiveKit infrastructure..."

# Start LiveKit server
docker compose up -d

# Wait for LiveKit to be ready
echo "⏳ Waiting for LiveKit server to start..."
max_attempts=30
attempt=1

while [ $attempt -le $max_attempts ]; do
    if curl -s http://localhost:7880 > /dev/null 2>&1; then
        echo "✅ LiveKit server is ready!"
        break
    fi
    
    if [ $attempt -eq $max_attempts ]; then
        echo "❌ LiveKit server failed to start after $max_attempts attempts"
        cleanup
        exit 1
    fi
    
    echo "   Attempt $attempt/$max_attempts - waiting..."
    sleep 2
    attempt=$((attempt + 1))
done

echo ""
echo "🤖 Setting up Python environment for Pipecat agent..."

# Check if virtual environment exists, create if not
if [ ! -d "venv" ]; then
    echo "📦 Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -r agent/requirements.txt

echo ""
echo "🚀 Starting token server..."

# Start the token server in background
python3 token_server.py &
TOKEN_SERVER_PID=$!

# Wait for token server to start
echo "⏳ Waiting for token server to start..."
sleep 2

echo "🤖 Starting LiveKit agent..."

# Try the working agent first, fallback to spawn_agent.py if needed
if [ -f "working_agent.py" ]; then
    python3 working_agent.py &
    AGENT_PID=$!
    echo "Using working_agent.py"
else
    cd agent
    python3 spawn_agent.py &
    AGENT_PID=$!
    cd ..
    echo "Using spawn_agent.py (fallback)"
fi

# Give agent time to connect
sleep 3

echo ""
echo "🎉 Demo is ready!"
echo "=================="
echo ""
echo "📋 What's running:"
echo "   • LiveKit server at http://localhost:7880"
echo "   • Token server at http://localhost:8080"
echo "   • Pipecat agent (PID: $AGENT_PID)"
echo ""
echo "🌐 Next steps:"
echo "   1. Open client/index.html in your browser"
echo "   2. Click 'Connect to Room'"
echo "   3. Allow microphone access when prompted"
echo "   4. Speak into your microphone"
echo "   5. The agent should echo your words with '...got it!'"
echo "   6. Try the latency test button"
echo ""
echo "📊 Monitoring:"
echo "   • Agent logs: logs/agent.log"
echo "   • LiveKit dashboard: http://localhost:7880"
echo ""
echo "🔧 Additional tools:"
echo "   • Run latency tests: cd agent && python3 latency_tester.py"
echo "   • View architecture: docs/architecture.md"
echo "   • Read reflection: docs/reflection.md"
echo ""
echo "Press Ctrl+C to stop the demo"

# Wait for user to stop
while true; do
    sleep 1
done