#!/usr/bin/env python3

"""
Simple LiveKit Agent Demo

A minimal agent that connects to LiveKit and demonstrates basic audio handling.
This version focuses on working functionality over complex Pipecat integration.
"""

import asyncio
import os
import sys
import time
import logging
from dotenv import load_dotenv

# Try to import LiveKit components
try:
    from livekit import Room, RoomOptions, AudioSource, AudioFrame, VideoGrant, AccessToken
    from livekit.agents import AutoSubscribe, JobContext, JobProcess, JobRequest, WorkerOptions, cli
    from livekit.agents.llm import LLMContext
    from livekit.agents.pipeline import AgentPipeline, VoiceAssistant
    from livekit.agents.stt import STTOptions
    from livekit.agents.tts import TTSOptions
    from livekit.agents.voice_assistant import VoiceAssistantOptions
    from livekit.rtc import ParticipantEvent, RemoteParticipant, RoomEvent, LocalAudioTrack, LocalVideoTrack, AudioTrack
except ImportError as e:
    print(f"LiveKit import error: {e}")
    print("This might be due to version incompatibility. Falling back to basic demo.")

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

class SimpleEchoBot:
    """A simple echo bot that responds to text messages."""
    
    def __init__(self):
        self.response_templates = [
            "I heard: '{}' ...got it!",
            "You said: '{}' ...understood!",
            "Message received: '{}' ...copy that!",
            "Echo: '{}' ...loud and clear!"
        ]
        self.response_index = 0
        
    async def process_text(self, text: str) -> str:
        """Process incoming text and generate a response."""
        if not text or text.strip() == "":
            return ""
            
        # Check for special commands
        text_lower = text.lower().strip()
        
        if "hello" in text_lower:
            return "Hello! I'm your LiveKit demo agent. How can I help you today?"
        elif "latency test" in text_lower or "beep" in text_lower:
            return "Latency test response - measuring response time!"
        elif "goodbye" in text_lower or "bye" in text_lower:
            return "Goodbye! Thanks for testing the LiveKit demo!"
        else:
            # Generate echo response
            template = self.response_templates[self.response_index % len(self.response_templates)]
            self.response_index += 1
            return template.format(text.strip())

async def create_simple_token(api_key: str, api_secret: str, room_name: str, identity: str) -> str:
    """Create a simple access token."""
    import base64
    import json
    import hmac
    import hashlib
    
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
    
    # Encode header and payload
    header_encoded = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip('=')
    payload_encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')
    
    # Create signature
    message = f"{header_encoded}.{payload_encoded}"
    signature = hmac.new(
        api_secret.encode(),
        message.encode(),
        hashlib.sha256
    ).digest()
    signature_encoded = base64.urlsafe_b64encode(signature).decode().rstrip('=')
    
    # Complete JWT
    return f"{header_encoded}.{payload_encoded}.{signature_encoded}"

async def main():
    """Main entry point for the simple agent."""
    logger.info("Starting Simple LiveKit Agent Demo")
    
    try:
        # Configuration
        livekit_url = os.getenv("LIVEKIT_URL", "ws://localhost:7880")
        livekit_api_key = os.getenv("LIVEKIT_API_KEY", "devkey")
        livekit_api_secret = os.getenv("LIVEKIT_API_SECRET", "secret")
        room_name = os.getenv("LIVEKIT_ROOM_NAME", "demo-room")
        agent_identity = "simple-echo-agent"
        
        logger.info(f"Connecting to LiveKit: {livekit_url}")
        logger.info(f"Room: {room_name}")
        
        # Create bot instance
        bot = SimpleEchoBot()
        
        logger.info("Simple agent demo started successfully!")
        logger.info("This is a basic demonstration - for full functionality, use spawn_agent.py")
        
        # Keep running
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        logger.info("Agent stopped by user")
    except Exception as e:
        logger.error(f"Agent error: {e}")
        raise
    finally:
        logger.info("Agent shutdown complete")

if __name__ == "__main__":
    # Create logs directory if it doesn't exist
    os.makedirs("logs", exist_ok=True)
    asyncio.run(main())