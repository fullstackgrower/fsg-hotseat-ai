"""LLM wrapper for interview question generation and response analysis."""

import asyncio
import hashlib
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import AsyncGenerator, Optional

logger = logging.getLogger(__name__)

# Response cache TTL in seconds (T158)
CACHE_TTL_SECONDS = 3600  # 1 hour
CACHE_MAX_SIZE = 100  # Maximum cached responses


@dataclass
class LLMConfig:
    """Configuration for LLM."""

    model_name: str = ""  # Will be set dynamically from model_manager
    base_url: str = "http://localhost:11434"
    temperature: float = 0.7
    max_tokens: int = 512
    timeout: float = 30.0

    def __post_init__(self):
        # Get model from model_manager if not explicitly set
        if not self.model_name:
            from .model_manager import model_manager
            self.model_name = model_manager.current_llm.value


@dataclass
class LLMResponse:
    """Response from LLM."""

    text: str
    tokens_used: int = 0
    finish_reason: str = "stop"
    model: str = ""


@dataclass
class InterviewQuestion:
    """Generated interview question."""

    text: str
    category: str = "general"
    is_follow_up: bool = False
    context: str = ""


@dataclass
class CacheEntry:
    """Cache entry for LLM responses (T158)."""

    response: LLMResponse
    created_at: float
    hits: int = 0


