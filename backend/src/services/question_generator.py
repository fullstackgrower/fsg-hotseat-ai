"""Question Generator service for creating JD-tailored interview questions."""

import json
import random
import re
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum

from src.ai.llm import LLMService
from src.services.jd_analyzer import JDAnalysisResult, SkillMatchAnalysis
from src.services.resume_parser import ResumeData


def _robust_json_parse(text: str) -> Optional[dict]:
    """
    Robustly parse JSON from LLM output, handling common issues.

    Handles:
    - Markdown code blocks
    - Trailing commas
    - Unterminated strings
    - Incomplete JSON
    - Control characters
    """
    if not text:
        return None

    # Strip markdown code blocks
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    # Find JSON object
    start = text.find('{')
    end = text.rfind('}')

    if start < 0:
        return None

    # If no closing brace, try to complete it
    if end < start:
        text = text[start:] + '}'
        end = len(text) - 1
    else:
        text = text[start:end + 1]

    # Remove trailing commas before } or ]
    text = re.sub(r',\s*([}\]])', r'\1', text)

    # Remove control characters
    text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)

    # Try parsing
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to fix unterminated strings by finding and closing them
    # Look for patterns like "key": "value without closing quote
    try:
        # Simple fix: add closing quotes and braces
        fixed = text.rstrip()
        # Count quotes to see if we need to close one
        quote_count = fixed.count('"') - fixed.count('\\"')
        if quote_count % 2 == 1:
            # Odd number of quotes - add a closing quote
            fixed = fixed + '"'

        # Ensure proper closing braces
        open_braces = fixed.count('{') - fixed.count('}')
        open_brackets = fixed.count('[') - fixed.count(']')

        # Close any open arrays first, then objects
        fixed = fixed + (']' * open_brackets) + ('}' * open_braces)

        # Try parsing the fixed version
        return json.loads(fixed)
    except json.JSONDecodeError:
        pass

    # Last resort: try to extract just the question field
    try:
        # Look for "question": "..." pattern (complete string)
        match = re.search(r'"question"\s*:\s*"([^"]+)"', text)
        if match:
            return {"question": match.group(1)}

        # Try to extract partial/unterminated question string
        # Match "question": " followed by any content until end or next field
        match = re.search(r'"question"\s*:\s*"([^"]*)', text)
        if match and len(match.group(1)) > 10:  # At least 10 chars for a valid question
            question = match.group(1).rstrip('\\').strip()
            # Clean up any trailing braces/brackets that got included
            question = question.rstrip('{}[]').strip()
            if question:
                # Add ? if truncated and doesn't already end with punctuation
                if not question[-1] in '.?!':
                    question += "?"
                return {"question": question}

        # Or with single quotes
        match = re.search(r'"question"\s*:\s*\'([^\']+)\'', text)
        if match:
            return {"question": match.group(1)}
    except Exception:
        pass

    return None


