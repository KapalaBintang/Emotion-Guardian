import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import SystemMessagePromptTemplate, ChatPromptTemplate
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type
from app.schemas.llm import LLMResponse
from app.prompts.emotion import EMOTION_GUARDIAN_SYSTEM_PROMPT
from app.llm.exceptions import LLMError, LLMRateLimitError
import logging

logger = logging.getLogger(__name__)

class GeminiService:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY is not set.")
            
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=self.api_key,
            temperature=0.7,
            max_tokens=100
        )
        
        self.prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(EMOTION_GUARDIAN_SYSTEM_PROMPT),
            ("human", "User Transcript: {transcript}\nDetected Emotion: {emotion}\nAnger Level: {level}")
        ])
        
        self.chain = self.prompt | self.llm

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type(Exception),
        reraise=True
    )
    def chat(self, transcript: str, emotion: str, level: int) -> LLMResponse:
        try:
            logger.info(f"Generating LLM response for Emotion={emotion}, Level={level}")
            
            response = self.chain.invoke({
                "transcript": transcript,
                "emotion": emotion,
                "level": level
            })
            
            prompt_tokens = response.response_metadata.get('token_usage', {}).get('prompt_tokens')
            completion_tokens = response.response_metadata.get('token_usage', {}).get('completion_tokens')
            
            logger.info("LLM response generated successfully.")
            return LLMResponse(
                response=response.content.strip(),
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens
            )
        except Exception as e:
            err_str = str(e).lower()
            if "429" in err_str or "quota" in err_str or "resource exhausted" in err_str:
                logger.error(f"Rate limit exceeded: {e}")
                raise LLMRateLimitError("Rate limit exceeded for Gemini API.") from e
            logger.error(f"LLM Error: {e}")
            raise LLMError(f"Failed to generate response: {e}") from e
