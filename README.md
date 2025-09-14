# LiveKit + Pipecat Demo

A minimal demonstration showing how LiveKit handles media routing while Pipecat provides the conversational AI agent layer. This demo showcases real-time duplex communication with barge-in support and latency measurement.

## 🎯 Demo Goals

- **Media Routing**: LiveKit handles WebRTC connections and audio streaming
- **Agent Logic**: Pipecat processes speech and generates responses  
- **Duplex Communication**: Support for interruptions and barge-in
- **Latency Measurement**: Mouth-to-ear latency tracking with <600ms target
- **Architecture Understanding**: Clear separation of concerns between the two systems

## 🏗️ System Architecture  

```
User Mic → Browser → LiveKit → Pipecat Agent → LiveKit → Browser → User Speaker
```

See [docs/architecture.md](docs/architecture.md) for detailed flow diagrams and component responsibilities.

## ⚡ Quick Start

### Prerequisites

- **Docker Desktop** (for LiveKit server)
- **Python 3.8+** (for agent)
- **Modern web browser** with microphone access

### One-Command Setup

```bash
./run_demo.sh
```

This script will:
1. ✅ Check prerequisites (Docker, Python)
2. 🚀 Start LiveKit server via Docker Compose
3. 📦 Set up Python virtual environment
4. 🔑 Start token server for authentication
5. 🤖 Start working LiveKit agent
6. 📊 Display connection instructions and monitoring info

### Manual Setup

If you prefer step-by-step control:

```bash
# 1. Start LiveKit infrastructure
docker compose up -d

# 2. Set up Python environment  
python3 -m venv venv
source venv/bin/activate
pip install -r agent/requirements.txt

# 3. Start the token server (in separate terminal)
python3 token_server.py &

# 4. Start the working agent
python3 working_agent.py
```

Then open `client/index.html` in your browser.

## 🧪 Testing the Demo

### Basic Functionality Test

1. **Connect**: Open `client/index.html`, click "Connect to Room"
2. **Speak**: Say something into your microphone
3. **Listen**: Agent should respond with your words + "...got it!"
4. **Interrupt**: Try speaking while the agent is responding (barge-in test)

### Latency Testing

**Via Web Client:**
- Click "Test Latency (Beep)" button
- Results show in the browser interface

**Via Command Line:**
```bash
cd agent
python3 latency_tester.py
```

**Target**: Average latency under 600ms

### Expected Results

- ✅ **Connection**: Both user and agent appear in participant list
- ✅ **Echo Response**: Agent echoes with suffix ("Hello... got it!")  
- ✅ **Barge-in**: User can interrupt agent mid-response
- ✅ **Latency**: Most tests under 600ms (development setup may vary)

## 📁 Project Structure

```
livekit-pipecat-demo/
├── client/
│   ├── index.html          # Web client interface
│   └── client.js           # LiveKit client logic
├── agent/
│   ├── spawn_agent.py      # Original Pipecat agent (legacy)
│   ├── latency_tester.py   # Latency measurement tool
│   └── requirements.txt    # Python dependencies
├── docs/
│   ├── architecture.md     # System architecture diagrams
│   └── reflection.md       # LiveKit vs Pipecat comparison
├── logs/                   # Runtime logs and results
├── token_server.py         # JWT token generation server
├── working_agent.py        # Functional LiveKit agent
├── simple_agent.py         # Basic demonstration agent
├── docker-compose.yml      # LiveKit server setup
├── livekit.yaml           # LiveKit configuration
├── .env                   # Environment variables
├── run_demo.sh           # One-command setup script
└── WARP.md               # Instructions for Warp terminal AI
```

## 🔧 Configuration

### Environment Variables (`.env`)

```bash
LIVEKIT_URL=ws://localhost:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret  
LIVEKIT_ROOM_NAME=demo-room
```

### LiveKit Server (`livekit.yaml`)

- **Development keys**: `devkey` / `secret`
- **Auto-create rooms**: Enabled
- **Ports**: 7880 (API), 7881 (TURN), 50000-60000 (RTC)

**⚠️ Production Note**: Use secure random keys and proper authentication

## 🔍 Monitoring & Debugging

### Logs
- **Agent logs**: `logs/agent.log`  
- **Latency results**: `logs/latency_results_*.json`
- **Docker logs**: `docker-compose logs livekit`

### LiveKit Dashboard
- **URL**: http://localhost:7880
- **Monitor**: Active rooms, participants, media quality

### Browser DevTools
- **Console**: Client connection status and errors
- **Network**: WebRTC connection details  

## 🚨 Troubleshooting

### Common Issues

**"Docker is not running"**
- Start Docker Desktop
- Verify with `docker info`

**"Connection failed"**  
- Check LiveKit health: `curl http://localhost:7880`
- Verify ports 7880-7881 aren't blocked
- Check token server: `curl "http://localhost:8080/token?room=demo-room&identity=testuser"`
- Check browser console for WebRTC errors

**"No audio/Agent not responding"**
- Ensure microphone permissions granted
- Check agent logs: `tail -f logs/agent.log`
- Verify agent appears in participant list

**"High latency"**
- Development setup adds overhead
- Check network conditions
- Review processing pipeline in agent logs

### Port Conflicts

If ports 7880-7881 or 8080 are in use:
1. Edit `docker-compose.yml` ports section
2. Update `LIVEKIT_URL` in `.env`
3. Update token server port in `token_server.py`
4. Update client configuration

## 📊 Performance Expectations

### Development Setup
- **Average Latency**: 300-800ms (includes processing overhead)
- **Connection Time**: 2-5 seconds
- **Resource Usage**: ~100MB RAM, minimal CPU

### Production Optimizations
- **Latency**: <200ms with real STT/TTS services
- **Scaling**: Hundreds of concurrent conversations
- **Reliability**: 99.9% uptime with proper infrastructure

## 🔬 Technical Deep Dive

### What LiveKit Handles
- WebRTC connection management
- Audio codec negotiation (Opus)
- Media routing between participants
- Network optimization & error recovery

### What Pipecat Handles  
- Voice Activity Detection (VAD)
- Speech-to-Text processing
- Conversation logic & state
- Text-to-Speech generation

### Integration Points
- **LiveKit Transport**: Pipecat's bridge to LiveKit rooms
- **Audio Frames**: Raw audio data flowing between systems
- **Participant Events**: Connection/disconnection handling

## 📚 Further Reading

- **[Architecture Documentation](docs/architecture.md)**: Detailed system flow
- **[LiveKit vs Pipecat Analysis](docs/reflection.md)**: Pros/cons comparison  
- **[LiveKit Docs](https://docs.livekit.io/)**: Official LiveKit documentation
- **[Pipecat Docs](https://docs.pipecat.ai/)**: Official Pipecat documentation

## 🤝 Contributing  

This is a demo project for understanding LiveKit + Pipecat integration. Suggestions for improvements:

- Real STT/TTS service integration
- Enhanced error handling
- Performance optimizations
- Additional test scenarios

## 📄 License

This demo is provided as-is for educational purposes. Check LiveKit and Pipecat licenses for production use.

---

**Built with** ❤️ **to demonstrate the power of combining LiveKit's media infrastructure with Pipecat's agent capabilities.**