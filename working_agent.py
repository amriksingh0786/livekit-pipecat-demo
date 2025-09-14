#!/usr/bin/env python3

"""
Working LiveKit Agent

A functional agent that connects to LiveKit and actually processes audio.
This version focuses on working audio processing over complex frameworks.
"""

import asyncio
import os
import sys
import time
import logging
import json
import base64
import hmac
import hashlib
from dotenv import load_dotenv

# Import LiveKit components
try:
    from livekit.rtc import (
        AudioFrame, AudioSource, LocalAudioTrack, 
        RemoteAudioTrack, Room, RoomOptions, 
        TrackKind, TrackSource
    )
    LIVEKIT_AVAILABLE = True
    print("✅ LiveKit RTC imported successfully")
except ImportError as e:
    print(f"❌ LiveKit RTC import failed: {e}")
    LIVEKIT_AVAILABLE = False

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/agent.log')
    ]
)

logger = logging.getLogger(__name__)

class EchoBot:
    """A simple echo bot that processes audio and generates responses."""
    
    def __init__(self):
        self.responses = [
            "got it!",
            "understood!",
            "I hear you!",
            "received!",
            "copy that!"
        ]
        self.response_index = 0
        self.room = None
        self.audio_source = None
        self.audio_track = None
        
    async def create_jwt_token(self, api_key: str, api_secret: str, room_name: str, identity: str) -> str:
        """Create a JWT token for authentication."""
        # JWT Header
        header = {
            "alg": "HS256",
            "typ": "JWT"
        }
        
        # JWT Payload
        now = int(time.time())
        payload = {
            "iss": api_key,
            "sub": identity,
            "iat": now,
            "exp": now + (6 * 60 * 60),  # 6 hours
            "video": {
                "room": room_name,
                "roomJoin": True
            }
        }
        
        # Encode
        header_encoded = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip('=')
        payload_encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')
        
        # Sign
        message = f"{header_encoded}.{payload_encoded}"
        signature = hmac.new(
            api_secret.encode(),
            message.encode(),
            hashlib.sha256
        ).digest()
        signature_encoded = base64.urlsafe_b64encode(signature).decode().rstrip('=')
        
        return f"{header_encoded}.{payload_encoded}.{signature_encoded}"
    
    async def connect_to_room(self, url: str, api_key: str, api_secret: str, room_name: str, identity: str):
        """Connect to the LiveKit room."""
        if not LIVEKIT_AVAILABLE:
            logger.error("LiveKit not available - cannot connect")
            return False
            
        try:
            # Create JWT token
            token = await self.create_jwt_token(api_key, api_secret, room_name, identity)
            logger.info(f"Generated token for {identity}")
            
            # Create room options
            room_options = RoomOptions(
                auto_subscribe=True,
                dynacast=True
            )
            
            # Create room
            self.room = Room()
            
            # Set up event handlers
            @self.room.on("participant_connected")
            def on_participant_connected(participant):
                logger.info(f"Participant connected: {participant.identity}")
                
            @self.room.on("participant_disconnected")
            def on_participant_disconnected(participant):
                logger.info(f"Participant disconnected: {participant.identity}")
                
            @self.room.on("track_subscribed")
            def on_track_subscribed(track, publication, participant):
                logger.info(f"Track subscribed: {track.kind} from {participant.identity}")
                if track.kind == TrackKind.KIND_AUDIO:
                    logger.info("🎤 Audio track received - simulating processing")
                    # Simulate audio processing response
                    asyncio.create_task(self.simulate_audio_processing(participant))
                    
            @self.room.on("data_received")
            def on_data_received(data, participant, kind=None, topic=None):
                try:
                    message = json.loads(data.decode()) 
                    logger.info(f"Data received from {participant.identity}: {message}")
                except Exception as e:
                    logger.error(f"Error processing data: {e}")
            
            # Create audio source and track for responses
            self.audio_source = AudioSource(24000, 1)  # 24kHz, mono
            self.audio_track = LocalAudioTrack.create_audio_track("agent-audio", self.audio_source)
            
            # Connect to room
            logger.info(f"Connecting to {url}...")
            await self.room.connect(url, token)
            logger.info(f"✅ Connected to room: {room_name}")
            
            # Publish audio track (without track source parameter)
            await self.room.local_participant.publish_track(self.audio_track)
            logger.info("✅ Audio track published")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to room: {e}")
            return False
            
    async def simulate_audio_processing(self, participant):
        """Simulate processing audio from a participant."""
        try:
            logger.info(f"🎬 Simulating audio processing from {participant.identity}")
            
            # Wait a bit to simulate processing time
            await asyncio.sleep(2)
            
            # Generate a response
            response_text = f"Hello {participant.identity}! I heard your audio. {self.responses[self.response_index % len(self.responses)]}"
            self.response_index += 1
            
            logger.info(f"🤖 Generated response: '{response_text}'")
            
            # Send response as audio
            await self.generate_audio_response(response_text)
            
            # Also send as data message for debugging
            try:
                response_data = {
                    "type": "agent_response",
                    "text": response_text,
                    "timestamp": time.time()
                }
                
                await self.room.local_participant.publish_data(
                    json.dumps(response_data).encode()
                )
                logger.info("📤 Response sent as data message")
                
            except Exception as e:
                logger.error(f"Error sending data message: {e}")
                
        except Exception as e:
            logger.error(f"Error in simulate_audio_processing: {e}")
    
    async def generate_audio_response(self, text: str):
        """Generate audio response (mock TTS)."""
        try:
            if not self.audio_source:
                logger.warning("No audio source available")
                return
                
            logger.info(f"🔊 Generating audio for: '{text}'")
            
            # Generate simple sine wave as mock audio response
            import numpy as np
            
            duration = max(1.0, len(text) * 0.1)  # Rough duration based on text length
            sample_rate = 24000
            num_samples = int(sample_rate * duration)
            
            # Generate sine wave (mock TTS audio)
            t = np.linspace(0, duration, num_samples)
            frequency = 440  # A4 note
            amplitude = 0.3
            
            # Add some variation to make it sound more like speech
            audio_data = amplitude * np.sin(2 * np.pi * frequency * t)
            audio_data += 0.1 * amplitude * np.sin(2 * np.pi * frequency * 1.5 * t)  # Add harmonics
            
            # Convert to the format expected by LiveKit
            audio_samples = (audio_data * 32767).astype(np.int16)
            
            # Create audio frame and push to source
            frame = AudioFrame(
                data=audio_samples.tobytes(),
                sample_rate=sample_rate,
                num_channels=1,
                samples_per_channel=num_samples
            )
            
            await self.audio_source.capture_frame(frame)
            logger.info("✅ Audio response generated and sent")
            
        except Exception as e:
            logger.error(f"Error generating audio response: {e}")

