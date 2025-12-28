"""Question Generator service for creating JD-tailored interview questions."""

import random
from dataclasses import dataclass
from typing import Optional
from enum import Enum

from src.ai.llm import LLMService
from src.services.jd_analyzer import JDAnalysisResult
from src.services.resume_parser import ResumeData


class QuestionType(Enum):
    """Types of interview questions."""
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    SITUATIONAL = "situational"
    EXPERIENCE = "experience"
    CULTURAL_FIT = "cultural_fit"
    PROBLEM_SOLVING = "problem_solving"


class QuestionDifficulty(Enum):
    """Question difficulty levels."""
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


@dataclass
class InterviewQuestion:
    """A generated interview question."""
    question: str
    question_type: QuestionType
    difficulty: QuestionDifficulty
    topic: str
    follow_ups: list[str]
    evaluation_criteria: list[str]
    sample_answer_points: list[str]
    related_skills: list[str]


class QuestionGenerator:
    """
    Service for generating tailored interview questions.

    Creates questions based on job description analysis and candidate profile.
    """

    # Template questions by type
    BEHAVIORAL_TEMPLATES = [
        "Tell me about a time when you {scenario}. What was the outcome?",
        "Describe a situation where you had to {scenario}. How did you handle it?",
        "Give me an example of when you {scenario}.",
        "Can you share an experience where you {scenario}?",
    ]

    TECHNICAL_TEMPLATES = [
        "How would you implement {concept} in a production system?",
        "Explain the difference between {concept_a} and {concept_b}.",
        "What are the best practices for {concept}?",
        "Walk me through how you would troubleshoot {scenario}.",
        "How do you approach {concept} in your projects?",
    ]

    SITUATIONAL_TEMPLATES = [
        "If you were faced with {scenario}, how would you approach it?",
        "Imagine you're working on a project and {scenario}. What would you do?",
        "How would you handle a situation where {scenario}?",
    ]

    # Common scenarios by skill type
    BEHAVIORAL_SCENARIOS = {
        "leadership": [
            "led a team through a difficult project",
            "had to motivate team members who were struggling",
            "made an unpopular decision that turned out to be right",
        ],
        "communication": [
            "had to explain a complex technical concept to a non-technical audience",
            "dealt with a miscommunication that affected a project",
            "had to give critical feedback to a colleague",
        ],
        "problem_solving": [
            "solved a particularly challenging technical problem",
            "had to find a creative solution with limited resources",
            "debugged an issue that others couldn't figure out",
        ],
        "teamwork": [
            "worked with a difficult team member",
            "had to collaborate across different teams or departments",
            "helped a struggling teammate succeed",
        ],
        "adaptability": [
            "had to quickly learn a new technology or framework",
            "dealt with changing requirements mid-project",
            "worked on something completely outside your comfort zone",
        ],
    }

    def __init__(self, llm: Optional[LLMService] = None):
        self.llm = llm or LLMService()

    async def generate_single_question(
        self,
        jd_analysis: Optional[JDAnalysisResult] = None,
        resume_data: Optional[ResumeData] = None,
        persona_role: str = "Interviewer",
    ) -> Optional[InterviewQuestion]:
        """Generate a single interview question (public API for progress tracking)."""
        # Determine style from role
        role_lower = persona_role.lower()
        if any(word in role_lower for word in ["hr", "people", "culture", "talent"]):
            persona_style = "friendly"
        elif any(word in role_lower for word in ["engineer", "technical", "developer", "architect"]):
            persona_style = "technical"
        elif any(word in role_lower for word in ["director", "vp", "cto", "ceo", "senior"]):
            persona_style = "challenging"
        else:
            persona_style = "balanced"

        # Standard medium difficulty for all
        difficulty_weights = {"easy": 0.3, "medium": 0.5, "hard": 0.2}
        type_weights = self._get_type_weights(persona_style)
        topics = self._extract_topics(jd_analysis, resume_data)

        q_type = self._weighted_choice(type_weights)
        difficulty = self._weighted_choice(difficulty_weights)
        topic = random.choice(topics) if topics else "general"

        return await self._generate_single_question(
            question_type=q_type,
            difficulty=QuestionDifficulty(difficulty),
            topic=topic,
            jd_analysis=jd_analysis,
            resume_data=resume_data,
        )

    async def generate_questions(
        self,
        jd_analysis: Optional[JDAnalysisResult] = None,
        resume_data: Optional[ResumeData] = None,
        persona_role: str = "Interviewer",
        num_questions: int = 10,
    ) -> list[InterviewQuestion]:
        """Generate a set of interview questions."""
        questions = []

        # Determine style from role
        role_lower = persona_role.lower()
        if any(word in role_lower for word in ["hr", "people", "culture", "talent"]):
            persona_style = "friendly"
        elif any(word in role_lower for word in ["engineer", "technical", "developer", "architect"]):
            persona_style = "technical"
        elif any(word in role_lower for word in ["director", "vp", "cto", "ceo", "senior"]):
            persona_style = "challenging"
        else:
            persona_style = "balanced"

        # Standard medium difficulty for all
        difficulty_weights = {"easy": 0.3, "medium": 0.5, "hard": 0.2}

        # Determine question type distribution based on persona style
        type_weights = self._get_type_weights(persona_style)

        # Get topics from JD and resume
        topics = self._extract_topics(jd_analysis, resume_data)

        # Generate questions for each type
        for _ in range(num_questions):
            q_type = self._weighted_choice(type_weights)
            difficulty = self._weighted_choice(difficulty_weights)
            topic = random.choice(topics) if topics else "general"

            question = await self._generate_single_question(
                question_type=q_type,
                difficulty=QuestionDifficulty(difficulty),
                topic=topic,
                jd_analysis=jd_analysis,
                resume_data=resume_data,
            )
            questions.append(question)

        return questions

    def _get_type_weights(self, persona_style: str) -> dict[str, float]:
        """Get question type weights based on persona style."""
        styles = {
            "friendly": {
                "behavioral": 0.35,
                "experience": 0.25,
                "cultural_fit": 0.20,
                "technical": 0.15,
                "problem_solving": 0.05,
            },
            "balanced": {
                "technical": 0.30,
                "behavioral": 0.25,
                "experience": 0.20,
                "situational": 0.15,
                "cultural_fit": 0.10,
            },
            "challenging": {
                "technical": 0.40,
                "problem_solving": 0.25,
                "situational": 0.20,
                "behavioral": 0.10,
                "experience": 0.05,
            },
            "technical": {
                "technical": 0.50,
                "problem_solving": 0.30,
                "experience": 0.10,
                "situational": 0.10,
            },
        }
        return styles.get(persona_style, styles["balanced"])

    def _weighted_choice(self, weights: dict) -> str:
        """Make a weighted random choice."""
        items = list(weights.keys())
        probs = list(weights.values())
        return random.choices(items, weights=probs, k=1)[0]

    def _extract_topics(
        self,
        jd_analysis: Optional[JDAnalysisResult],
        resume_data: Optional[ResumeData],
    ) -> list[str]:
        """Extract topics from JD and resume."""
        topics = ["general skills", "career goals", "work style"]

        if jd_analysis:
            topics.extend(jd_analysis.key_technologies[:5])
            topics.extend(jd_analysis.interview_focus_areas[:3])

        if resume_data:
            topics.extend(resume_data.technical_skills[:5])

        return list(set(topics))

    async def _generate_single_question(
        self,
        question_type: str,
        difficulty: QuestionDifficulty,
        topic: str,
        jd_analysis: Optional[JDAnalysisResult],
        resume_data: Optional[ResumeData],
    ) -> InterviewQuestion:
        """Generate a single interview question."""
        q_type = QuestionType(question_type) if question_type in [e.value for e in QuestionType] else QuestionType.BEHAVIORAL

        # Try LLM generation first
        llm_question = await self._llm_generate_question(
            q_type, difficulty, topic, jd_analysis, resume_data
        )

        if llm_question:
            return llm_question

        # Fallback to template-based generation
        return self._template_generate_question(q_type, difficulty, topic)

    async def _llm_generate_question(
        self,
        question_type: QuestionType,
        difficulty: QuestionDifficulty,
        topic: str,
        jd_analysis: Optional[JDAnalysisResult],
        resume_data: Optional[ResumeData],
    ) -> Optional[InterviewQuestion]:
        """Generate a question using LLM."""
        context = []
        if jd_analysis and jd_analysis.job_title:
            context.append(f"Role: {jd_analysis.job_title}")
        if jd_analysis and jd_analysis.key_technologies:
            context.append(f"Technologies: {', '.join(jd_analysis.key_technologies[:5])}")
        if resume_data and resume_data.technical_skills:
            context.append(f"Candidate skills: {', '.join(resume_data.technical_skills[:5])}")

        context_str = "\n".join(context) if context else "General software engineering role"

        prompt = f"""Generate a {difficulty.value} difficulty {question_type.value} interview question about {topic}.

Context:
{context_str}

Return JSON:
{{
    "question": "The interview question",
    "follow_ups": ["follow-up question 1", "follow-up question 2"],
    "evaluation_criteria": ["what to look for in a good answer"],
    "sample_answer_points": ["key points a good answer should cover"],
    "related_skills": ["skill1", "skill2"]
}}"""

        try:
            response = await self.llm.generate(prompt)
            if response and response.text:
                import json
                import re
                text = response.text
                start = text.find('{')
                end = text.rfind('}') + 1
                if start >= 0 and end > start:
                    json_text = text[start:end]
                    # Try to clean up common JSON issues from LLM output
                    # Remove trailing commas before } or ]
                    json_text = re.sub(r',\s*([}\]])', r'\1', json_text)
                    # Fix unescaped quotes in strings (simple heuristic)
                    try:
                        data = json.loads(json_text)
                    except json.JSONDecodeError:
                        # Try more aggressive cleanup
                        # Remove control characters
                        json_text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', json_text)
                        data = json.loads(json_text)

                    return InterviewQuestion(
                        question=data.get("question", ""),
                        question_type=question_type,
                        difficulty=difficulty,
                        topic=topic,
                        follow_ups=data.get("follow_ups", []),
                        evaluation_criteria=data.get("evaluation_criteria", []),
                        sample_answer_points=data.get("sample_answer_points", []),
                        related_skills=data.get("related_skills", []),
                    )
        except Exception as e:
            print(f"LLM question generation error: {e}")
            # Fall back to template-based generation
            print(f"Falling back to template-based question for topic: {topic}")
            return self._template_generate_question(question_type, difficulty, topic)

        return self._template_generate_question(question_type, difficulty, topic)

    def _template_generate_question(
        self,
        question_type: QuestionType,
        difficulty: QuestionDifficulty,
        topic: str,
    ) -> InterviewQuestion:
        """Generate a question using templates."""
        if question_type == QuestionType.BEHAVIORAL:
            template = random.choice(self.BEHAVIORAL_TEMPLATES)
            scenario_category = random.choice(list(self.BEHAVIORAL_SCENARIOS.keys()))
            scenario = random.choice(self.BEHAVIORAL_SCENARIOS[scenario_category])
            question = template.format(scenario=scenario)
        elif question_type == QuestionType.TECHNICAL:
            template = random.choice(self.TECHNICAL_TEMPLATES)
            question = template.format(concept=topic, concept_a=topic, concept_b=f"alternative to {topic}", scenario=f"issues with {topic}")
        elif question_type == QuestionType.SITUATIONAL:
            template = random.choice(self.SITUATIONAL_TEMPLATES)
            question = template.format(scenario=f"you need to quickly implement {topic}")
        else:
            question = f"Tell me about your experience with {topic}."

        return InterviewQuestion(
            question=question,
            question_type=question_type,
            difficulty=difficulty,
            topic=topic,
            follow_ups=[
                "Can you elaborate on that?",
                "What would you do differently next time?",
            ],
            evaluation_criteria=[
                "Clear and structured response",
                "Relevant examples",
                "Self-awareness and learning",
            ],
            sample_answer_points=[
                "Specific situation or example",
                "Actions taken",
                "Results achieved",
            ],
            related_skills=[topic],
        )

    async def generate_follow_up(
        self,
        original_question: str,
        candidate_answer: str,
        depth: str = "moderate",
    ) -> str:
        """Generate a follow-up question based on the candidate's answer."""
        prompt = f"""Based on this interview exchange, generate a {depth} follow-up question.

Original question: {original_question}
Candidate's answer: {candidate_answer[:500]}

Generate a follow-up question that:
- Digs deeper into an interesting point they made
- Or clarifies something that was unclear
- Or challenges an assumption in their answer

Return only the follow-up question, no explanation."""

        try:
            response = await self.llm.generate(prompt)
            if response and response.text:
                return response.text.strip()
        except Exception:
            pass

        # Fallback follow-ups
        fallbacks = [
            "Can you tell me more about that?",
            "What challenges did you face?",
            "How did you measure success?",
            "What would you do differently?",
        ]
        return random.choice(fallbacks)

    def create_question_set(
        self,
        questions: list[InterviewQuestion],
        duration_minutes: int = 30,
    ) -> list[InterviewQuestion]:
        """Create an ordered question set for a session.

        Reorders questions for variety but preserves ALL questions passed in.
        The caller is responsible for generating the right number of questions.
        """
        if not questions:
            return []

        # Group by type
        by_type: dict[QuestionType, list[InterviewQuestion]] = {}
        for q in questions:
            by_type.setdefault(q.question_type, []).append(q)

        # Desired order: start with easier types, progress to harder
        type_order = [
            QuestionType.BEHAVIORAL,  # Start with behavioral (easier)
            QuestionType.EXPERIENCE,
            QuestionType.TECHNICAL,
            QuestionType.SITUATIONAL,
            QuestionType.PROBLEM_SOLVING,
        ]

        # Build ordered list by cycling through types
        ordered = []
        num_questions = len(questions)
        idx = 0
        max_iterations = num_questions * len(type_order)  # Safety limit

        while len(ordered) < num_questions and idx < max_iterations:
            q_type = type_order[idx % len(type_order)]
            if by_type.get(q_type):
                ordered.append(by_type[q_type].pop(0))
            idx += 1

        # Add any remaining questions (in case some types weren't in type_order)
        for remaining in by_type.values():
            ordered.extend(remaining)

        return ordered