class ResponseCache:
    """Simple TTL-based cache for LLM responses (T158)."""

    def __init__(self, ttl_seconds: int = CACHE_TTL_SECONDS, max_size: int = CACHE_MAX_SIZE):
        self.ttl_seconds = ttl_seconds
        self.max_size = max_size
        self._cache: dict[str, CacheEntry] = {}
        self._lock = asyncio.Lock()

    def _make_key(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate cache key from prompts."""
        combined = f"{system_prompt or ''}::{prompt}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]

    async def get(self, prompt: str, system_prompt: Optional[str] = None) -> Optional[LLMResponse]:
        """Get cached response if available and not expired."""
        key = self._make_key(prompt, system_prompt)

        async with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None

            # Check TTL
            if time.time() - entry.created_at > self.ttl_seconds:
                del self._cache[key]
                return None

            entry.hits += 1
            logger.debug(f"Cache hit for key {key} (hits: {entry.hits})")
            return entry.response

    async def set(
        self,
        prompt: str,
        response: LLMResponse,
        system_prompt: Optional[str] = None,
    ) -> None:
        """Cache a response."""
        key = self._make_key(prompt, system_prompt)

        async with self._lock:
            # Evict old entries if cache is full
            if len(self._cache) >= self.max_size:
                await self._evict_oldest()

            self._cache[key] = CacheEntry(
                response=response,
                created_at=time.time(),
            )
            logger.debug(f"Cached response for key {key}")

    async def _evict_oldest(self) -> None:
        """Remove oldest entries from cache."""
        if not self._cache:
            return

        # Remove 20% of oldest entries
        entries = sorted(
            self._cache.items(),
            key=lambda x: x[1].created_at,
        )
        to_remove = max(1, len(entries) // 5)

        for key, _ in entries[:to_remove]:
            del self._cache[key]

        logger.debug(f"Evicted {to_remove} cache entries")

    async def clear(self) -> None:
        """Clear all cached responses."""
        async with self._lock:
            self._cache.clear()
            logger.info("LLM cache cleared")

    def stats(self) -> dict:
        """Get cache statistics."""
        total_hits = sum(e.hits for e in self._cache.values())
        return {
            "size": len(self._cache),
            "max_size": self.max_size,
            "total_hits": total_hits,
            "ttl_seconds": self.ttl_seconds,
        }


class LLMService:
    """
    LLM service for interview question generation and analysis.

    Uses Ollama for local inference with Qwen2.5-3B model.
    Includes response caching for repeated queries (T158).
    """

    def __init__(self, config: Optional[LLMConfig] = None, enable_cache: bool = True):
        self.config = config or LLMConfig()
        self._client = None
        self._initialized = False
        self._cache = ResponseCache() if enable_cache else None
        self._cache_enabled = enable_cache

    @property
    def is_available(self) -> bool:
        """Check if Ollama is available."""
        # Check if model file exists for offline detection
        model_dir = os.getenv("HOTSEAT_MODEL_DIR", str(Path.home() / ".hotseat-ai" / "models"))
        model_path = Path(model_dir) / "qwen2.5-3b-instruct-q4_k_m.gguf"
        return model_path.exists()

    async def initialize(self) -> bool:
        """Initialize the Ollama client."""
        if self._initialized:
            return True

        try:
            import ollama

            self._client = ollama.AsyncClient(host=self.config.base_url)

            # Verify connection by listing models
            await self._client.list()
            self._initialized = True
            logger.info(f"LLM service connected to Ollama at {self.config.base_url}")
            return True

        except ImportError:
            logger.error("ollama package not installed. Install with: pip install ollama")
            return False
        except Exception as e:
            logger.warning(f"Failed to connect to Ollama: {e}")
            # Still mark as initialized for fallback mode
            self._initialized = True
            return False

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        stream: bool = False,
        use_cache: bool = True,
    ) -> LLMResponse:
        """
        Generate text from the LLM.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            stream: Whether to stream the response
            use_cache: Whether to use response caching (T158)

        Returns:
            LLMResponse with generated text
        """
        # Check cache first (T158)
        if use_cache and self._cache:
            cached = await self._cache.get(prompt, system_prompt)
            if cached:
                return cached

        if not self._initialized:
            await self.initialize()

        if not self._client:
            return self._fallback_response(prompt)

        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = await self._client.chat(
                model=self.config.model_name,
                messages=messages,
                options={
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens,
                },
            )

            result = LLMResponse(
                text=response["message"]["content"],
                tokens_used=response.get("eval_count", 0),
                finish_reason="stop",
                model=self.config.model_name,
            )

            # Cache the response (T158)
            if use_cache and self._cache:
                await self._cache.set(prompt, result, system_prompt)

            return result

        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            return self._fallback_response(prompt)

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream text generation from the LLM.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt

        Yields:
            Text chunks as they are generated
        """
        if not self._initialized:
            await self.initialize()

        if not self._client:
            yield self._fallback_response(prompt).text
            return

        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            async for chunk in await self._client.chat(
                model=self.config.model_name,
                messages=messages,
                stream=True,
                options={
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens,
                },
            ):
                if chunk.get("message", {}).get("content"):
                    yield chunk["message"]["content"]

        except Exception as e:
            logger.error(f"LLM streaming failed: {e}")
            yield f"[Error: {str(e)}]"

    async def generate_question(
        self,
        context: str,
        previous_response: Optional[str] = None,
        job_description: Optional[str] = None,
        question_type: str = "behavioral",
    ) -> InterviewQuestion:
        """
        Generate an interview question.

        Args:
            context: Interview context (role, persona, etc.)
            previous_response: Candidate's previous response (for follow-ups)
            job_description: Job description for tailored questions
            question_type: Type of question (behavioral, technical, situational)

        Returns:
            InterviewQuestion with generated question
        """
        system_prompt = """You are an experienced interviewer conducting a professional job interview.
Generate a single interview question that is:
- Clear and concise
- Appropriate for the role and context
- Open-ended to encourage detailed responses
- Professional in tone

Respond with ONLY the question text, no additional commentary."""

        prompt_parts = [f"Context: {context}"]

        if job_description:
            prompt_parts.append(f"Job Description: {job_description[:500]}...")

        if previous_response:
            prompt_parts.append(f"Previous Response: {previous_response[:300]}...")
            prompt_parts.append("Generate a follow-up question based on this response.")
            is_follow_up = True
        else:
            prompt_parts.append(f"Generate a {question_type} interview question.")
            is_follow_up = False

        prompt = "\n\n".join(prompt_parts)

        response = await self.generate(prompt, system_prompt)

        return InterviewQuestion(
            text=response.text.strip().strip('"'),
            category=question_type,
            is_follow_up=is_follow_up,
            context=context,
        )

    async def analyze_response(
        self,
        question: str,
        response: str,
        job_description: Optional[str] = None,
    ) -> dict:
        """
        Analyze a candidate's response.

        Args:
            question: The interview question
            response: Candidate's response
            job_description: Optional job description for relevance scoring

        Returns:
            Analysis results with scores and feedback
        """
        system_prompt = """You are an expert interview coach analyzing a candidate's response.
Provide constructive feedback in JSON format with these fields:
- clarity_score (0-100): How clear and well-structured the response is
- technical_accuracy_score (0-100): Technical accuracy if applicable
- confidence_score (0-100): Perceived confidence level
- relevance_score (0-100): Relevance to the question
- feedback: Brief constructive feedback (1-2 sentences)
- suggestion: One specific improvement suggestion

Respond with ONLY valid JSON."""

        prompt = f"""Question: {question}

Response: {response}

{f"Job Context: {job_description[:300]}..." if job_description else ""}

Analyze this interview response:"""

        llm_response = await self.generate(prompt, system_prompt, use_cache=False)

        try:
            import json
            # Try to extract JSON from the response (LLM sometimes wraps it in markdown)
            text = llm_response.text.strip()
            # Remove markdown code blocks if present
            if text.startswith("```json"):
                text = text[7:]
            elif text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

            result = json.loads(text)
            logger.debug(f"Parsed LLM response: {result}")
            return result
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse LLM response as JSON: {e}")
            logger.warning(f"Raw response was: {llm_response.text[:500]}")
            # Fallback analysis - treat unparsed responses as 0% score
            return {
                "clarity_score": 0,
                "technical_accuracy_score": 0,
                "confidence_score": 0,
                "relevance_score": 0,
                "feedback": "",
                "suggestion": "",
            }

    async def generate_greeting(
        self,
        persona_name: str,
        persona_role: str,
        candidate_context: Optional[str] = None,
        time_of_day: Optional[str] = None,
    ) -> str:
        """Generate an interview greeting."""
        # Use appropriate time-based greeting
        time_greeting = "Good morning" if time_of_day == "morning" else \
                       "Good afternoon" if time_of_day == "afternoon" else \
                       "Good evening" if time_of_day == "evening" else "Hello"

        system_prompt = f"""You are {persona_name}, a {persona_role} conducting a job interview.
Generate a brief, professional greeting to start the interview.
Start with "{time_greeting}" as the opening.
Be warm but professional. Keep it to 2-3 sentences."""

        prompt = "Generate a greeting to start the interview."
        if candidate_context:
            prompt += f"\n\nCandidate context: {candidate_context}"

        response = await self.generate(prompt, system_prompt)
        return response.text.strip()

    async def generate_response(
        self,
        persona_role: str,
        question: Optional[str],
        answer: str,
    ) -> str:
        """Generate a brief acknowledgment response."""
        system_prompt = f"""You are an interviewer with the role of {persona_role}.
Generate a very brief acknowledgment (1 sentence) before moving to the next question.
Be encouraging but not overly effusive."""

        prompt = f"The candidate answered: {answer[:300]}"
        if question:
            prompt = f"Question: {question}\n\n{prompt}"

        response = await self.generate(prompt, system_prompt)
        return response.text.strip()

    async def generate_closing(
        self,
        persona_name: str,
        persona_role: str,
        questions_asked: int,
    ) -> str:
        """Generate closing remarks."""
        system_prompt = f"""You are {persona_name}, a {persona_role}.
Generate brief closing remarks for an interview that covered {questions_asked} questions.
Thank the candidate and mention next steps. Keep it to 2-3 sentences."""

        prompt = "Generate closing remarks for the interview."

        response = await self.generate(prompt, system_prompt)
        return response.text.strip()

    async def generate_recommendations(
        self,
        feedback_items: list[dict],
        scores: dict[str, int],
        jd_context: Optional[dict] = None,
    ) -> list[str]:
        """Generate personalized recommendations based on interview performance.

        Args:
            feedback_items: List of feedback from individual responses
            scores: Score breakdown by category
            jd_context: Optional job description context

        Returns:
            List of actionable recommendation strings
        """
        system_prompt = """You are an expert interview coach.
Generate 3 specific, actionable recommendations to improve interview performance.
Each recommendation should be 1-2 sentences and directly address observed weaknesses.
Respond with ONLY a JSON array of strings, no other text."""

        # Build context from feedback
        weak_areas = [f for f in feedback_items if f.get("score", 100) < 70]
        feedback_summary = "\n".join([
            f"- {f.get('feedback', '')} ({f.get('score', 0)}%)"
            for f in weak_areas[:5]
        ]) if weak_areas else "No significant weaknesses identified."

        jd_info = ""
        if jd_context and jd_context.get("job_title"):
            jd_info = f"\nTarget Role: {jd_context['job_title']}"
            if jd_context.get("key_skills"):
                jd_info += f"\nKey Skills: {', '.join(jd_context['key_skills'][:5])}"

        prompt = f"""Interview Performance Summary:
- Clarity: {scores.get('clarity', 70)}%
- Technical Accuracy: {scores.get('technical_accuracy', 70)}%
- Confidence: {scores.get('confidence', 70)}%
- Relevance: {scores.get('relevance', 70)}%
{jd_info}

Areas needing improvement:
{feedback_summary}

Generate 3 specific recommendations:"""

        try:
            response = await self.generate(prompt, system_prompt, use_cache=False)
            import json
            recommendations = json.loads(response.text)
            if isinstance(recommendations, list):
                return [str(r) for r in recommendations[:3]]
        except Exception as e:
            logger.warning(f"Failed to parse LLM recommendations: {e}")

        return []

    def _fallback_response(self, prompt: str) -> LLMResponse:
        """Generate fallback response when LLM is unavailable."""
        fallback_questions = [
            "Tell me about a time when you had to solve a difficult problem.",
            "What is your greatest professional achievement?",
            "How do you handle feedback and criticism?",
            "Describe your approach to learning new technologies.",
            "What motivates you in your work?",
        ]

        idx = int(hashlib.md5(prompt.encode()).hexdigest(), 16) % len(fallback_questions)

        return LLMResponse(
            text=fallback_questions[idx],
            tokens_used=0,
            finish_reason="fallback",
            model="fallback",
        )

    def get_cache_stats(self) -> Optional[dict]:
        """Get cache statistics (T158)."""
        if self._cache:
            return self._cache.stats()
        return None

    async def clear_cache(self) -> None:
        """Clear the response cache (T158)."""
        if self._cache:
            await self._cache.clear()

    async def shutdown(self) -> None:
        """Shutdown the LLM service."""
        if self._cache:
            await self._cache.clear()
        self._client = None
        self._initialized = False
        logger.info("LLM service shutdown")


# Global instance
llm = LLMService()
