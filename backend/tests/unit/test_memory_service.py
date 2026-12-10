"""
Unit tests for MemoryService.
"""
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.conversation import Conversation
from app.models.user import User
from app.services.memory import MemoryService


@pytest.fixture
def mock_session():
    return AsyncMock()


@pytest.mark.asyncio
async def test_get_user_by_id_returns_user(mock_session):
    service = MemoryService(mock_session)
    uid = uuid.uuid4()
    existing_user = User(id=uid, name="alice")
    service.user_repo = MagicMock()
    service.user_repo.get_by_id = AsyncMock(return_value=existing_user)

    user = await service.get_user_by_id(uid)

    assert user is not None
    assert user.id == uid
    service.user_repo.get_by_id.assert_awaited_once_with(uid)


@pytest.mark.asyncio
async def test_get_active_conversation_creates_when_none(mock_session):
    service = MemoryService(mock_session)
    uid = uuid.uuid4()
    service.conversation_repo = MagicMock()
    service.conversation_repo.get_active_for_user = AsyncMock(return_value=None)

    conv = await service.get_active_conversation(uid)

    assert conv.user_id == uid
    service.conversation_repo.add.assert_called_once()
    mock_session.commit.assert_awaited_once()
    mock_session.refresh.assert_awaited_once_with(conv)


@pytest.mark.asyncio
async def test_get_active_conversation_returns_existing(mock_session):
    service = MemoryService(mock_session)
    uid = uuid.uuid4()
    existing_conv = Conversation(id=uuid.uuid4(), user_id=uid)
    service.conversation_repo = MagicMock()
    service.conversation_repo.get_active_for_user = AsyncMock(return_value=existing_conv)

    conv = await service.get_active_conversation(uid)

    assert conv.id == existing_conv.id
    service.conversation_repo.add.assert_not_called()
    mock_session.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_log_interaction(mock_session):
    service = MemoryService(mock_session)
    service.emotion_repo = MagicMock()
    service.memory_repo = MagicMock()

    conv_id = uuid.uuid4()
    await service.log_interaction(
        conversation_id=conv_id,
        user_text="I am angry",
        ai_text="Calm down",
        emotion_label="anger",
        anger_level=4,
    )

    assert service.emotion_repo.add.call_count == 1
    assert service.memory_repo.add.call_count == 2  # user and ai
    mock_session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_conversation_history_delegates_to_repo(mock_session):
    service = MemoryService(mock_session)
    conv_id = uuid.uuid4()
    service.memory_repo = MagicMock()
    service.memory_repo.get_by_conversation = AsyncMock(return_value=[])

    history = await service.get_conversation_history(conv_id, limit=10)

    assert history == []
    service.memory_repo.get_by_conversation.assert_awaited_once_with(conv_id, limit=10)