class QuestionType(Enum):
    """Types of interview questions."""
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    SITUATIONAL = "situational"
    EXPERIENCE = "experience"
    CULTURAL_FIT = "cultural_fit"
    PROBLEM_SOLVING = "problem_solving"
    # Skill-match specific types
    DEPTH_VERIFICATION = "depth_verification"   # Verify matched skills
    GAP_ASSESSMENT = "gap_assessment"           # Probe adaptability for gaps
    RESUME_DEEP_DIVE = "resume_deep_dive"       # Explore specific experiences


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
    follow_ups: list[str] = field(default_factory=list)
    evaluation_criteria: list[str] = field(default_factory=list)
    sample_answer_points: list[str] = field(default_factory=list)
    related_skills: list[str] = field(default_factory=list)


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
        skill_analysis: Optional[SkillMatchAnalysis] = None,
        persona_role: str = "Interviewer",
        num_questions: int = 10,
        gap_question_tone: str = "growth",  # "growth" | "situational" | "skip"
        question_distribution: str = "balanced",  # "balanced" | "match_heavy" | "resume_heavy"
    ) -> list[InterviewQuestion]:
        """
        Generate a set of interview questions.

        When skill_analysis is provided, generates targeted questions based on:
        - Matched skills (depth verification)
        - Skill gaps (adaptability assessment)
        - Resume experiences (deep dive)
        """
        questions = []
        seen_questions: set[str] = set()  # Track question text for deduplication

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

        # If we have skill analysis, use enhanced question distribution
        if skill_analysis and (skill_analysis.matched_skills or skill_analysis.gap_skills):
            type_weights = self._get_skill_aware_weights(
                skill_analysis, gap_question_tone, question_distribution
            )
        else:
            # Fall back to persona-based distribution
            type_weights = self._get_type_weights(persona_style)

        # Get topics from JD and resume
        topics = self._extract_topics(jd_analysis, resume_data)

        # Track which skill-specific questions we've generated
        used_deep_dive_topics = set()
        used_gap_topics = set()
        used_experience_stories = set()

        def _normalize_question(q: str) -> str:
            """Normalize question for comparison (lowercase, strip punctuation)."""
            return re.sub(r'[^\w\s]', '', q.lower()).strip()

        def _add_if_unique(q: InterviewQuestion) -> bool:
            """Add question if not a duplicate. Returns True if added."""
            normalized = _normalize_question(q.question)
            if normalized in seen_questions:
                print(f"[QuestionGenerator] Skipping duplicate question: {q.question[:50]}...")
                return False
            seen_questions.add(normalized)
            questions.append(q)
            return True

        # Generate questions for each type
        # Allow extra attempts to handle duplicates
        max_attempts = num_questions * 3
        attempts = 0

        while len(questions) < num_questions and attempts < max_attempts:
            attempts += 1
            q_type = self._weighted_choice(type_weights)
            difficulty = self._weighted_choice(difficulty_weights)

            question: Optional[InterviewQuestion] = None

            # Handle skill-specific question types
            if q_type == "depth_verification" and skill_analysis:
                question = await self._generate_depth_verification_question(
                    skill_analysis, resume_data, jd_analysis,
                    used_deep_dive_topics, QuestionDifficulty(difficulty)
                )
            elif q_type == "gap_assessment" and skill_analysis and gap_question_tone != "skip":
                question = await self._generate_gap_assessment_question(
                    skill_analysis, resume_data, gap_question_tone,
                    used_gap_topics, QuestionDifficulty(difficulty)
                )
            elif q_type == "resume_deep_dive" and skill_analysis:
                question = await self._generate_resume_deep_dive_question(
                    skill_analysis, resume_data, jd_analysis,
                    used_experience_stories, QuestionDifficulty(difficulty)
                )
            else:
                # Standard question generation
                topic = random.choice(topics) if topics else "general"
                question = await self._generate_single_question(
                    question_type=q_type,
                    difficulty=QuestionDifficulty(difficulty),
                    topic=topic,
                    jd_analysis=jd_analysis,
                    resume_data=resume_data,
                )

            if question:
                _add_if_unique(question)

        if len(questions) < num_questions:
            print(f"[QuestionGenerator] Warning: Only generated {len(questions)}/{num_questions} unique questions after {attempts} attempts")

        return questions

    def _get_skill_aware_weights(
        self,
        skill_analysis: SkillMatchAnalysis,
        gap_tone: str,
        distribution: str,
    ) -> dict[str, float]:
        """Get question type weights based on skill analysis and user preferences."""
        # Base distributions by preference
        distributions = {
            "balanced": {
                "depth_verification": 0.25,
                "gap_assessment": 0.15 if gap_tone != "skip" else 0.0,
                "resume_deep_dive": 0.15,
                "technical": 0.15,
                "behavioral": 0.15,
                "situational": 0.10,
                "experience": 0.05,
            },
            "match_heavy": {
                "depth_verification": 0.40,
                "gap_assessment": 0.10 if gap_tone != "skip" else 0.0,
                "resume_deep_dive": 0.10,
                "technical": 0.15,
                "behavioral": 0.10,
                "situational": 0.10,
                "experience": 0.05,
            },
            "resume_heavy": {
                "depth_verification": 0.20,
                "gap_assessment": 0.10 if gap_tone != "skip" else 0.0,
                "resume_deep_dive": 0.30,
                "technical": 0.10,
                "behavioral": 0.15,
                "situational": 0.10,
                "experience": 0.05,
            },
        }

        weights = distributions.get(distribution, distributions["balanced"])

        # Adjust based on actual data availability
        has_matched = bool(skill_analysis.deep_dive_topics)
        has_gaps = bool(skill_analysis.gap_assessment_topics)
        has_experiences = bool(skill_analysis.experience_stories)

        if not has_matched:
            # Redistribute depth_verification to technical
            weights["technical"] += weights.get("depth_verification", 0)
            weights["depth_verification"] = 0

        if not has_gaps or gap_tone == "skip":
            # Redistribute gap_assessment to behavioral
            weights["behavioral"] += weights.get("gap_assessment", 0)
            weights["gap_assessment"] = 0

        if not has_experiences:
            # Redistribute resume_deep_dive to experience
            weights["experience"] += weights.get("resume_deep_dive", 0)
            weights["resume_deep_dive"] = 0

        # Normalize weights to sum to 1
        total = sum(weights.values())
        if total > 0:
            weights = {k: v / total for k, v in weights.items()}

        return weights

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

