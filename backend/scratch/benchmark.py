import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")
if not API_KEY:
    print("NO API KEY FOUND!")
    exit(1)

MODELS = [
    "google/gemini-2.5-flash",
    "google/gemini-2.0-flash-exp:free", # free fallback
    "google/gemini-2.0-flash-lite-preview-02-05:free", # fast free fallback
    "qwen/qwen-2.5-coder-32b-instruct:free",
    "meta-llama/llama-3.2-3b-instruct:free",
    "openai/gpt-oss-20b:free" # Current
]

prompt = "User Transcript: I am so mad right now this code isn't working!\nDetected Emotion: anger\nAnger Level: 3\nDecision Context: None"
system_prompt = "You are a calming, firm assistant. Max 2 sentences."

results = []

for model in MODELS:
    print(f"Benchmarking {model}...")
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 150
    }
    
    start_time = time.perf_counter()
    try:
        resp = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload, timeout=10)
        end_time = time.perf_counter()
        
        if resp.status_code == 200:
            data = resp.json()
            latency = end_time - start_time
            response_text = data['choices'][0]['message']['content']
            tokens = data.get('usage', {}).get('total_tokens', 0)
            print(f"[{model}] SUCCESS - {latency:.2f}s - {tokens} tokens")
            results.append({
                "model": model,
                "latency": latency,
                "tokens": tokens,
                "text": response_text
            })
        else:
            print(f"[{model}] FAILED - {resp.status_code} - {resp.text}")
    except Exception as e:
        print(f"[{model}] ERROR - {str(e)}")

print("\n--- SUMMARY ---")
for res in results:
    print(f"{res['model']:<45} | {res['latency']:.2f}s | {res['tokens']} tokens")
