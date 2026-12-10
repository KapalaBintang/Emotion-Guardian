"""
Emotion Guardian — Hands-Free Continuous Voice Listener
Allows continuous, interactive voice conversations with the AI without
manually triggering HTTP requests in Swagger or Postman.

Usage:
    cd backend
    uv run python run_voice_loop.py
"""
import asyncio
import logging
import sys
import uuid
from pathlib import Path

# Fix Windows asyncio event loop policy for aiomqtt
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from dotenv import load_dotenv
load_dotenv(".env")

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.api.dependencies import get_ai_service
from app.services.memory import MemoryService
from app.mqtt.client import MQTTClient
from app.models.user import User
from sqlalchemy import select

# Configure clean logging
logging.basicConfig(
    level=logging.WARNING, # Suppress verbose logs to keep CLI clean
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("voice_loop")
logger.setLevel(logging.INFO)


async def get_or_create_user(session) -> uuid.UUID:
    """Retrieve existing user or create a default one for memory persistence."""
    settings = get_settings()
    res = await session.execute(select(User).limit(1))
    user = res.scalars().first()
    if user:
        return user.id

    new_user = User(id=settings.default_user_id, name=settings.default_user_name)
    session.add(new_user)
    await session.commit()
    await session.refresh(new_user)
    return new_user.id


async def main():
    print("\n" + "=" * 65)
    print("  🎙️  EMOTION GUARDIAN — HANDS-FREE VOICE LISTENER")
    print("  Status: Mikrofon selalu siaga mendengarkan secara otomatis.")
    print("  Tekan [Ctrl + C] kapan saja di terminal ini untuk berhenti.")
    print("=" * 65 + "\n")

    # 1. Start MQTT background connection with a dedicated client ID
    mqtt_client = MQTTClient.get_instance(client_id=f"voice_loop_{uuid.uuid4().hex[:6]}")
    await mqtt_client.start()
    
    # Wait for MQTT connection
    for _ in range(10):
        if mqtt_client._connected.is_set():
            break
        await asyncio.sleep(0.3)
    
    if mqtt_client._connected.is_set():
        print("✅ Terhubung ke MQTT Broker (Layar TFT & Speaker ESP32 Sinkron).")
    else:
        print("⚠️  Peringatan: MQTT Broker belum terhubung (ESP32 mungkin tidak merespon).")

    # 2. Initialize AI Service
    print("🧠 Memuat model AI (Silero VAD, Whisper, Heuristic Engine, LLM)...")
    ai_service = get_ai_service()
    print("✅ Model AI siap digunakan!\n")

    # 3. Resolve active User ID
    async with AsyncSessionLocal() as session:
        user_id = await get_or_create_user(session)

    interaction_count = 0

    try:
        while True:
            interaction_count += 1
            print("-" * 55)
            print(f"🟢 [SIAGA #{interaction_count}] Mendengarkan suara Anda...")

            async with AsyncSessionLocal() as session:
                memory_service = MemoryService(session)

                try:
                    result = await ai_service.process_interaction(
                        duration=30.0,
                        user_id=user_id,
                        memory_service=memory_service
                    )

                    if result.speech_detected and result.transcript.strip():
                        print(f"\n🎤 ANDA     : \"{result.transcript}\"")
                        print(f"📊 EMOSI    : {result.emotion.upper()} (Anger Level: {result.anger_level})")
                        print(f"🤖 AI       : \"{result.ai_response}\"")
                        
                        # Cooldown to let DFPlayer finish playing track before listening again
                        print("\n⏳ Cooldown: Memberi jeda speaker berbicara...")
                        await asyncio.sleep(3.5)
                    else:
                        # VAD timed out without speech, loop smoothly
                        pass

                except Exception as e:
                    print(f"❌ Error saat memproses suara: {e}")
                    await asyncio.sleep(1.0)

    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\n\n🛑 Menghentikan Hands-Free Voice Listener. Sampai jumpa!")
    finally:
        await mqtt_client.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