IMPORTANT GUIDELINES:
- The question should be 1-3 sentences MAX (under 50 words ideal)
- Be direct and specific, not overly elaborate scenarios
- Do NOT ask multiple questions at once
- Do NOT include extensive setup paragraphs or hypothetical details
- Speak naturally as an interviewer would in a real interview

Return JSON:
{{
    "question": "The interview question (1-3 sentences)",
    "follow_ups": ["follow-up question 1", "follow-up question 2"],
    "evaluation_criteria": ["what to look for in a good answer"],
    "sample_answer_points": ["key points a good answer should cover"],
    "related_skills": ["skill1", "skill2"]
}}"""

        try:
            response = await self.llm.generate(prompt)
            if response and response.text:
                data = _robust_json_parse(response.text)
                if data and data.get("question"):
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

    # =========================================================================
    # Skill-Match Specific Question Generation Methods
    # =========================================================================

    async def _generate_depth_verification_question(
        self,
        skill_analysis: SkillMatchAnalysis,
        resume_data: Optional[ResumeData],
        jd_analysis: Optional[JDAnalysisResult],
        used_topics: set,
        difficulty: QuestionDifficulty,
    ) -> Optional[InterviewQuestion]:
        """Generate a question to verify depth of expertise in a matched skill."""
        # Find an unused topic
        available_topics = [t for t in skill_analysis.deep_dive_topics if t not in used_topics]
        if not available_topics:
            return None

        topic = random.choice(available_topics)
        used_topics.add(topic)

        # Find context from resume about this skill
        resume_context = ""
        if resume_data and resume_data.work_experience:
            for exp in resume_data.work_experience:
                if topic.lower() in " ".join(exp.technologies or []).lower():
                    resume_context = f"At {exp.company} as {exp.title}"
                    if exp.achievements:
                        resume_context += f": {exp.achievements[0][:100]}"
                    break

        # Find context from JD about this skill
        jd_context = ""
        if jd_analysis:
            for req in jd_analysis.technical_skills:
                if topic.lower() in [k.lower() for k in req.keywords]:
                    jd_context = req.text[:100]
                    break

        prompt = f"""Generate a challenging interview question to VERIFY DEPTH of expertise in {topic}.

{f'The candidate claims: "{resume_context}"' if resume_context else 'The candidate lists this skill on their resume.'}
{f'The job requires: "{jd_context}"' if jd_context else f'The role requires strong {topic} skills.'}

Create ONE question that:
- Is 1-3 sentences MAX (under 50 words ideal)
- Is specific and technical, not generic
- Would reveal whether they have deep hands-on experience vs surface knowledge
- Is appropriate for a {difficulty.value} difficulty level
- Speaks naturally as an interviewer would in a real conversation

Do NOT create elaborate hypothetical scenarios. Keep it direct.

