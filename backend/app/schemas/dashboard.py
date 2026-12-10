from datetime import datetime

from pydantic import BaseModel, Field


class DashboardStats(BaseModel):
    total_interactions: int = 0
    calm_score: int = 100
    average_anger_level: float = 1.0
    level_counts: dict[str, int] = Field(
        default_factory=lambda: {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
    )
    recent_trend: list[dict] = Field(default_factory=list)


class InteractionHistoryItem(BaseModel):
    id: str
    user_transcript: str
    ai_response: str
    emotion: str
    anger_level: int
    timestamp: datetime


class DeviceStatus(BaseModel):
    mqtt_connected: bool
    broker_host: str
    action_topic: str
    last_device_level: int = 1
