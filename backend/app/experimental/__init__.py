"""
EXPERIMENTAL modules for Emotion Guardian.

This package holds prototype event-driven streaming components (StreamPipeline,
EventBus, StreamRecorder, ConversationStateManager) that are NOT wired into the
production FastAPI application (main.py). Production requests run through
POST /api/v1/interact via AIService.
"""
