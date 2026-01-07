"""LLM wrapper for interview question generation and response analysis."""

import asyncio
import hashlib
import logging
import os
import time
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from src.services.question_generator import InterviewQuestion as QGInterviewQuestion


def strip_quotes(text: str) -> str:
    """Strip surrounding quotes (single, double, or curly) from LLM output."""
    if not text:
        return text
    result = text.strip()
    # Define quote pairs to strip (opening, closing)
    quote_pairs = [
        ('"', '"'),  # Straight double quotes
        ("'", "'"),  # Straight single quotes
        ('"', '"'),  # Curly double quotes
        (""", """),  # Curly single quotes
    ]
    # Keep stripping quotes until none remain at edges
    changed = True
    while changed and result:
        changed = False
        for open_q, close_q in quote_pairs:
            if result.startswith(open_q) and result.endswith(close_q):
                result = result[len(open_q) : -len(close_q)].strip()
                changed = True
                break
    return result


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


# Note: InterviewQuestion is imported from question_generator.py
# to ensure consistency across the codebase


@dataclass
class CacheEntry:
    """Cache entry for LLM responses (T158)."""

    response: LLMResponse
    created_at: float
    hits: int = 0


class ResponseCache:
    """Simple TTL-based cache for LLM responses (T158)."""

    def __init__(
        self, ttl_seconds: int = CACHE_TTL_SECONDS, max_size: int = CACHE_MAX_SIZE
    ):
        self.ttl_seconds = ttl_seconds
        self.max_size = max_size
        self._cache: dict[str, CacheEntry] = {}
        self._lock = asyncio.Lock()

    def _make_key(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate cache key from prompts."""
        combined = f"{system_prompt or ''}::{prompt}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]

    async def get(
        self, prompt: str, system_prompt: Optional[str] = None
    ) -> Optional[LLMResponse]:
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

    def _get_strictness_prompt(self, grading_scale: str = "normal") -> str:
        """Get strictness guidelines based on the grading scale."""
        if grading_scale == "critical":
            return (
                "You are an EXTREMELY CRITICAL interview evaluator. You hold the candidate to the highest elite standards. "
                "Most answers should score between 20-40%. Only master-level responses with exceptional detail, "
                "specific metrics, and perfect structure should score above 70%."
            )
        elif grading_scale == "relaxed":
            return (
                "You are a SUPPORTIVE and encouraging interview coach. While you should be honest, you should look for "
                "potential and give the candidate the benefit of the doubt. Most answers should score between 60-80%. "
                "Provide constructive feedback that focuses on small steps for improvement."
            )
        else:  # normal
            return (
                "You are a professional interview evaluator. You evaluate responses fairly but strictly. "
                "Acknowledge good points but don't ignore gaps. Most average interview answers should score between 40-60%. "
                "Scores above 80% should be reserved for truly standout responses."
            )

    @property
    def is_available(self) -> bool:
        """Check if Ollama is available."""
        # Check if model file exists for offline detection
        model_dir = os.getenv(
            "HOTSEAT_MODEL_DIR", str(Path.home() / "HotSeatAI" / "models")
        )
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
            logger.error(
                "ollama package not installed. Install with: pip install ollama"
            )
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
        json_mode: bool = False,
    ) -> LLMResponse:
        """
        Generate text from the LLM.

        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            stream: Whether to stream the response
            use_cache: Whether to use response caching (T158)
            json_mode: Whether to request JSON formatted output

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

            # Build request kwargs
            request_kwargs = {
                "model": self.config.model_name,
                "messages": messages,
                "options": {
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens,
                },
            }

            # Add JSON format if requested
            if json_mode:
                request_kwargs["format"] = "json"

            response = await self._client.chat(**request_kwargs)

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
    ) -> "QGInterviewQuestion":
        """
        Generate an interview question.

        Args:
            context: Interview context (role, persona, etc.)
            previous_response: Candidate's previous response (for follow-ups)
            job_description: Job description for tailored questions
            question_type: Type of question (behavioral, technical, situational)

        Returns:
            InterviewQuestion with generated question (from question_generator module)
        """
        # Import here to avoid circular imports
        from src.services.question_generator import (
            InterviewQuestion,
            QuestionDifficulty,
            QuestionType,
        )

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
        else:
            prompt_parts.append(f"Generate a {question_type} interview question.")

        prompt = "\n\n".join(prompt_parts)

        response = await self.generate(prompt, system_prompt)

        # Map question_type string to QuestionType enum
        type_mapping = {
            "behavioral": QuestionType.BEHAVIORAL,
            "technical": QuestionType.TECHNICAL,
            "situational": QuestionType.SITUATIONAL,
            "experience": QuestionType.EXPERIENCE,
            "cultural_fit": QuestionType.CULTURAL_FIT,
            "problem_solving": QuestionType.PROBLEM_SOLVING,
        }
        q_type = type_mapping.get(question_type.lower(), QuestionType.BEHAVIORAL)

        return InterviewQuestion(
            question=strip_quotes(response.text),
            question_type=q_type,
            difficulty=QuestionDifficulty.MEDIUM,
            topic=context[:50] if context else "general",
        )

    async def analyze_response(
        self,
        question: str,
        response: str,
        job_description: Optional[str] = None,
        grading_scale: str = "normal",
    ) -> dict:
        """
        Analyze a candidate's response.

        Args:
            question: The interview question
            response: Candidate's response
            job_description: Optional job description for relevance scoring
            grading_scale: Strictness of grading (relaxed, normal, critical)

        Returns:
            Analysis results with scores and feedback
        """
        # Calculate response metrics for context
        word_count = len(response.split())

        strictness_guidelines = self._get_strictness_prompt(grading_scale)

        system_prompt = f"""{strictness_guidelines}

SCORING CRITERIA:

CLARITY (0-100):
- 0-20: Incoherent, rambling, or incomprehensible
- 21-40: Poorly structured, hard to follow, lacks organization
- 41-60: Basic structure but missing clear beginning/middle/end, some tangents
- 61-80: Well-organized with clear points, easy to follow
- 81-100: Exceptionally clear, perfect structure, compelling narrative

DOMAIN EXPERTISE (0-100):
- 0-20: Factually wrong or no relevant domain knowledge demonstrated
- 21-40: Vague or superficial, lacks any specific professional details
- 41-60: Some correct concepts but missing depth, no concrete examples
- 61-80: Accurate with good depth, includes specific methods/approaches
- 81-100: Expert-level depth, precise terminology, demonstrates mastery

CONFIDENCE (0-100):
- 0-20: Uncertain, excessive hedging, apologetic tone
- 21-40: Hesitant, lacks conviction, many filler words
- 41-60: Neutral tone, neither confident nor uncertain
- 61-80: Assured delivery, clear ownership of statements
- 81-100: Commanding presence, speaks with authority

RELEVANCE (0-100):
- 0-20: Completely off-topic or doesn't address the question
- 21-40: Tangentially related, mostly misses the point
- 41-60: Addresses question partially, missing key aspects
- 61-80: Directly answers question with appropriate detail
- 81-100: Perfectly targeted, addresses all aspects with insight

PENALTIES & BONUSES:
- Short answers (<30 words): Max 40% for clarity, max 50% for domain expertise
- No specific examples: Max 60% for relevance and domain expertise
- Generic/vague statements: Max 50% across all scores
- No metrics/numbers when discussing achievements: Max 60% for domain expertise
- Doesn't use STAR method for behavioral questions: Max 50% for clarity

Output JSON with: clarity_score, domain_expertise_score, confidence_score, relevance_score, feedback, suggestion"""

        prompt = f"""Question: {question}

Candidate's Response ({word_count} words): {response}

{f"Job Context: {job_description[:300]}..." if job_description else ""}

Evaluate this response according to the provided strictness guidelines."""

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
                "domain_expertise_score": 0,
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
        company_name: Optional[str] = None,
        candidate_title: Optional[str] = None,
        candidate_name: Optional[str] = None,
    ) -> str:
        """Generate an interview greeting."""
        # Use appropriate time-based greeting
        time_greeting = (
            "Good morning"
            if time_of_day == "morning"
            else (
                "Good afternoon"
                if time_of_day == "afternoon"
                else "Good evening" if time_of_day == "evening" else "Hello"
            )
        )

        # Always include company name if provided (including "Acme" fallback)
        company_phrase = f" at {company_name}" if company_name else ""

        # Build candidate description - prefer explicit name/title over parsing resume
        candidate_info = ""
        if candidate_name:
            candidate_info += f" The candidate's name is {candidate_name}."
        if candidate_title:
            candidate_info += f" They are a {candidate_title}."

        # Build greeting instructions
        name_instruction = (
            f"Address the candidate by name: {candidate_name}."
            if candidate_name
            else ""
        )
        title_instruction = (
            f"Mention that you are excited to learn more about their experience as a {candidate_title}."
            if candidate_title
            else ""
        )

        system_prompt = f"""You are {persona_name}, a {persona_role}{company_phrase} conducting a job interview.{candidate_info}
Generate a brief, professional greeting to start the interview.
Start with "{time_greeting}" as the opening.
{name_instruction}
{title_instruction}
Be warm but professional. Keep it to 2-3 sentences.

IMPORTANT: Output ONLY the greeting itself. No options, no alternatives, no meta-commentary.
Just the exact words you would say to the candidate."""

        prompt = "Generate ONE greeting to start the interview. Output only the greeting text, nothing else."
        # Only pass resume context if no explicit name/title was provided
        if not candidate_name and not candidate_title and candidate_context:
            prompt += f"\n\nCandidate context: {candidate_context[:200]}"

        response = await self.generate(prompt, system_prompt)
        greeting = strip_quotes(response.text)

        # If LLM returned options, fall back to default
        if "Option" in greeting or "**" in greeting or "Which one" in greeting:
            name_part = f", {candidate_name}" if candidate_name else ""
            title_phrase = f" as a {candidate_title}" if candidate_title else ""
            greeting = f"{time_greeting}{name_part}! Thanks for taking the time to meet with me today. I'm {persona_name}, and I'm looking forward to learning more about your background{title_phrase}."

        return greeting

    async def classify_input(
        self,
        question: str,
        user_input: str,
        persona_name: Optional[str] = None,
        persona_role: Optional[str] = None,
        company_name: Optional[str] = None,
    ) -> dict:
        """
        Classify candidate's input relative to the current question.

        Args:
            question: The interview question asked
            user_input: Candidate's input
            persona_name: Interviewer's name
            persona_role: Interviewer's role
            company_name: Company name

        Returns:
            Dictionary with classification and suggested response
        """
        # Build persona context
        persona_context = ""
        if persona_name or persona_role or company_name:
            parts = []
            if persona_name:
                parts.append(f"Your name is {persona_name}")
            if persona_role:
                parts.append(f"your role is {persona_role}")
            if company_name:
                parts.append(f"you work at {company_name}")
            persona_context = f"\n\nYou are the interviewer. {', '.join(parts)}. Use these EXACT details in your response - never use placeholders like [Interviewer Name]."

        system_prompt = f"""You are an interview assistant.
Analyze the candidate's input in relation to the current interview question.
Classify the input into one of these categories:
- "answer": The candidate is providing an answer to the question.
- "clarification": The candidate is asking for more details, clarification, or a repetition of the question.
- "other": The candidate is saying something unrelated or asking to skip.

If it's a "clarification" or "other", provide a helpful, professional response as the interviewer.{persona_context}
If it's an "answer", provide an empty string for suggested_response.

TTS FORMATTING: Use periods for pauses. Never wrap in quotes. Use natural contractions.

Respond with ONLY valid JSON:
{{
  "classification": "answer" | "clarification" | "other",
  "reason": "short explanation",
  "suggested_response": "The interviewer's response if classification is not 'answer'"
}}"""

        prompt = f"Question: {question}\nCandidate Input: {user_input}"

        try:
            llm_response = await self.generate(prompt, system_prompt, use_cache=False)
            import json

            text = llm_response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            elif text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

            result = json.loads(text)
            return result
        except Exception as e:
            logger.warning(f"Failed to classify input: {e}")
            return {
                "classification": "answer",
                "reason": "fallback default",
                "suggested_response": "",
            }

    async def generate_response(
        self,
        persona_role: str,
        question: Optional[str],
        answer: str,
    ) -> str:
        """Generate a brief acknowledgment response."""
        # Handle minimal/empty answers appropriately
        answer_length = len(answer.strip())
        is_minimal = answer_length < 20 or answer.lower().strip() in [
            "no",
            "not really",
            "i don't know",
            "pass",
            "skip",
            "next",
            "yes",
            "yeah",
            "sure",
            "ok",
            "okay",
            "um",
            "uh",
        ]

        if is_minimal:
            # Use a simple, appropriate acknowledgment for minimal answers
            minimal_responses = [
                "Okay, let's move on to the next question.",
                "Understood. Let me ask you something else.",
                "That's fine, let's continue.",
                "Alright, moving on.",
            ]
            import random

            return random.choice(minimal_responses)

        system_prompt = f"""You are an interviewer with the role of {persona_role}.
Generate a very brief acknowledgment (1 sentence) before moving to the next question.
Be encouraging but not overly effusive.
Do NOT say things like "That's really insightful" or "Great answer" for short or unclear answers.
Match your enthusiasm to the depth of their response."""

        prompt = f"The candidate answered: {answer[:300]}"
        if question:
            prompt = f"Question: {question}\n\n{prompt}"

        response = await self.generate(prompt, system_prompt)
        return strip_quotes(response.text)

    async def generate_closing(
        self,
        persona_name: str,
        persona_role: str,
        questions_asked: int,
        company_name: Optional[str] = None,
    ) -> str:
        """Generate closing remarks."""
        # Always include company name if provided (including "Acme" fallback)
        company_phrase = f" at {company_name}" if company_name else ""
        system_prompt = f"""You are {persona_name}, a {persona_role}{company_phrase}, conducting a job interview.
Generate brief closing remarks for an interview that covered {questions_asked} questions.

IMPORTANT: Output ONLY ONE closing statement. Do NOT provide multiple options or alternatives.
Do NOT include phrases like "Option 1", "Here are a few options", or any meta-commentary.
Just output the actual closing remarks you would say directly to the candidate.

Keep it to 2-3 natural sentences: thank the candidate and briefly mention next steps."""

        prompt = "Generate the closing remarks now."

        response = await self.generate(prompt, system_prompt)
        closing = strip_quotes(response.text)

        # If LLM returned multiple options anyway, extract just the first one
        if "Option" in closing or "**Option" in closing:
            logger.debug("Closing contained options, extracting first one")
            lines = closing.split("\n")
            for line in lines:
                line = line.strip()
                # Skip option headers and find actual content
                if (
                    line
                    and not line.startswith("Option")
                    and not line.startswith("**Option")
                    and not line.startswith("---")
                ):
                    if not line.startswith("*") and len(line) > 20:
                        closing = strip_quotes(line.strip("*"))
                        break

        return closing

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
        feedback_summary = (
            "\n".join(
                [
                    f"- {f.get('feedback', '')} ({f.get('score', 0)}%)"
                    for f in weak_areas[:5]
                ]
            )
            if weak_areas
            else "No significant weaknesses identified."
        )

        jd_info = ""
        if jd_context and jd_context.get("job_title"):
            jd_info = f"\nTarget Role: {jd_context['job_title']}"
            if jd_context.get("key_skills"):
                jd_info += f"\nKey Skills: {', '.join(jd_context['key_skills'][:5])}"

        prompt = f"""Interview Performance Summary:
- Clarity: {scores.get('clarity', 70)}%
- Domain Expertise: {scores.get('domain_expertise', scores.get('technical_accuracy', 70))}%
- Confidence: {scores.get('confidence', 70)}%
- Relevance: {scores.get('relevance', 70)}%
{jd_info}

Areas needing improvement:
{feedback_summary}

Generate 3 specific recommendations:"""

        try:
            response = await self.generate(prompt, system_prompt, use_cache=False)
            import json
            import re

            text = response.text.strip() if response and response.text else ""

            if not text:
                logger.warning("LLM returned empty response for recommendations")
                return []

            # Try to extract JSON array from response
            # Sometimes LLM wraps it in markdown code blocks
            json_match = re.search(r"\[.*\]", text, re.DOTALL)
            if json_match:
                text = json_match.group(0)

            recommendations = json.loads(text)
            if isinstance(recommendations, list):
                return [str(r) for r in recommendations[:3]]
        except json.JSONDecodeError as e:
            logger.warning(
                f"Failed to parse LLM recommendations JSON: {e}. Response: {text[:200] if text else '(empty)'}"
            )
        except Exception as e:
            logger.warning(f"Failed to generate LLM recommendations: {e}")

        return []

    async def analyze_star_method(
        self,
        question: str,
        response: str,
    ) -> dict:
        """
        Analyze a response for STAR method usage (Situation-Task-Action-Result).

        Args:
            question: The interview question
            response: Candidate's response

        Returns:
            STAR analysis with component scores and feedback
        """
        word_count = len(response.split())

        system_prompt = """You are a STRICT interview evaluator assessing STAR method usage.
Be critical - most candidates fail to properly use STAR format.

SCORING EACH COMPONENT (0-100):
- 0-20: Component completely missing
- 21-40: Vaguely implied but not explicitly stated
- 41-60: Present but lacks specificity or detail
- 61-80: Clear and specific with good detail
- 81-100: Excellent with concrete specifics, metrics, or compelling narrative

STRICT RULES:
- If response is under 50 words: Max 30% for any component
- If no specific example given: "present" should be false
- If component is generic ("I worked on a project"): Max 40%
- Action must describe PERSONAL contributions, not team work
- Result MUST include measurable outcomes for score >60%

Respond with ONLY valid JSON:
{
  "situation": {"present": bool, "score": 0-100, "excerpt": "text or null", "feedback": "string"},
  "task": {"present": bool, "score": 0-100, "excerpt": "text or null", "feedback": "string"},
  "action": {"present": bool, "score": 0-100, "excerpt": "text or null", "feedback": "string"},
  "result": {"present": bool, "score": 0-100, "excerpt": "text or null", "feedback": "string"},
  "star_complete": bool,
  "overall_star_score": 0-100,
  "improvement_suggestion": "specific actionable tip"
}"""

        prompt = f"""Question: {question}

Response ({word_count} words): {response}

Evaluate STAR method usage STRICTLY:"""

        llm_response = await self.generate(prompt, system_prompt, use_cache=False)

        try:
            import json

            text = llm_response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            elif text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

            result = json.loads(text)
            return result
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse STAR analysis JSON: {e}")
            return {
                "situation": {
                    "present": False,
                    "score": 0,
                    "excerpt": None,
                    "feedback": "Unable to analyze",
                },
                "task": {
                    "present": False,
                    "score": 0,
                    "excerpt": None,
                    "feedback": "Unable to analyze",
                },
                "action": {
                    "present": False,
                    "score": 0,
                    "excerpt": None,
                    "feedback": "Unable to analyze",
                },
                "result": {
                    "present": False,
                    "score": 0,
                    "excerpt": None,
                    "feedback": "Unable to analyze",
                },
                "star_complete": False,
                "overall_star_score": 0,
                "improvement_suggestion": "Structure your responses using the STAR method.",
            }

    async def analyze_communication(
        self,
        response: str,
        word_count: int,
    ) -> dict:
        """
        Analyze communication effectiveness of a response.

        Args:
            response: Candidate's response text
            word_count: Number of words in the response

        Returns:
            Communication analysis with scores
        """
        system_prompt = """You are a STRICT evaluator of interview communication quality.
Most candidates communicate poorly in interviews - be critical.

SCORING CRITERIA (0-100):
Articulation:
- 0-30: Rambling, unclear, poor vocabulary
- 31-50: Basic clarity but lacks polish
- 51-70: Clear but unremarkable
- 71-90: Well-articulated with good vocabulary
- 91-100: Exceptionally eloquent (rare)

Specificity:
- 0-30: Vague generalities only ("I did things")
- 31-50: Some specifics but mostly general
- 51-70: Decent specifics, missing some details
- 71-90: Concrete examples with good detail
- 91-100: Highly specific with metrics/numbers

STRICT RULES:
- Under 30 words: Max 40% for all scores, structure_quality="poor"
- No specific examples mentioned: has_specific_examples=false, max 50% specificity
- No numbers/metrics: uses_metrics=false, max 60% specificity
- Generic statements: Max 50% overall

Respond with ONLY valid JSON:
{
  "articulation_score": 0-100,
  "specificity_score": 0-100,
  "professionalism_score": 0-100,
  "structure_quality": "poor|fair|good|excellent",
  "uses_metrics": true/false,
  "has_specific_examples": true/false,
  "overall_communication_score": 0-100,
  "feedback": "brief constructive feedback"
}"""

        prompt = f"""Response ({word_count} words):

{response}

Evaluate communication STRICTLY - most responses are average (40-60%):"""

        llm_response = await self.generate(prompt, system_prompt, use_cache=False)

        try:
            import json

            text = llm_response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            elif text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

            result = json.loads(text)
            return result
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse communication analysis JSON: {e}")
            return {
                "articulation_score": 50,
                "specificity_score": 50,
                "professionalism_score": 50,
                "structure_quality": "fair",
                "uses_metrics": False,
                "has_specific_examples": False,
                "overall_communication_score": 50,
                "feedback": "Unable to fully analyze communication.",
            }

    async def analyze_problem_solving(
        self,
        question: str,
        response: str,
    ) -> dict:
        """
        Analyze problem-solving approach demonstrated in a response.

        Args:
            question: The interview question
            response: Candidate's response

        Returns:
            Problem-solving analysis with scores
        """
        word_count = len(response.split())

        system_prompt = """You are a STRICT evaluator of problem-solving ability.
Most interview responses show weak problem-solving - be critical.

SCORING CRITERIA (0-100):
Logical Flow:
- 0-30: No logical structure, jumps between unrelated points
- 31-50: Some structure but gaps in reasoning
- 51-70: Reasonable flow with minor gaps
- 71-90: Clear logical progression
- 91-100: Impeccable logical reasoning (rare)

Structured Thinking:
- 0-30: No evidence of systematic approach
- 31-50: Some structure but incomplete
- 51-70: Decent structure, could be clearer
- 71-90: Well-organized breakdown of problem
- 91-100: Exceptional frameworks used (rare)

STRICT RULES:
- Under 40 words: Max 40% for problem_solving_score
- No mention of specific steps taken: Max 50%
- No discussion of alternatives: considers_alternatives=false
- No evidence of data/analysis: shows_analytical_approach=false
- Generic descriptions: Max 50% overall

Respond with ONLY valid JSON:
{
  "logical_flow_score": 0-100,
  "structured_thinking_score": 0-100,
  "considers_alternatives": true/false,
  "shows_analytical_approach": true/false,
  "demonstrates_creativity": true/false,
  "problem_solving_score": 0-100,
  "feedback": "brief feedback on problem-solving approach"
}"""

        prompt = f"""Question: {question}

Response ({word_count} words): {response}

Evaluate problem-solving STRICTLY - average responses score 40-60%:"""

        llm_response = await self.generate(prompt, system_prompt, use_cache=False)

        try:
            import json

            text = llm_response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            elif text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

            result = json.loads(text)
            return result
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse problem-solving analysis JSON: {e}")
            return {
                "logical_flow_score": 50,
                "structured_thinking_score": 50,
                "considers_alternatives": False,
                "shows_analytical_approach": False,
                "demonstrates_creativity": False,
                "problem_solving_score": 50,
                "feedback": "Unable to fully analyze problem-solving approach.",
            }

    async def analyze_leadership(
        self,
        response: str,
    ) -> dict:
        """
        Analyze leadership indicators in a response.

        Args:
            response: Candidate's response

        Returns:
            Leadership analysis with indicators
        """
        word_count = len(response.split())

        system_prompt = """You are a STRICT evaluator of leadership potential.
Most candidates do NOT demonstrate leadership - be very critical.

LEADERSHIP INDICATORS - only mark true if EXPLICITLY demonstrated:
- initiative_shown: Must describe proactively starting/proposing something
- decision_making_examples: Must describe a specific decision THEY made
- influence_examples: Must describe convincing or guiding others
- ownership_demonstrated: Must show personal accountability for outcomes
- strategic_thinking: Must show long-term or big-picture thinking

SCORING (0-100):
- 0-20: No leadership indicators at all
- 21-40: Vague hints but no concrete examples
- 41-60: 1-2 weak indicators present
- 61-80: 2-3 clear indicators with examples
- 81-100: Strong leadership narrative with multiple concrete examples (rare)

STRICT RULES:
- Under 40 words: Max 30% leadership_score
- "We" statements without personal contribution: Max 40%
- No specific examples of leading: Max 40%
- Generic team mentions: All indicators false

Respond with ONLY valid JSON:
{
  "initiative_shown": true/false,
  "decision_making_examples": true/false,
  "influence_examples": true/false,
  "ownership_demonstrated": true/false,
  "strategic_thinking": true/false,
  "leadership_score": 0-100,
  "feedback": "brief feedback on leadership indicators"
}"""

        prompt = f"""Response ({word_count} words): {response}

Evaluate leadership STRICTLY - most responses score 20-40%:"""

        llm_response = await self.generate(prompt, system_prompt, use_cache=False)

        try:
            import json

            text = llm_response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            elif text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

            result = json.loads(text)
            return result
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse leadership analysis JSON: {e}")
            return {
                "initiative_shown": False,
                "decision_making_examples": False,
                "influence_examples": False,
                "ownership_demonstrated": False,
                "strategic_thinking": False,
                "leadership_score": 40,
                "feedback": "Unable to fully analyze leadership indicators.",
            }

    async def generate_executive_summary(
        self,
        overall_score: int,
        subscores: dict[str, int],
        top_strength: str,
        top_improvement: str,
        benchmark_comparison: str,
        job_title: Optional[str] = None,
    ) -> str:
        """
        Generate a brief executive summary of the interview performance.

        Args:
            overall_score: Overall interview score (0-100)
            subscores: Dictionary of category scores
            top_strength: The candidate's top strength
            top_improvement: The top area for improvement
            benchmark_comparison: "above", "at", or "below" average
            job_title: Optional job title for context

        Returns:
            Brief executive summary string (max ~200 words)
        """
        system_prompt = """You are an expert career coach writing a brief executive summary of an interview performance.
Write a concise, professional summary (2-3 sentences) that:
- Acknowledges the overall performance level
- Highlights the key strength
- Notes the priority improvement area
- Provides an encouraging but realistic tone

Keep it under 100 words. Do not use bullet points or lists."""

        role_context = f" for the {job_title} position" if job_title else ""

        prompt = f"""Interview Performance Summary{role_context}:
- Overall Score: {overall_score}%
- Clarity: {subscores.get('clarity', 70)}%
- Domain Expertise: {subscores.get('domain_expertise', subscores.get('technical_accuracy', 70))}%
- Confidence: {subscores.get('confidence', 70)}%
- Relevance: {subscores.get('relevance', 70)}%
- Communication: {subscores.get('communication', 70)}%
- Problem Solving: {subscores.get('problem_solving', 70)}%
- Benchmark Comparison: {benchmark_comparison} industry average

Top Strength: {top_strength}
Priority Improvement: {top_improvement}

Write a brief executive summary:"""

        try:
            response = await self.generate(prompt, system_prompt, use_cache=False)
            return response.text.strip()[:1000]  # Limit to 1000 chars
        except Exception as e:
            logger.warning(f"Failed to generate executive summary: {e}")
            grade = (
                "A"
                if overall_score >= 90
                else (
                    "B"
                    if overall_score >= 80
                    else (
                        "C"
                        if overall_score >= 70
                        else "D" if overall_score >= 60 else "F"
                    )
                )
            )
            return f"Interview performance: {grade} ({overall_score}%). Key strength: {top_strength}. Focus area: {top_improvement}."

    def _fallback_response(self, prompt: str) -> LLMResponse:
        """Generate fallback response when LLM is unavailable."""
        fallback_questions = [
            "Tell me about a time when you had to solve a difficult problem.",
            "What is your greatest professional achievement?",
            "How do you handle feedback and criticism?",
            "Describe your approach to learning new skills in your field.",
            "What motivates you in your work?",
        ]

        idx = int(hashlib.md5(prompt.encode()).hexdigest(), 16) % len(
            fallback_questions
        )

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

    async def analyze_enhanced_metrics(
        self,
        question: str,
        response: str,
        word_count: int,
        grading_scale: str = "normal",
    ) -> dict:
        """
        Perform unified analysis of STAR, Communication, Problem Solving, and Leadership.

        Combines 4 separate LLM calls into 1 to improve performance.
        """
        strictness_guidelines = self._get_strictness_prompt(grading_scale)

        system_prompt = f"""{strictness_guidelines}
Perform a comprehensive analysis of the candidate's response across 4 dimensions:
1. STAR Method (Situation, Task, Action, Result)
2. Communication Quality
3. Problem Solving Skills
4. Leadership Signals

SCORING GUIDELINES:
- 0-40: Poor/Missing
- 41-60: Average/Fair
- 61-80: Good
- 81-100: Excellent/Exceptional

Respond with ONLY a valid JSON object matching this structure:
{{
  "star_analysis": {{
    "situation": {{"present": bool, "score": int, "feedback": "string"}},
    "task": {{"present": bool, "score": int, "feedback": "string"}},
    "action": {{"present": bool, "score": int, "feedback": "string"}},
    "result": {{"present": bool, "score": int, "feedback": "string"}},
    "overall_star_score": int,
    "improvement_suggestion": "string"
  }},
  "communication": {{
    "articulation_score": int,
    "specificity_score": int,
    "structure_quality": "string",
    "uses_metrics": bool,
    "has_specific_examples": bool,
    "overall_communication_score": int
  }},
  "problem_solving": {{
    "problem_solving_score": int,
    "feedback": "string"
  }},
  "leadership": {{
    "leadership_score": int,
    "feedback": "string"
  }}
}}"""
        prompt = f"""Question: {question}
Response ({word_count} words): {response}

Analyze this response strictly across all dimensions."""

        llm_response = await self.generate(prompt, system_prompt, use_cache=False)

        try:
            import json

            text = llm_response.text.strip()
            if text.startswith("```json"):
                text = text[7:]
            elif text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

            return json.loads(text)
        except Exception:
            # Return safe default structure with minimal scores
            return {
                "star_analysis": {"overall_star_score": 0},
                "communication": {"overall_communication_score": 50},
                "problem_solving": {"problem_solving_score": 50},
                "leadership": {"leadership_score": 40},
            }


# Global instance
llm = LLMService()
