from pydantic import BaseModel
from typing import Optional

class LLMResponse(BaseModel):
    """
    Structured object representing the LLM's response.
    """
    response: str
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
