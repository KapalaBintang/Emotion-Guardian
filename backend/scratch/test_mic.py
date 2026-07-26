import os
import sys

# Add parent directory to path to import app modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.audio.recorder import AudioRecorder
from app.audio.vad import VoiceActivityDetector

def main():
    print("Testing AudioRecorder...")
    recorder = AudioRecorder()
    wav_path = "test_recording.wav"
    try:
        recorder.record(duration=3, output_path=wav_path)
        print(f"Recorded audio saved to {wav_path}")
    except Exception as e:
        print(f"Recording failed: {e}")
        return

    print("Testing VoiceActivityDetector...")
    try:
        vad = VoiceActivityDetector()
        result = vad.detect(wav_path)
        print(f"Speech detected: {result['speech_detected']}")
        print(f"Segments: {result['segments']}")
    except Exception as e:
        print(f"VAD failed: {e}")
        
    print("Testing WhisperService...")
    transcript = None
    try:
        from app.audio.whisper import WhisperService
        whisper = WhisperService()
        transcript = whisper.transcribe(wav_path)
        print(f"Transcript: {transcript.text}")
        print(f"Language: {transcript.language}")
        print(f"Time: {transcript.processing_time:.2f}s")
    except Exception as e:
        print(f"Whisper failed: {e}")
        
    if transcript:
        print("Testing Emotion Engine...")
        try:
            from app.emotion.engine import HeuristicEmotionEngine
            engine = HeuristicEmotionEngine()
            emotion = engine.analyze(wav_path, transcript.text, duration=3.0)
            print(f"Emotion: {emotion.emotion}")
            print(f"Level: {emotion.level}")
            print(f"Confidence: {emotion.confidence:.2f}")
        except Exception as e:
            print(f"Emotion Engine failed: {e}")

if __name__ == "__main__":
    main()
