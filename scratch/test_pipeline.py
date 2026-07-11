import os
import sys
from dotenv import load_dotenv

# Add parent directory to path to import app modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.audio.recorder import AudioRecorder
from app.audio.vad import VoiceActivityDetector
from app.audio.whisper import WhisperService
from app.emotion.engine import HeuristicEmotionEngine
from app.llm.gemini import GeminiService
from app.services.ai import AIService

def main():
    print("Initializing full AI Pipeline...")
    load_dotenv()
    
    try:
        recorder = AudioRecorder()
        vad = VoiceActivityDetector()
        whisper = WhisperService()
        emotion = HeuristicEmotionEngine()
        gemini = GeminiService()
        
        service = AIService(
            recorder=recorder,
            vad=vad,
            whisper=whisper,
            emotion_engine=emotion,
            gemini=gemini
        )
        
        print("\n--- Pipeline Ready ---")
        print("Please speak into the microphone for 5 seconds...")
        result = service.process_interaction(duration=5, temp_audio_path="scratch_temp.wav")
        
        print("\n--- Pipeline Result ---")
        print(f"Speech Detected: {result.speech_detected}")
        if result.speech_detected:
            print(f"Transcript: {result.transcript}")
            print(f"Emotion: {result.emotion} (Level {result.anger_level})")
            print(f"AI Response: {result.ai_response}")
        print(f"Processing Time: {result.processing_time:.2f}s")
        print("-----------------------")
        
    except Exception as e:
        print(f"Pipeline execution failed: {e}")

if __name__ == "__main__":
    main()
