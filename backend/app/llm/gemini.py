import logging

from langchain_core.prompts import ChatPromptTemplate, SystemMessagePromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from tenacity import retry, retry_if_not_exception_type, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.llm.exceptions import LLMError, LLMRateLimitError
from app.prompts.emotion import EMOTION_GUARDIAN_SYSTEM_PROMPT
from app.schemas.llm import LLMResponse

logger = logging.getLogger(__name__)


class GeminiService:
    """
    Service for generating calming responses via the Gemini LLM.
    Wraps a LangChain pipeline with tenacity retry logic.
    """

    def __init__(self) -> None:
        """
        Initializes the GeminiService from application settings.

        Raises:
            ValueError: If GOOGLE_API_KEY is not configured.
        """
        settings = get_settings()

        self._llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.google_api_key,
            temperature=settings.gemini_temperature,
            max_tokens=settings.gemini_max_tokens,
            # Disable the SDK's own retry so tenacity is the sole retry controller.
            # Without this, the SDK retries internally before our LLMRateLimitError
            # fast-fail logic can intercept the 429, causing ~37s of wasted retries.
            max_retries=0,
        )

        self._prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(EMOTION_GUARDIAN_SYSTEM_PROMPT),
            ("human", "User Transcript: {transcript}\nDetected Emotion: {emotion}\nAnger Level: {level}"),
        ])

        self._chain = self._prompt | self._llm

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=10),
        stop=stop_after_attempt(1),
        # Only retry on transient errors — NOT on rate limit violations
        retry=retry_if_not_exception_type(LLMRateLimitError),
        reraise=True,
    )
    def chat(self, transcript: str, emotion: str, level: int) -> LLMResponse:
        """
        Sends the interaction context to Gemini and returns a structured response.

        Args:
            transcript (str): The user's transcribed speech.
            emotion (str): The detected emotion label.
            level (int): The anger level (1–5).

        Returns:
            LLMResponse: Structured response with text and token usage.

        Raises:
            LLMRateLimitError: If the Gemini API rate limit is exceeded.
            LLMError: If any other LLM-related error occurs.
        """
        try:
            logger.info(f"Generating LLM response — Emotion: {emotion}, Level: {level}")

            response = self._chain.invoke({
                "transcript": transcript,
                "emotion": emotion,
                "level": level,
            })

            token_usage = response.response_metadata.get("token_usage", {})

            logger.info("LLM response generated successfully.")
            return LLMResponse(
                response=response.content.strip(),
                prompt_tokens=token_usage.get("prompt_tokens"),
                completion_tokens=token_usage.get("completion_tokens"),
            )

        except Exception as e:
            err_str = str(e).lower()
            if "429" in err_str or "quota" in err_str or "resource exhausted" in err_str:
                logger.error(f"Rate limit exceeded: {e}")
                raise LLMRateLimitError("Rate limit exceeded for Gemini API.") from e
            logger.error(f"LLM error: {e}")
            raise LLMError(f"Failed to generate response: {e}") from e
