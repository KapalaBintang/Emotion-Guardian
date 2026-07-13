import pytest
import uuid
from unittest.mock import AsyncMock, MagicMock

from app.services.memory import MemoryService
from app.models.user import User
from app.models.conversation import Conversation
from app.models.memory import Memory
from app.models.emotion_event import EmotionEvent


@pytest.fixture
def mock_session():
    return AsyncMock()


@pytest.mark.asyncio
async def test_get_or_create_user_creates_when_not_found(mock_session):
    service = MemoryService(mock_session)
    service.user_repo = MagicMock()
    service.user_repo.get_by_name = AsyncMock(return_value=None)
    
    user = await service.get_or_create_user("test_user")
    
    assert user.name == "test_user"
    service.user_repo.add.assert_called_once()
    mock_session.commit.assert_awaited_once()
    mock_session.refresh.assert_awaited_once_with(user)


@pytest.mark.asyncio
async def test_get_or_create_user_returns_existing(mock_session):
    service = MemoryService(mock_session)
    existing_user = User(id=uuid.uuid4(), name="existing")
    service.user_repo = MagicMock()
    service.user_repo.get_by_name = AsyncMock(return_value=existing_user)
    
    user = await service.get_or_create_user("existing")
    
    assert user.id == existing_user.id
    service.user_repo.add.assert_not_called()
    mock_session.commit.assert_not_called()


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
        anger_level=4
    )
    
    assert service.emotion_repo.add.call_count == 1
    assert service.memory_repo.add.call_count == 2  # user and ai
    mock_session.commit.assert_awaited_once()
