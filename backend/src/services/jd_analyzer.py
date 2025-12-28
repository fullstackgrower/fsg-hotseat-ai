"""Job Description Analyzer service for parsing and extracting requirements."""

import re
from dataclasses import dataclass, field
from typing import Optional
from uuid import uuid4

from src.ai.llm import LLMService


@dataclass
class ExtractedRequirement:
    """A single extracted requirement from a job description."""
    category: str  # technical, soft_skill, experience, education
    text: str
    importance: str  # required, preferred, nice_to_have
    keywords: list[str] = field(default_factory=list)


@dataclass
class JDAnalysisResult:
    """Complete analysis of a job description."""
    id: str
    raw_text: str
    job_title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    experience_years: Optional[str] = None

    # Extracted requirements
    technical_skills: list[ExtractedRequirement] = field(default_factory=list)
    soft_skills: list[ExtractedRequirement] = field(default_factory=list)
    experience_requirements: list[ExtractedRequirement] = field(default_factory=list)
    education_requirements: list[ExtractedRequirement] = field(default_factory=list)

    # Computed fields
    key_technologies: list[str] = field(default_factory=list)
    interview_focus_areas: list[str] = field(default_factory=list)
    suggested_questions: list[str] = field(default_factory=list)

    def all_requirements(self) -> list[ExtractedRequirement]:
        """Get all requirements as a flat list."""
        return (
            self.technical_skills +
            self.soft_skills +
            self.experience_requirements +
            self.education_requirements
        )

    def required_skills(self) -> list[str]:
        """Get list of required skill keywords."""
        skills = []
        for req in self.all_requirements():
            if req.importance == "required":
                skills.extend(req.keywords)
        return list(set(skills))