Return JSON:
{{
    "question": "The interview question (1-3 sentences)",
    "follow_ups": ["follow-up 1", "follow-up 2"],
    "evaluation_criteria": ["what makes a good answer"],
    "sample_answer_points": ["key points expected"],
    "related_skills": ["{topic}"]
}}"""

        try:
            response = await self.llm.generate(prompt)
            if response and response.text:
                data = _robust_json_parse(response.text)
                if data and data.get("question"):
                    return InterviewQuestion(
                        question=data.get("question", f"Tell me about your experience with {topic}."),
                        question_type=QuestionType.DEPTH_VERIFICATION,
                        difficulty=difficulty,
                        topic=topic,
                        follow_ups=data.get("follow_ups", [])[:2],
                        evaluation_criteria=data.get("evaluation_criteria", [])[:3],
                        sample_answer_points=data.get("sample_answer_points", [])[:3],
                        related_skills=data.get("related_skills", [topic]),
                    )
        except Exception as e:
            print(f"Depth verification question generation error: {e}")

        # Fallback
        return InterviewQuestion(
            question=f"You mentioned {topic} on your resume. Can you walk me through a challenging problem you solved using {topic} and the specific approach you took?",
            question_type=QuestionType.DEPTH_VERIFICATION,
            difficulty=difficulty,
            topic=topic,
            follow_ups=["What alternatives did you consider?", "How did you validate your solution?"],
            evaluation_criteria=["Specific technical details", "Problem-solving process", "Results achieved"],
            sample_answer_points=["Clear problem description", "Technical approach", "Outcome"],
            related_skills=[topic],
        )

    async def _generate_gap_assessment_question(
        self,
        skill_analysis: SkillMatchAnalysis,
        resume_data: Optional[ResumeData],
        gap_tone: str,
        used_topics: set,
        difficulty: QuestionDifficulty,
    ) -> Optional[InterviewQuestion]:
        """Generate a question to assess adaptability for a skill gap."""
        # Find an unused gap topic
        available_gaps = [t for t in skill_analysis.gap_assessment_topics if t not in used_topics]
        if not available_gaps:
            return None

        gap_skill = random.choice(available_gaps)
        used_topics.add(gap_skill)

        # Get candidate's existing skills for context
        candidate_skills = skill_analysis.matched_skills[:5] + skill_analysis.extra_skills[:3]

        # Determine tone-specific prompt style
        if gap_tone == "growth":
            tone_instruction = """Frame the question as growth-oriented, asking about:
- How they would approach learning this skill
- What transferable knowledge they have
- Their learning process and methodology
DO NOT make it feel like a "gotcha" or criticism."""
        else:  # situational
            tone_instruction = """Frame the question as situational/hypothetical:
