# LiveKit + Pipecat Demo Architecture

## System Overview

This document describes the architecture of our LiveKit + Pipecat demo system, illustrating how the two technologies work together to provide real-time conversational AI.

## High-Level Data Flow

```
┌─────────────┐    ┌──────────────┐    ┌─────────────┐    ┌──────────────┐    ┌─────────────┐
│    User     │    │   LiveKit    │    │  Pipecat    │    │   LiveKit    │    │    User     │
│ Microphone  │───▶│  Media       │───▶│   Agent     │───▶│   Media      │───▶│  Speaker    │
│             │    │  Router      │    │ (Processing)│    │   Router     │    │             │
└─────────────┘    └──────────────┘    └─────────────┘    └──────────────┘    └─────────────┘
      ▲                    │                    ▲                    │                    ▼
      │                    ▼                    │                    ▼                    │
      └────────────── WebRTC Client ──────────────────── WebRTC Client ──────────────────┘
                          (Browser)                        (Pipecat Transport)
```

## Detailed Component Architecture

### 1. Input Flow (Mic → LiveKit → Pipecat)

```
User Speech
    │
    ▼
┌─────────────┐
│  Browser    │
│ WebRTC      │──── Captures audio from microphone
│ Client      │──── Encodes audio (Opus codec)
└─────────────┘──── Sends via WebRTC to LiveKit
    │
    ▼
┌─────────────┐
│  LiveKit    │──── Receives WebRTC audio streams  
│  Server     │──── Routes audio to subscribed participants
│             │──── Handles media transcoding if needed
└─────────────┘──── Forwards audio to Pipecat agent
    │
    ▼
┌─────────────┐
│  Pipecat    │──── Receives audio via LiveKit transport
│  Agent      │──── Processes through VAD (Voice Activity Detection)
│             │──── Converts audio to text via STT
│             │──── Processes text through bot logic
└─────────────┘──── Generates response text
```

### 2. Processing Flow (Within Pipecat)

```
Audio Frame
    │
    ▼
┌─────────────┐
│    VAD      │──── Detects speech vs silence
│ (Silero)    │──── Triggers processing on speech detection
└─────────────┘
    │
    ▼
┌─────────────┐
│    STT      │──── Speech-to-Text conversion
│ (Mock/Real) │──── Generates transcription frames
└─────────────┘
    │
    ▼
┌─────────────┐
│    Bot      │──── Echo + modify logic
│   Logic     │──── "User said X... got it!"
│             │──── Latency test detection
└─────────────┘
    │
    ▼
┌─────────────┐
│    TTS      │──── Text-to-Speech conversion  
│ (Mock/Real) │──── Generates audio response
└─────────────┘
```

### 3. Output Flow (Pipecat → LiveKit → Speaker)

```
Generated Audio
    │
    ▼
┌─────────────┐
│  Pipecat    │──── Sends audio via LiveKit transport
│  Agent      │──── Audio encoded for streaming
└─────────────┘
    │
    ▼
┌─────────────┐
│  LiveKit    │──── Receives audio from agent
│  Server     │──── Routes audio to all room participants
│             │──── Handles media mixing if multiple sources
└─────────────┘
    │
    ▼
┌─────────────┐
│  Browser    │──── Receives audio via WebRTC
│ WebRTC      │──── Decodes audio stream
│ Client      │──── Plays audio through speakers
└─────────────┘
    │
    ▼
User Speakers
```

## Technology Responsibilities

### LiveKit (Media Layer)
- **WebRTC termination**: Handles browser connections
- **Media routing**: Forwards audio between participants
- **Codec handling**: Opus, VP8/VP9, H.264 support
- **Network optimization**: Adaptive bitrate, simulcast
- **Scale handling**: Multiple rooms and participants
- **Infrastructure**: TURN/STUN, ICE negotiation

### Pipecat (Agent Layer)
- **AI pipeline orchestration**: Manages processing chain
- **Service integration**: STT, TTS, LLM services
- **Conversation logic**: Bot behavior and responses
- **State management**: Conversation context and history
- **Voice activity detection**: Smart audio processing
- **Transport abstraction**: Works with different media systems

## Latency Optimization Points

1. **Network Latency**
   - WebRTC peer-to-peer when possible
   - LiveKit server geolocation
   - UDP over TCP for real-time media

2. **Processing Latency**
   - Streaming STT vs batch processing
   - Streaming TTS for faster response start
   - VAD for quick speech detection
   - Efficient audio codecs

3. **Pipeline Latency**
   - Asynchronous processing
   - Minimal buffering
   - Frame-by-frame processing
   - Parallel processing where possible

## Duplex Communication & Barge-in

```
Timeline: User speaks → Agent responds → User interrupts

User:    [Speaking A]────────[Interruption B]──────▶
             │                      │
             ▼                      ▼
LiveKit:  [Routes A]─────────[Routes B + Stops Agent Audio]
             │                      │
             ▼                      ▼
Agent:    [Process A]────[Generate Response A]
             │                      │
             ▼                      ▲
          [Detect Interruption]─────┘
             │
             ▼
          [Cancel Response A, Process B]
```

The system handles barge-in by:
1. Continuous VAD monitoring during agent speech
2. Interruption detection cancels current TTS
3. New user speech takes priority
4. Agent resumes processing with new input

## Error Handling & Resilience

- **Connection failures**: Automatic reconnection with exponential backoff
- **Audio quality**: Adaptive codec selection based on network conditions
- **Service failures**: Graceful degradation (e.g., mock services as fallbacks)
- **Resource management**: Memory and CPU monitoring for long conversations

## Development vs Production

### Development Mode (This Demo)
- Mock STT/TTS services for faster setup
- Local LiveKit server
- Single room, limited participants
- Simplified authentication

### Production Considerations
- Real STT/TTS services (Deepgram, Cartesia, etc.)
- LiveKit Cloud or clustered deployment
- Authentication and authorization
- Rate limiting and usage monitoring
- Multiple rooms and scaling
- Integration with business logic systems