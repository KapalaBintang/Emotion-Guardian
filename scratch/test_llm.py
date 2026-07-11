import os
import sys

# Add parent directory to path to import app modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.llm.gemini import GeminiService
from dotenv import load_dotenv

def main():
    print("Testing GeminiService...")
    load_dotenv()
    
    try:
        gemini = GeminiService()
        transcript = "I am so absolutely furious, nothing is working right now!"
        emotion = "anger"
        level = 4
        
        print(f"Input: [Emotion: {emotion}, Level: {level}] Transcript: '{transcript}'")
        
        result = gemini.chat(transcript, emotion, level)
        print("\n--- LLM Response ---")
        print(result.response)
        print(f"Tokens: Prompt={result.prompt_tokens}, Completion={result.completion_tokens}")
        print("--------------------")
    except Exception as e:
        print(f"GeminiService failed: {e}")

if __name__ == "__main__":
    main()
