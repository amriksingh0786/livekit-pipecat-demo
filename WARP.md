# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Quick Start Commands

### One-Command Demo Setup
```bash
./run_demo.sh
```
This script handles the complete setup: Docker services, Python environment, dependencies, token server, and starts both LiveKit server and Pipecat agent.

### Manual Development Setup
```bash
# Start infrastructure
docker compose up -d

# Setup Python environment
python3 -m venv venv
source venv/bin/activate
pip install -r agent/requirements.txt

# Start the token server (in separate terminal)
python3 token_server.py &

# Start the agent
cd agent && python3 spawn_agent.py
```

### Testing Commands
```bash
# Test latency from command line
cd agent && python3 latency_tester.py

# Check LiveKit server health
curl http://localhost:7880

# Test token server
curl "http://localhost:8080/token?room=demo-room&identity=testuser"

# View agent logs
tail -f logs/agent.log

# Monitor Docker logs
docker compose logs livekit
```

### Cleanup
```bash
# Stop everything and clean up
./cleanup.sh

# Manual cleanup
docker compose down
pkill -f spawn_agent.py
```

## System Architecture

This demo showcases the integration between **LiveKit** (media infrastructure) and **Pipecat** (conversational AI agent framework).

### High-Level Flow
```
User Mic → Browser WebRTC → LiveKit Server → Pipecat Agent → LiveKit Server → Browser WebRTC → User Speaker
```

### Component Responsibilities

**LiveKit** handles:
- WebRTC connection management and media routing
- Audio codec negotiation (Opus)
- Network optimization and error recovery
- Multi-participant room management

**Pipecat** handles:
- Voice Activity Detection (VAD) using Silero
- Speech-to-Text processing (mock service in demo)
- Conversation logic and response generation
- Text-to-Speech conversion (mock service in demo)
- Transport abstraction for LiveKit integration

### Key Files and Purpose

- `agent/spawn_agent.py`: Main Pipecat agent with echo+modify bot logic
- `agent/latency_tester.py`: Command-line tool for measuring mouth-to-ear latency
- `client/index.html` + `client/client.js`: Browser-based WebRTC client
- `token_server.py`: Authentication server that generates valid LiveKit JWT tokens
- `docker-compose.yml`: LiveKit server + Redis infrastructure
- `livekit.yaml`: LiveKit server configuration (dev keys, auto-create rooms)
- `docs/architecture.md`: Detailed system flow diagrams and component analysis

## Development Workflow

### Bot Logic Customization
The demo implements a simple echo bot in `EchoModifyBot` class that:
1. Receives transcribed speech via `process_transcription()`
2. Generates response by appending random suffixes ("got it!", "understood!", etc.)
3. Detects special "latency test" or "beep" phrases for automated testing
4. Logs interactions for latency analysis

### Latency Optimization
Target: <600ms mouth-to-ear latency. Key optimization points:
- **Streaming**: Use streaming STT/TTS vs batch processing
- **VAD**: Quick speech detection to minimize silence processing
- **Transport**: UDP-based WebRTC for real-time media
- **Pipeline**: Asynchronous frame-by-frame processing in Pipecat

### Service Integration
For production, replace mock services:
- **STT**: Integrate Deepgram, Whisper, or similar
- **TTS**: Integrate Cartesia, ElevenLabs, or similar
- **LLM**: Add conversation logic with OpenAI, Anthropic, etc.

Mock services are implemented in `spawn_agent.py` as `MockSTTService` and `MockTTSService` classes.

## Configuration

### Environment Variables (`.env`)
```bash
LIVEKIT_URL=ws://localhost:7880        # LiveKit server URL
LIVEKIT_API_KEY=devkey                 # Development key
LIVEKIT_API_SECRET=secret              # Development secret
LIVEKIT_ROOM_NAME=demo-room            # Default room name
```

### LiveKit Server (`livekit.yaml`)
- **Development mode**: Auto-create rooms, simplified auth
- **Ports**: 7880 (API), 7881 (TURN), 50000-60000 (RTC)
- **Redis**: Required for LiveKit state management

### Python Dependencies (`agent/requirements.txt`)
Core dependencies:
- `pipecat-ai>=0.0.40`: Main agent framework
- `livekit>=0.15.0`: LiveKit Python SDK
- `python-dotenv`: Environment variable loading
- Additional audio processing: numpy, sounddevice

## Duplex Communication & Barge-in

The system supports real-time interruption (barge-in):
1. VAD continuously monitors during agent speech
2. User interruption cancels current TTS output
3. New user speech takes priority
4. Agent processes new input immediately

This is handled by Pipecat's pipeline orchestration with LiveKit's media routing.

## Debugging & Monitoring

### Log Files
- `logs/agent.log`: Pipecat agent activity and errors
- `logs/latency_results_*.json`: Detailed latency test results
- Docker logs: `docker compose logs livekit`

### Web Interface
- LiveKit dashboard: http://localhost:7880
- Demo client: Open `client/index.html` in browser
- Browser DevTools: Monitor WebRTC connections and audio

### Common Issues
- **"Docker not running"**: Start Docker Desktop
- **Connection failures**: Check port availability (7880-7881)
- **No audio**: Verify microphone permissions in browser
- **Agent not responding**: Check if agent appears in participant list
- **High latency**: Development setup adds overhead; check `logs/agent.log`

## Production Considerations

- Replace development keys with secure random values
- Use real STT/TTS services instead of mock implementations
- Deploy LiveKit server to production environment or LiveKit Cloud
- Implement proper authentication and authorization
- Add rate limiting and usage monitoring
- Scale infrastructure for multiple concurrent rooms/users

## Testing

### Manual Testing Flow
1. Run `./run_demo.sh`
2. Open `client/index.html`, click "Connect to Room"
3. Speak into microphone → should hear echo response
4. Try interrupting agent mid-response (barge-in test)
5. Use "Test Latency" button for automated measurements

### Automated Testing
- `python3 agent/latency_tester.py`: Command-line latency measurement
- Results saved to `logs/latency_results_*.json`
- Target: Average latency under 600ms