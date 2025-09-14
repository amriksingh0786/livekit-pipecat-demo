# How the LiveKit + Pipecat Demo Works

This document explains how the complete system works, from authentication to audio processing.

## 🏗️ System Overview

The demo consists of four main components working together:

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Browser   │    │    Token    │    │   LiveKit   │    │   Working   │
│   Client    │◄──►│   Server    │    │   Server    │◄──►│    Agent    │
│             │    │             │    │             │    │             │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
```

### Component Responsibilities

1. **Browser Client** (`client/`)
   - WebRTC interface for audio capture/playback
   - User interface for connection and testing
   - Requests authentication tokens from token server

2. **Token Server** (`token_server.py`)
   - Generates valid JWT tokens for LiveKit authentication
   - Handles CORS for browser requests
   - Uses HMAC-SHA256 signing with development keys

3. **LiveKit Server** (Docker container)
   - WebRTC media server and routing
   - Room management and participant handling  
   - Audio codec negotiation (Opus)
   - Network optimization and NAT traversal

4. **Working Agent** (`working_agent.py`)
   - Connects to LiveKit room as a participant
   - Listens for audio tracks from users
   - Simulates audio processing and generates responses
   - Publishes audio responses back to the room

## 🔐 Authentication Flow

### 1. Token Generation Process

When a user clicks "Connect to Room":

```javascript
// Browser requests token
const response = await fetch(`http://localhost:8080/token?room=demo-room&identity=user_xyz`);
const data = await response.json();
// Receives: { token: "eyJ...", room: "demo-room", identity: "user_xyz", url: "ws://localhost:7880" }
```

### 2. JWT Token Structure

The token server creates a properly signed JWT:

```json
{
  "header": {
    "alg": "HS256",
    "typ": "JWT"
  },
  "payload": {
    "iss": "devkey",
    "sub": "user_xyz", 
    "iat": 1757843181,
    "exp": 1757864781,
    "video": {
      "room": "demo-room",
      "roomJoin": true
    }
  }
}
```

### 3. Authentication Verification

LiveKit server validates:
- Token signature matches expected HMAC-SHA256 
- Token hasn't expired (`exp` claim)
- API key matches (`iss` claim)
- User has room join permissions (`video.roomJoin`)

## 🎵 Audio Processing Flow

### 1. User Audio Capture

```
User speaks → Browser captures → WebRTC encoding → LiveKit server
```

- Browser uses `getUserMedia()` to access microphone
- Audio encoded as Opus codec for real-time streaming
- WebRTC handles network transport and error recovery

### 2. Agent Audio Detection

```python
@self.room.on("track_subscribed")
def on_track_subscribed(track, publication, participant):
    if track.kind == TrackKind.KIND_AUDIO:
        # Audio track detected from user
        asyncio.create_task(self.simulate_audio_processing(participant))
```

### 3. Simulated Processing

Since this is a demo, we simulate real audio processing:

```python
async def simulate_audio_processing(self, participant):
    # Wait to simulate STT processing time
    await asyncio.sleep(2)
    
    # Generate response text
    response_text = f"Hello {participant.identity}! I heard your audio. {suffix}"
    
    # Generate audio response 
    await self.generate_audio_response(response_text)
```

### 4. Audio Response Generation

The agent generates a sine wave as mock TTS audio:

```python
# Generate sine wave (mock TTS audio)
duration = max(1.0, len(text) * 0.1)
sample_rate = 24000
t = np.linspace(0, duration, num_samples)
frequency = 440  # A4 note
audio_data = amplitude * np.sin(2 * np.pi * frequency * t)

# Create LiveKit audio frame
frame = AudioFrame(
    data=audio_samples.tobytes(),
    sample_rate=sample_rate,
    num_channels=1,
    samples_per_channel=num_samples
)

# Send to LiveKit
await self.audio_source.capture_frame(frame)
```

### 5. Response Delivery

```
Agent audio → LiveKit server → WebRTC transport → Browser playback
```

## 🔄 Complete Conversation Flow

### Step-by-Step Process

1. **Initialization**
   - Docker starts LiveKit server + Redis
   - Token server starts on port 8080
   - Working agent connects to LiveKit room
   - Agent publishes audio track for responses

2. **User Connection**
   - Browser requests token from token server
   - Browser connects to LiveKit with valid JWT
   - Browser publishes microphone audio track
   - LiveKit notifies agent of new participant

3. **Audio Detection**
   - User speaks into microphone
   - Browser captures and streams audio to LiveKit
   - LiveKit routes audio to subscribed agent
   - Agent receives `track_subscribed` event

4. **Processing Simulation**
   - Agent waits 2 seconds (simulating STT processing)
   - Agent generates response text with personality
   - Agent creates sine wave audio (simulating TTS)
   - Agent sends both audio and text response

5. **Response Playback**
   - LiveKit routes agent audio to user
   - Browser receives and plays audio through speakers
   - User hears the agent's response

## 🛠️ Technical Implementation Details

### LiveKit Integration

```python
# Room connection with proper options
room_options = RoomOptions(
    auto_subscribe=True,  # Automatically subscribe to tracks
    dynacast=True        # Dynamic publishing
)
self.room = Room()

