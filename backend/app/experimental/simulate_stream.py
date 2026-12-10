"""
EXPERIMENTAL: Standalone simulation runner for StreamPipeline.
Uses synthetic audio when no WAV path is provided. Not wired into main.py.
"""
import asyncio
import logging
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from dotenv import load_dotenv

load_dotenv()

from app.audio.vad import VoiceActivityDetector
from app.audio.whisper import WhisperService
from app.core.config import get_settings
from app.emotion.engine import HeuristicEmotionEngine
from app.experimental.conversation_state import ConversationStateManager
from app.experimental.event_bus import EventBus
from app.experimental.stream_pipeline import StreamPipeline
from app.experimental.stream_recorder import StreamRecorder
from app.services.decision import DecisionEngine

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("simulator")

async def main():
    settings = get_settings()
    
    # Initialize components
    event_bus = EventBus()
    state_manager = ConversationStateManager(cooldown_ms=settings.cooldown_ms)
    vad = VoiceActivityDetector()
    whisper = WhisperService()
    emotion = HeuristicEmotionEngine()
    decision = DecisionEngine()
    class MockLLM:
        async def chat(self, transcript, emotion, level, decision, history):
            await asyncio.sleep(1.0) # simulate LLM latency
            class MockResponse:
                response = f"Simulated response to: {transcript}"
            return MockResponse()
    
    llm = MockLLM()
    
    # Skip Memory and MQTT for standalone test
    pipeline = StreamPipeline(
        event_bus=event_bus,
        state_manager=state_manager,
        whisper=whisper,
        emotion_engine=emotion,
        decision_engine=decision,
        llm=llm,
        memory_service=None,
        mqtt_service=None
    )
    
    recorder = StreamRecorder(event_bus, vad)
    
    # Load optional WAV path from CLI arg, or synthesize a 1.5s tone
    if len(sys.argv) > 1 and Path(sys.argv[1]).exists():
        audio_data, sr = sf.read(sys.argv[1], dtype="float32", always_2d=False)
        if audio_data.ndim == 2:
            audio_data = audio_data.mean(axis=1)
    else:
        sr = settings.stream_sample_rate
        t = np.linspace(0, 1.5, int(sr * 1.5), endpoint=False)
        audio_data = (np.sin(2 * np.pi * 440 * t) * 0.25).astype(np.float32)
        
    chunk_size = recorder.chunk_size
    
    chunks = []
    for i in range(0, len(audio_data), chunk_size):
        chunk = audio_data[i:i+chunk_size]
        if len(chunk) < chunk_size:
            chunk = np.pad(chunk, (0, chunk_size - len(chunk)))
        chunks.append(chunk)

    silence_chunk = np.zeros(chunk_size, dtype=np.float32)

    class MockStream:
        def __init__(self):
            self.sequence = []
            self.idx = 0
            
        def read_chunk(self, timeout=0.1):
            if self.idx >= len(self.sequence):
                time.sleep(0.1)
                raise Exception("Empty")
            chunk = self.sequence[self.idx]
            self.idx += 1
            time.sleep(settings.frame_duration_ms / 1000.0)  # Real-time simulation
            return chunk

        def start(self): pass
        def stop(self): pass
        
    mock_stream = MockStream()
    
    # Sequence: 1s silence, then dummy speech, then 2s silence, then dummy speech again (interrupt test if fast enough, or just 2nd utterance)
    logger.info("Building mock audio sequence...")
    silence_1s = [silence_chunk] * int(1.0 * sr / chunk_size)
    silence_2s = [silence_chunk] * int(2.0 * sr / chunk_size)
    silence_5s = [silence_chunk] * int(5.0 * sr / chunk_size)
    
    mock_stream.sequence.extend(silence_1s)
    mock_stream.sequence.extend(chunks) # Utterance 1
    mock_stream.sequence.extend(silence_2s) # Trigger silence timeout, start processing
    mock_stream.sequence.extend(chunks) # Utterance 2 (Might happen during thinking/speaking of Utterance 1!)
    mock_stream.sequence.extend(silence_5s) # Wait for processing

    recorder.stream = mock_stream
    
    # Start the recorder loop manually as a task
    logger.info("Starting recorder loop...")
    recorder._running = True
    vad.reset_states()
    task = asyncio.create_task(recorder._process_loop())
    
    # Wait for the sequence to complete processing
    try:
        # Give enough time for the pipeline to finish both utterances
        total_audio_time = len(mock_stream.sequence) * (settings.frame_duration_ms / 1000.0)
        logger.info(f"Simulating {total_audio_time:.1f}s of audio...")
        await asyncio.sleep(total_audio_time + 15.0) 
    except KeyboardInterrupt:
        pass
    finally:
        recorder._running = False
        task.cancel()
        logger.info("Simulation finished.")

if __name__ == "__main__":
    asyncio.run(main())
