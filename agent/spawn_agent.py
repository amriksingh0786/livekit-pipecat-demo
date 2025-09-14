#!/usr/bin/env python3

"""
Pipecat Agent for LiveKit Demo

This agent joins a LiveKit room and provides echo+modify responses to user speech.
It demonstrates how Pipecat can be used as an agent layer on top of LiveKit's media routing.
"""

import asyncio
import os
import sys
import time
import logging
from typing import AsyncGenerator
from dotenv import load_dotenv

# Pipecat imports
from pipecat.frames.frames import (
    Frame, 
    AudioRawFrame, 
    TextFrame, 
    TranscriptionFrame,
    TTSStartedFrame,
    TTSStoppedFrame
)
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineTask
# Note: Using mock services for demo - replace with real services for production
# from pipecat.services.cartesia import CartesiaTTSService  
# from pipecat.services.deepgram import DeepgramSTTService
try:
    from pipecat.transports.services.livekit import LiveKitTransport
except ImportError:
    # Fallback for different Pipecat versions
    from pipecat.transports.livekit import LiveKitTransport
try:
    from pipecat.vad.silero import SileroVADAnalyzer
except ImportError:
    # Mock VAD if not available
    SileroVADAnalyzer = None

# LiveKit imports
from livekit import api

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('../logs/agent.log')
    ]
)

logger = logging.getLogger(__name__)

class EchoModifyBot:
    """
    A simple bot that echoes user speech with modifications.
    Demonstrates duplex communication and barge-in handling.
    """
    
    def __init__(self):
        self.responses = [
            "got it!",
            "understood!",  
            "I hear you!",
            "received!",
            "copy that!"
        ]
        self.response_index = 0
        self.latency_logs = []
        self.last_speech_time = None
        
    async def process_transcription(self, frame: TranscriptionFrame) -> AsyncGenerator[Frame, None]:
        """Process incoming speech transcription and generate response."""
        
        if not frame.text or frame.text.strip() == "":
            return
            
        user_text = frame.text.strip()
        
        # Record timing for latency measurement
        current_time = time.time()
        if self.last_speech_time:
            processing_latency = (current_time - self.last_speech_time) * 1000
            logger.info(f"Processing latency: {processing_latency:.2f}ms")
        
        # Check for latency test
        if "latency test" in user_text.lower() or "beep" in user_text.lower():
            response_text = "Latency test response - beep back!"
            logger.info(f"Latency test detected: {user_text}")
        else:
            # Generate echo+modify response
            suffix = self.responses[self.response_index % len(self.responses)]
            response_text = f"{user_text} ...{suffix}"
            self.response_index += 1
        
        logger.info(f"User said: '{user_text}' -> Response: '{response_text}'")
        
        # Log the interaction for latency analysis
        self.latency_logs.append({
            'timestamp': current_time,
            'user_text': user_text,
            'response_text': response_text,
            'processing_time_ms': (time.time() - current_time) * 1000
        })
        
        # Yield response frame
        yield TextFrame(text=response_text)
    
    async def on_first_participant_joined(self, transport):
        """Called when the first participant joins the room."""
        logger.info("First participant joined - agent is ready to respond")
        
        # Send a welcome message
        welcome_frame = TextFrame(text="Hello! I'm your Pipecat agent. I'll echo what you say with a fun suffix!")
        await transport.send_frame(welcome_frame)