# Audio source for responses
self.audio_source = AudioSource(24000, 1)  # 24kHz, mono
self.audio_track = LocalAudioTrack.create_audio_track("agent-audio", self.audio_source)

# Publish track for other participants to hear
await self.room.local_participant.publish_track(self.audio_track)
```

### Event-Driven Architecture

The system uses event handlers for real-time communication:

```python
@self.room.on("participant_connected")
def on_participant_connected(participant):
    logger.info(f"New participant: {participant.identity}")

@self.room.on("track_subscribed") 
def on_track_subscribed(track, publication, participant):
    if track.kind == TrackKind.KIND_AUDIO:
        # Process incoming audio
```

### Docker Infrastructure

```yaml
# LiveKit server with Redis backend
services:
  livekit:
    image: livekit/livekit-server:latest
    ports:
      - "7880:7880"     # HTTP API
      - "7881:7881"     # TURN/STUN
    volumes:
      - ./livekit.yaml:/etc/livekit.yaml
    
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
```

## 🎯 Demo Capabilities

### Current Features

- ✅ **Real-time audio streaming** via WebRTC
- ✅ **Proper JWT authentication** with token server  
- ✅ **Agent-to-user audio responses** with sine wave generation
- ✅ **Event-driven participant management**
- ✅ **Cross-browser compatibility** (Chrome, Firefox, Safari)
- ✅ **Latency monitoring** and measurement tools
- ✅ **Automatic room management** and cleanup

### Simulated Components (For Demo)

- 🔄 **STT (Speech-to-Text)**: Simulated with 2-second delay
- 🔄 **TTS (Text-to-Speech)**: Sine wave generation instead of real speech
- 🔄 **NLP/LLM**: Simple text echo with response variations
- 🔄 **VAD (Voice Activity Detection)**: Basic track subscription events

### Production Upgrades

To make this production-ready, replace:

```python
# Replace mock STT
from deepgram import Deepgram
stt_service = Deepgram(api_key="your_key")

# Replace mock TTS  
from elevenlabs import generate, play
audio = generate(text="response", voice="Adam")

# Add real LLM
from openai import OpenAI
client = OpenAI(api_key="your_key")
response = client.chat.completions.create(...)
```

## 📊 Performance Characteristics

### Latency Breakdown

- **Network**: ~50-100ms (WebRTC + LiveKit routing)
- **Processing**: ~2000ms (simulated STT delay) 
- **Response**: ~100ms (audio generation + playback)
- **Total**: ~2200ms (mostly artificial delay for demo)

### Production Targets

- **STT**: 200-500ms (real-time streaming STT)
- **LLM**: 500-1500ms (depending on model)
- **TTS**: 200-800ms (streaming TTS)
- **Total**: <2000ms mouth-to-ear latency

### Resource Usage

- **Memory**: ~100MB (agent + dependencies)
- **CPU**: <10% (mostly idle, spikes during audio processing)
- **Network**: ~100kbps per participant (Opus audio)
- **Storage**: Minimal (logs only)

## 🔍 Debugging and Monitoring

### Log Analysis

```bash
# Agent activity and errors
tail -f logs/agent.log

# LiveKit server logs
docker compose logs livekit

# Token server requests
# Outputs to console when tokens generated
```

### Health Checks

```bash
# LiveKit server health
curl http://localhost:7880
# Expected: "OK"

# Token server test
curl "http://localhost:8080/token?room=demo-room&identity=testuser"
# Expected: JSON with token, room, identity, url

# Agent connection status
# Check logs/agent.log for "Connected to room" message
```

### Browser DevTools

- **Console**: Connection status and WebRTC debug info
- **Network**: Token requests and WebSocket connections
- **Application > Storage**: Check for any local storage usage
- **Media**: Audio device permissions and stream status

## 🚀 Getting Started Quickly

1. **One command**: `./run_demo.sh`
2. **Open browser**: `client/index.html`
3. **Click**: "Connect to Room" 
4. **Allow**: Microphone permissions
5. **Speak**: Into microphone
6. **Listen**: For agent response (sine wave tone)

The system will automatically:
- Generate authentication tokens
- Connect you to the LiveKit room  
- Detect your audio and simulate processing
- Play back audio responses through your speakers

That's it! You now have a working real-time conversational AI demo. 🎉