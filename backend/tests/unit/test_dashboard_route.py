"""
Unit tests for /api/v1/dashboard/{stats,history,device} endpoints.
"""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.database import get_db
from app.mqtt.topics import MQTTTopic
from main import app


def _scalars_result(items):
    res = MagicMock()
    res.scalars.return_value.all.return_value = items
    res.scalar_one_or_none.return_value = items[0] if items else None
    return res


@pytest.fixture()
def mock_db():
    session = AsyncMock()
    app.dependency_overrides[get_db] = lambda: session
    yield session
    app.dependency_overrides.clear()


class TestDashboardRoutes:

    def test_stats_empty_returns_defaults(self, mock_db):
        mock_db.execute.return_value = _scalars_result([])
        client = TestClient(app)

        resp = client.get("/api/v1/dashboard/stats")
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_interactions"] == 0
        assert body["calm_score"] == 100

    def test_stats_calculates_calm_score_and_counts(self, mock_db):
        now = datetime.now(timezone.utc)
        ev1 = MagicMock(anger_level=1, emotion_label="neutral", timestamp=now)
        ev2 = MagicMock(anger_level=4, emotion_label="anger", timestamp=now)
        mock_db.execute.return_value = _scalars_result([ev1, ev2])
        client = TestClient(app)

        resp = client.get("/api/v1/dashboard/stats")
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_interactions"] == 2
        assert body["calm_score"] == 50
        assert body["average_anger_level"] == 2.5
        assert body["level_counts"]["1"] == 1
        assert body["level_counts"]["4"] == 1

    def test_history_pairs_events_with_memories(self, mock_db):
        now = datetime.now(timezone.utc)
        conv_id = uuid.uuid4()
        ev = MagicMock(
            id=uuid.uuid4(),
            conversation_id=conv_id,
            emotion_label="anger",
            anger_level=3,
            timestamp=now,
        )
        u_mem = MagicMock(conversation_id=conv_id, role="user", content="Kesel!", timestamp=now)
        a_mem = MagicMock(conversation_id=conv_id, role="ai", content="Tarik napas.", timestamp=now)

        mock_db.execute.side_effect = [
            _scalars_result([ev]),
            _scalars_result([u_mem, a_mem]),
        ]
        client = TestClient(app)

        resp = client.get("/api/v1/dashboard/history?limit=10")
        assert resp.status_code == 200
        items = resp.json()
        assert len(items) == 1
        assert items[0]["user_transcript"] == "Kesel!"
        assert items[0]["ai_response"] == "Tarik napas."
        assert items[0]["anger_level"] == 3

    def test_device_status_returns_mqtt_state(self, mocker, mock_db):
        mock_db.execute.return_value = _scalars_result([4])
        mock_mqtt = MagicMock()
        mock_mqtt._connected.is_set.return_value = True
        mocker.patch("app.api.routes.dashboard.MQTTClient.get_instance", return_value=mock_mqtt)

        client = TestClient(app)
        resp = client.get("/api/v1/dashboard/device")
        assert resp.status_code == 200
        body = resp.json()
        assert body["mqtt_connected"] is True
        assert body["action_topic"] == MQTTTopic.CMD_ACTION.value
        assert body["last_device_level"] == 4