- "If you needed to work with X tomorrow..."
- "Imagine you joined a team using X..."
DO NOT directly ask "Do you know X?" - that's unproductive."""

        prompt = f"""Generate an interview question about a skill GAP.

The job requires: {gap_skill}
The candidate's skills include: {', '.join(candidate_skills[:8])}

{tone_instruction}

Return JSON:
{{
    "question": "The interview question",
    "follow_ups": ["follow-up 1"],
    "evaluation_criteria": ["what shows adaptability"],
    "sample_answer_points": ["good response elements"],
    "related_skills": ["{gap_skill}"]
}}"""

        try:
            response = await self.llm.generate(prompt)
            if response and response.text:
                data = _robust_json_parse(response.text)
                if data and data.get("question"):
                    return InterviewQuestion(
                        question=data.get("question", ""),
                        question_type=QuestionType.GAP_ASSESSMENT,
                        difficulty=difficulty,
                        topic=gap_skill,
                        follow_ups=data.get("follow_ups", [])[:2],
                        evaluation_criteria=data.get("evaluation_criteria", [])[:3],
                        sample_answer_points=data.get("sample_answer_points", [])[:3],
                        related_skills=data.get("related_skills", [gap_skill]),
                    )
        except Exception as e:
            print(f"Gap assessment question generation error: {e}")

        # Fallback based on tone
        if gap_tone == "growth":
            question = f"This role uses {gap_skill}, which I don't see prominently on your resume. Given your experience with {candidate_skills[0] if candidate_skills else 'similar technologies'}, how would you approach getting up to speed with {gap_skill}?"
        else:
            question = f"Imagine you joined our team and needed to work with {gap_skill} on your first project. What would your first steps be, and how would you leverage your existing skills?"

        return InterviewQuestion(
            question=question,
            question_type=QuestionType.GAP_ASSESSMENT,
            difficulty=difficulty,
            topic=gap_skill,
            follow_ups=["What resources would you use?", "How long do you think it would take to be productive?"],
            evaluation_criteria=["Learning approach", "Self-awareness", "Transferable knowledge"],
            sample_answer_points=["Concrete learning plan", "Recognition of similarities", "Realistic timeline"],
            related_skills=[gap_skill],
        )

    async def _generate_resume_deep_dive_question(
        self,
        skill_analysis: SkillMatchAnalysis,
        resume_data: Optional[ResumeData],
        jd_analysis: Optional[JDAnalysisResult],
        used_stories: set,
        difficulty: QuestionDifficulty,
    ) -> Optional[InterviewQuestion]:
        """Generate a question exploring a specific resume experience."""
        # Find an unused experience story
        available_stories = [
            s for i, s in enumerate(skill_analysis.experience_stories)
            if i not in used_stories
        ]
        if not available_stories:
            return None

        story = available_stories[0]
        story_idx = skill_analysis.experience_stories.index(story)
        used_stories.add(story_idx)

        company = story.get("company", "your previous company")
        title = story.get("title", "your role")
        technologies = story.get("technologies", [])[:3]
        achievements = story.get("achievements", [])

        # Build context for the prompt
        tech_context = f"using {', '.join(technologies)}" if technologies else ""
        achievement_hint = achievements[0][:100] if achievements else ""

        prompt = f"""Generate a question to EXPLORE this specific resume experience:

Company: {company}
Role: {title}
{f'Technologies: {", ".join(technologies)}' if technologies else ''}
{f'Achievement mentioned: "{achievement_hint}"' if achievement_hint else ''}

Create ONE question that:
- References their specific experience at {company}
- Invites them to share a detailed story
- Connects to skills relevant for the new role
- Is appropriate for a {difficulty.value} difficulty interview

Return JSON:
{{
    "question": "The interview question",
    "follow_ups": ["follow-up 1", "follow-up 2"],
    "evaluation_criteria": ["what to look for"],
    "sample_answer_points": ["expected elements"],
    "related_skills": {json.dumps(technologies[:3]) if technologies else '["experience"]'}
}}"""

        try:
            response = await self.llm.generate(prompt)
            if response and response.text:
                data = _robust_json_parse(response.text)
                if data and data.get("question"):
                    return InterviewQuestion(
                        question=data.get("question", ""),
                        question_type=QuestionType.RESUME_DEEP_DIVE,
                        difficulty=difficulty,
                        topic=company,
                        follow_ups=data.get("follow_ups", [])[:2],
                        evaluation_criteria=data.get("evaluation_criteria", [])[:3],
                        sample_answer_points=data.get("sample_answer_points", [])[:3],
                        related_skills=data.get("related_skills", technologies[:3] or ["experience"]),
                    )
        except Exception as e:
            print(f"Resume deep dive question generation error: {e}")

        # Fallback
        question = f"I see you worked at {company} as {title}"
        if technologies:
            question += f" {tech_context}"
        question += ". Tell me about the most challenging project you worked on there and what made it challenging?"

        return InterviewQuestion(
            question=question,
            question_type=QuestionType.RESUME_DEEP_DIVE,
            difficulty=difficulty,
            topic=company,
            follow_ups=["What was your specific contribution?", "What did you learn from that experience?"],
            evaluation_criteria=["Specific details", "Problem-solving", "Self-reflection"],
            sample_answer_points=["Clear project description", "Personal contribution", "Outcome and learnings"],
            related_skills=technologies[:3] or ["experience"],
        )
