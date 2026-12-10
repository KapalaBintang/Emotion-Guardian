"""
Unit tests for ConversationContextBuilder (memory windowing and canned-phrase filtering).
"""
from unittest.mock import MagicMock

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.llm.context import ConversationContextBuilder


def _mem(role: str, content: str):
    m = MagicMock()
    m.role = role
    m.content = content
    return m


class TestConversationContextBuilder:

    def test_filters_canned_and_duplicate_ai_messages(self):
        history = [
            _mem("user", "Kode ini error terus"),
            _mem("ai", "Aku di sini untuk mendengarkanmu kapan saja."),
            _mem("user", "Jangan jawab begitu terus"),
            _mem("ai", "Oke, coba cek stack trace baris pertamanya."),
            _mem("ai", "Oke, coba cek stack trace baris pertamanya."),
        ]

        messages = ConversationContextBuilder.build_messages(
            system_prompt="SYS",
            history=history,
            transcript="Masih gagal",
            emotion="neutral",
            level=2,
            decision_text="None",
        )

        assert isinstance(messages[0], SystemMessage)
        ai_messages = [m for m in messages if isinstance(m, AIMessage)]
        assert len(ai_messages) == 1
        assert "stack trace" in ai_messages[0].content
        assert isinstance(messages[-1], HumanMessage)
        assert "mild tension / frustration" in messages[-1].content

    def test_empty_history_produces_system_and_human_only(self):
        messages = ConversationContextBuilder.build_messages(
            system_prompt="SYS",
            history=[],
            transcript="Halo",
            emotion="neutral",
            level=1,
            decision_text="None",
        )
        assert len(messages) == 2
        assert isinstance(messages[0], SystemMessage)
        assert isinstance(messages[1], HumanMessage)
        assert "Anger Level: 1/5" in messages[1].content
