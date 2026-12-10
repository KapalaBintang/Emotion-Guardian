import logging
from fastapi import APIRouter, Depends
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.models.emotion_event import EmotionEvent
from app.models.memory import Memory
from app.mqtt.client import MQTTClient
from app.mqtt.topics import MQTTTopic
from app.schemas.dashboard import DashboardStats, InteractionHistoryItem, DeviceStatus

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)) -> DashboardStats:
    """Calculates overall emotion statistics, calm score, and recent anger trends."""
    events_res = await db.execute(
        select(EmotionEvent).order_by(desc(EmotionEvent.timestamp)).limit(100)
    )
    events = list(events_res.scalars().all())

    if not events:
        return DashboardStats()

    total = len(events)
    counts = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
    sum_level = 0
    calm_count = 0

    for ev in events:
        lvl_str = str(max(1, min(5, ev.anger_level)))
        counts[lvl_str] = counts.get(lvl_str, 0) + 1
        sum_level += ev.anger_level
        if ev.anger_level <= 2:
            calm_count += 1

    avg_level = round(sum_level / total, 2)
    calm_score = int(round((calm_count / total) * 100))

    # Reverse last 20 for chronological chart display
    recent_trend = [
        {
            "time": ev.timestamp.strftime("%H:%M:%S"),
            "level": ev.anger_level,
            "emotion": ev.emotion_label,
        }
        for ev in reversed(events[:20])
    ]

    return DashboardStats(
        total_interactions=total,
        calm_score=calm_score,
        average_anger_level=avg_level,
        level_counts=counts,
        recent_trend=recent_trend,
    )


@router.get("/dashboard/history", response_model=list[InteractionHistoryItem])
async def get_interaction_history(
    limit: int = 30, db: AsyncSession = Depends(get_db)
) -> list[InteractionHistoryItem]:
    """Retrieves recent paired user transcripts and AI responses with emotion badges."""
    # 1. Fetch recent emotion events (each interaction corresponds 1-to-1 with an event)
    ev_res = await db.execute(
        select(EmotionEvent).order_by(desc(EmotionEvent.timestamp)).limit(limit)
    )
    events = list(ev_res.scalars().all())

    if not events:
        return []

    # 2. Fetch recent memories
    mem_res = await db.execute(
        select(Memory).order_by(desc(Memory.timestamp)).limit(limit * 4)
    )
    memories = list(mem_res.scalars().all())

    items: list[InteractionHistoryItem] = []

    # 3. Robust Event-Driven Pairing (independent of DB row insertion order)
    for ev in events:
        u_mem = None
        a_mem = None

        for m in memories:
            if m.conversation_id == ev.conversation_id:
                diff = abs((m.timestamp - ev.timestamp).total_seconds())
                if diff < 10.0:
                    if m.role == "user" and u_mem is None:
                        u_mem = m
                    elif m.role == "ai" and a_mem is None:
                        a_mem = m
            if u_mem and a_mem:
                break

        if u_mem and a_mem:
            items.append(
                InteractionHistoryItem(
                    id=str(ev.id),
                    user_transcript=u_mem.content,
                    ai_response=a_mem.content,
                    emotion=ev.emotion_label or "neutral",
                    anger_level=ev.anger_level or 1,
                    timestamp=ev.timestamp,
                )
            )

    return items[:limit]


@router.get("/dashboard/device", response_model=DeviceStatus)
async def get_device_status(db: AsyncSession = Depends(get_db)) -> DeviceStatus:
    """Returns the live connection state of the MQTT Broker and the latest device anger level."""
    settings = get_settings()
    client = MQTTClient.get_instance()
    is_connected = client._connected.is_set()

    last_ev_res = await db.execute(
        select(EmotionEvent.anger_level).order_by(desc(EmotionEvent.timestamp)).limit(1)
    )
    last_level = last_ev_res.scalar_one_or_none() or 1

    return DeviceStatus(
        mqtt_connected=is_connected,
        broker_host=settings.mqtt_host,
        action_topic=MQTTTopic.CMD_ACTION.value,
        last_device_level=last_level,
    )