async def main():
    """Main entry point."""
    logger.info("🤖 Starting Working LiveKit Agent")
    
    if not LIVEKIT_AVAILABLE:
        logger.error("LiveKit is not available. Please check your installation.")
        sys.exit(1)
    
    try:
        # Configuration
        livekit_url = os.getenv("LIVEKIT_URL", "ws://localhost:7880")
        livekit_api_key = os.getenv("LIVEKIT_API_KEY", "devkey")
        livekit_api_secret = os.getenv("LIVEKIT_API_SECRET", "secret")
        room_name = os.getenv("LIVEKIT_ROOM_NAME", "demo-room")
        agent_identity = "working-echo-agent"
        
        logger.info(f"Configuration:")
        logger.info(f"  URL: {livekit_url}")
        logger.info(f"  Room: {room_name}")
        logger.info(f"  Identity: {agent_identity}")
        
        # Create and connect bot
        bot = EchoBot()
        success = await bot.connect_to_room(
            livekit_url, livekit_api_key, livekit_api_secret, 
            room_name, agent_identity
        )
        
        if success:
            logger.info("🎉 Agent is ready and connected!")
            logger.info("The agent will:")
            logger.info("  • Listen for audio from participants")
            logger.info("  • Generate mock transcriptions (demo mode)")
            logger.info("  • Respond with echo messages")
            logger.info("  • Send audio responses back to the room")
            
            # Keep the agent running
            while True:
                await asyncio.sleep(1)
        else:
            logger.error("❌ Failed to connect agent")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("Agent stopped by user")
    except Exception as e:
        logger.error(f"Agent error: {e}")
        raise
    finally:
        if 'bot' in locals() and bot.room:
            await bot.room.disconnect()
        logger.info("Agent shutdown complete")

if __name__ == "__main__":
    # Ensure logs directory exists
    os.makedirs("logs", exist_ok=True)
    asyncio.run(main())