class JDAnalyzer:
    """
    Service for analyzing job descriptions.

    Extracts requirements, skills, and generates interview focus areas.
    """

    # Common tech keywords for pattern matching
    TECH_KEYWORDS = {
        "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
        "react", "angular", "vue", "node", "django", "flask", "fastapi", "spring",
        "aws", "azure", "gcp", "docker", "kubernetes", "terraform",
        "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
        "git", "ci/cd", "jenkins", "github actions", "gitlab",
        "rest", "graphql", "grpc", "microservices", "api",
        "machine learning", "ml", "ai", "deep learning", "nlp",
        "agile", "scrum", "kanban", "jira",
    }

    SOFT_SKILL_KEYWORDS = {
        "communication", "leadership", "teamwork", "problem-solving",
        "analytical", "creative", "adaptable", "self-motivated",
        "attention to detail", "time management", "collaboration",
        "mentoring", "presentation", "negotiation",
    }

    def __init__(self, llm: Optional[LLMService] = None):
        self.llm = llm or LLMService()

    async def analyze(self, job_description: str) -> JDAnalysisResult:
        """Analyze a job description and extract structured information."""
        result = JDAnalysisResult(
            id=str(uuid4()),
            raw_text=job_description,
        )

        # Extract basic info using patterns
        result.job_title = self._extract_job_title(job_description)
        result.company = self._extract_company(job_description)
        result.experience_years = self._extract_experience_years(job_description)

        # Extract requirements using pattern matching
        result.technical_skills = self._extract_technical_requirements(job_description)
        result.soft_skills = self._extract_soft_skill_requirements(job_description)
        result.experience_requirements = self._extract_experience_requirements(job_description)
        result.education_requirements = self._extract_education_requirements(job_description)

        # Extract key technologies
        result.key_technologies = self._extract_technologies(job_description)

        # Use LLM for deeper analysis if available
        llm_analysis = await self._llm_analyze(job_description)
        if llm_analysis:
            result.interview_focus_areas = llm_analysis.get("focus_areas", [])
            result.suggested_questions = llm_analysis.get("suggested_questions", [])

            # Merge LLM-extracted requirements
            for req in llm_analysis.get("additional_requirements", []):
                if req.get("category") == "technical":
                    result.technical_skills.append(ExtractedRequirement(
                        category="technical",
                        text=req.get("text", ""),
                        importance=req.get("importance", "preferred"),
                        keywords=req.get("keywords", []),
                    ))

        return result

    def _extract_job_title(self, text: str) -> Optional[str]:
        """Extract job title from the description."""
        # Look for common patterns
        patterns = [
            r"(?:job title|position|role):\s*(.+?)(?:\n|$)",
            r"^(.+?(?:engineer|developer|manager|analyst|designer|architect|lead|senior|junior).+?)(?:\n|$)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                return match.group(1).strip()

        # Return first line if it looks like a title
        first_line = text.split('\n')[0].strip()
        if len(first_line) < 100 and not first_line.endswith('.'):
            return first_line

        return None

    def _extract_company(self, text: str) -> Optional[str]:
        """Extract company name from the description."""
        patterns = [
            r"(?:company|organization|employer):\s*(.+?)(?:\n|$)",
            r"(?:at|join)\s+([A-Z][A-Za-z0-9\s&]+?)(?:\s+as|\s+is|\.|,|\n)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        return None

    def _extract_experience_years(self, text: str) -> Optional[str]:
        """Extract years of experience requirement."""
        patterns = [
            r"(\d+)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)",
            r"(?:experience|exp):\s*(\d+)\+?\s*(?:years?|yrs?)",
            r"(\d+)\s*-\s*(\d+)\s*(?:years?|yrs?)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if len(match.groups()) == 2:
                    return f"{match.group(1)}-{match.group(2)} years"
                return f"{match.group(1)}+ years"

        return None

    def _extract_technical_requirements(self, text: str) -> list[ExtractedRequirement]:
        """Extract technical skill requirements."""
        requirements = []
        text_lower = text.lower()

        # Find all tech keywords mentioned
        for keyword in self.TECH_KEYWORDS:
            if keyword in text_lower:
                # Determine importance based on context
                importance = "preferred"
                context_patterns = [
                    (r"required.*" + re.escape(keyword), "required"),
                    (r"must\s+have.*" + re.escape(keyword), "required"),
                    (r"essential.*" + re.escape(keyword), "required"),
                    (r"nice\s+to\s+have.*" + re.escape(keyword), "nice_to_have"),
                    (r"bonus.*" + re.escape(keyword), "nice_to_have"),
                ]

                for pattern, imp in context_patterns:
                    if re.search(pattern, text_lower):
                        importance = imp
                        break

                requirements.append(ExtractedRequirement(
                    category="technical",
                    text=f"Experience with {keyword}",
                    importance=importance,
                    keywords=[keyword],
                ))

        return requirements

    def _extract_soft_skill_requirements(self, text: str) -> list[ExtractedRequirement]:
        """Extract soft skill requirements."""
        requirements = []
        text_lower = text.lower()

        for keyword in self.SOFT_SKILL_KEYWORDS:
            if keyword in text_lower:
                requirements.append(ExtractedRequirement(
                    category="soft_skill",
                    text=f"Strong {keyword} skills",
                    importance="preferred",
                    keywords=[keyword],
                ))

        return requirements

    def _extract_experience_requirements(self, text: str) -> list[ExtractedRequirement]:
        """Extract experience-related requirements."""
        requirements = []

        # Look for experience patterns
        patterns = [
            r"experience\s+(?:with|in)\s+([^.]+)",
            r"proven\s+track\s+record\s+(?:of|in)\s+([^.]+)",
            r"background\s+in\s+([^.]+)",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches[:5]:  # Limit to 5 matches
                requirements.append(ExtractedRequirement(
                    category="experience",
                    text=match.strip(),
                    importance="preferred",
                    keywords=self._extract_keywords(match),
                ))

        return requirements

    def _extract_education_requirements(self, text: str) -> list[ExtractedRequirement]:
        """Extract education requirements."""
        requirements = []

        patterns = [
            r"(bachelor'?s?|master'?s?|ph\.?d\.?|degree)\s+(?:in\s+)?([^.]+)",
            r"(bs|ba|ms|ma|mba|phd)\s+(?:in\s+)?([^.]+)",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches[:3]:
                degree, field = match
                requirements.append(ExtractedRequirement(
                    category="education",
                    text=f"{degree} in {field}".strip(),
                    importance="preferred",
                    keywords=[degree.lower(), field.lower().strip()],
                ))

        return requirements

    def _extract_technologies(self, text: str) -> list[str]:
        """Extract key technology keywords."""
        text_lower = text.lower()
        found = []

        for keyword in self.TECH_KEYWORDS:
            if keyword in text_lower:
                found.append(keyword)

        return found[:15]  # Return top 15

    def _extract_keywords(self, text: str) -> list[str]:
        """Extract keywords from a text snippet."""
        # Remove common words and extract meaningful terms
        stop_words = {"the", "a", "an", "and", "or", "in", "on", "at", "to", "for", "of", "with"}
        words = re.findall(r'\b[a-z]+\b', text.lower())
        return [w for w in words if w not in stop_words and len(w) > 2][:5]

    async def _llm_analyze(self, text: str) -> Optional[dict]:
        """Use LLM for deeper analysis."""
        prompt = f"""Analyze this job description and extract:
1. Key interview focus areas (3-5 topics that would likely be covered in an interview)
2. Suggested interview questions (3-5 specific questions based on the requirements)
3. Any additional technical requirements not obvious from keyword matching

Job Description:
{text[:2000]}

Respond in JSON format:
{{
    "focus_areas": ["area1", "area2", ...],
    "suggested_questions": ["question1", "question2", ...],
    "additional_requirements": [
        {{"category": "technical", "text": "...", "importance": "required/preferred", "keywords": [...]}}
    ]
}}"""

        try:
            response = await self.llm.generate(prompt)
            if response and response.text:
                # Parse JSON from response
                import json
                import re
                # Find JSON in response
                text = response.text
                start = text.find('{')
                end = text.rfind('}') + 1
                if start >= 0 and end > start:
                    json_text = text[start:end]
                    # Clean up common JSON issues from LLM output
                    json_text = re.sub(r',\s*([}\]])', r'\1', json_text)
                    try:
                        return json.loads(json_text)
                    except json.JSONDecodeError:
                        # Try removing control characters
                        json_text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', json_text)
                        return json.loads(json_text)
        except Exception as e:
            print(f"LLM analysis error: {e}")

        return None

    def compare_with_resume(
        self,
        jd_analysis: JDAnalysisResult,
        resume_skills: list[str],
    ) -> dict:
        """Compare job requirements with resume skills."""
        jd_skills = set(jd_analysis.required_skills())
        resume_skills_set = set(s.lower() for s in resume_skills)

        matched = jd_skills & resume_skills_set
        missing = jd_skills - resume_skills_set
        extra = resume_skills_set - jd_skills

        match_percentage = (
            len(matched) / len(jd_skills) * 100 if jd_skills else 100
        )

        return {
            "match_percentage": round(match_percentage, 1),
            "matched_skills": list(matched),
            "missing_skills": list(missing),
            "additional_skills": list(extra),
            "recommendation": self._get_match_recommendation(match_percentage),
        }

    def _get_match_recommendation(self, percentage: float) -> str:
        """Get recommendation based on match percentage."""
        if percentage >= 80:
            return "Strong match. Focus on demonstrating depth in matched skills."
        elif percentage >= 60:
            return "Good match. Prepare to discuss transferable skills for gaps."
        elif percentage >= 40:
            return "Moderate match. Emphasize learning ability and related experience."
        else:
            return "Consider highlighting transferable skills and growth potential."