async def create_agent():
    """Create and configure the Pipecat agent pipeline."""
    
    # Configuration from environment
    livekit_url = os.getenv("LIVEKIT_URL", "ws://localhost:7880")
    livekit_api_key = os.getenv("LIVEKIT_API_KEY", "devkey")
    livekit_api_secret = os.getenv("LIVEKIT_API_SECRET", "secret")
    room_name = os.getenv("LIVEKIT_ROOM_NAME", "demo-room")
    
    logger.info(f"Connecting to LiveKit: {livekit_url}")
    logger.info(f"Room: {room_name}")
    
    # Create bot instance
    bot = EchoModifyBot()
    
    # LiveKit transport configuration
    transport = LiveKitTransport(
        room_url=livekit_url,
        token=create_jwt_token(livekit_api_key, livekit_api_secret, room_name, "pipecat-agent"),
        params={
            "audio": True,
            "video": False,
            "transcription": True
        }
    )
    
    # Speech-to-Text service (using a simple mock for demo)
    stt = MockSTTService()
    
    # Text-to-Speech service (using a simple mock for demo)
    tts = MockTTSService()
    
    # Voice Activity Detection (use mock if not available)
    if SileroVADAnalyzer:
        vad = SileroVADAnalyzer()
        pipeline_components = [
            transport.input_processor(),
            vad,
            stt,
            bot.process_transcription,
            tts,
            transport.output_processor(),
        ]
    else:
        # Simplified pipeline without VAD
        pipeline_components = [
            transport.input_processor(),
            stt,
            bot.process_transcription,
            tts,
            transport.output_processor(),
        ]
    
    # Create the pipeline
    pipeline = Pipeline(pipeline_components)
    
    # Set up transport event handlers
    transport.on_first_participant_joined(bot.on_first_participant_joined)
    
    return transport, pipeline

class MockSTTService:
    """Mock STT service for demo purposes."""
    
    async def process_frame(self, frame: AudioRawFrame) -> AsyncGenerator[Frame, None]:
        """Process audio frames and generate mock transcriptions."""
        # In a real implementation, this would use a service like Deepgram
        # For demo purposes, we'll generate a simple transcription
        if isinstance(frame, AudioRawFrame):
            # Mock transcription - in reality this would be actual speech recognition
            mock_text = f"[Mock transcription at {time.time():.2f}]"
            yield TranscriptionFrame(text=mock_text, user_id="user", timestamp=time.time())

class MockTTSService:
    """Mock TTS service for demo purposes."""
    
    async def process_frame(self, frame: TextFrame) -> AsyncGenerator[Frame, None]:
        """Process text frames and generate mock audio."""
        if isinstance(frame, TextFrame):
            logger.info(f"TTS: Converting text to speech: '{frame.text}'")
            yield TTSStartedFrame()
            
            # In a real implementation, this would generate actual audio
            # For demo, we'll create a simple audio frame
            sample_rate = 16000
            duration = len(frame.text) * 0.1  # Rough estimate
            num_samples = int(sample_rate * duration)
            
            # Generate simple sine wave as placeholder audio
            import numpy as np
            t = np.linspace(0, duration, num_samples)
            frequency = 440  # A4 note
            audio_data = (np.sin(2 * np.pi * frequency * t) * 0.3).astype(np.int16)
            
            yield AudioRawFrame(
                audio=audio_data.tobytes(),
                sample_rate=sample_rate,
                num_channels=1
            )
            
            yield TTSStoppedFrame()

def create_jwt_token(api_key: str, api_secret: str, room_name: str, identity: str) -> str:
    """Create a JWT token for LiveKit authentication."""
    
    # Use LiveKit's token generation
    token = api.AccessToken(api_key, api_secret) \
        .with_identity(identity) \
        .with_name("Pipecat Agent") \
        .with_grants(api.VideoGrants(
            room_join=True,
            room=room_name,
        )).to_jwt()
    
    return token

async def main():
    """Main entry point for the agent."""
    logger.info("Starting Pipecat Agent for LiveKit Demo")
    
    try:
        # Create the agent
        transport, pipeline = await create_agent()
        
        # Create and run the pipeline task
        task = PipelineTask(pipeline)
        runner = PipelineRunner()
        
        logger.info("Agent pipeline created, connecting to LiveKit...")
        
        # Run the pipeline
        await runner.run(task)
        
    except KeyboardInterrupt:
        logger.info("Agent stopped by user")
    except Exception as e:
        logger.error(f"Agent error: {e}")
        raise
    finally:
        logger.info("Agent shutdown complete")

if __name__ == "__main__":
    asyncio.run(main())