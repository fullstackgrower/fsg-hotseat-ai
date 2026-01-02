"""Resume Optimizer service for comprehensive resume analysis and optimization."""

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Optional

from src.ai.llm import LLMService
from src.prompts.resume_optimization import (
    RESUME_CRITIQUE_SYSTEM_PROMPT,
    RESUME_CRITIQUE_USER_PROMPT,
    ATS_ANALYSIS_SYSTEM_PROMPT,
    ATS_ANALYSIS_USER_PROMPT,
    ATS_OPTIMIZATION_SYSTEM_PROMPT,
    ATS_OPTIMIZATION_USER_PROMPT,
    TAILOR_FOR_JOB_SYSTEM_PROMPT,
    TAILOR_FOR_JOB_USER_PROMPT,
    KEYWORD_ANALYSIS_SYSTEM_PROMPT,
    KEYWORD_ANALYSIS_USER_PROMPT,
    INDUSTRY_KEYWORDS,
)
from src.services.resume_parser import ResumeData

logger = logging.getLogger(__name__)


def fix_pdf_ligatures(text: str) -> str:
    """Fix common PDF ligature extraction issues.

    Many PDFs use ligature characters that get incorrectly decoded.
    Common issues include 'ti' -> 'N', 'fi' -> garbled chars, etc.
    """
    if not text:
        return text

    # Common ligature replacements
    replacements = {
        # Standard ligatures (Unicode)
        '\ufb01': 'fi',  # fi ligature
        '\ufb02': 'fl',  # fl ligature
        '\ufb00': 'ff',  # ff ligature
        '\ufb03': 'ffi', # ffi ligature
        '\ufb04': 'ffl', # ffl ligature
        '\ufb05': 'st',  # st ligature (long s + t)
        '\ufb06': 'st',  # st ligature variant
        # Common misreadings from certain fonts
        'Ɵ': 'ti',       # ti ligature misread
        'ơ': 'ti',       # another ti variant
        'Ɵon': 'tion',   # common suffix
        'Ɵve': 'tive',   # common suffix
        'Ɵng': 'ting',   # common suffix
        'Ɵme': 'time',   # common word
        'Ɵal': 'tial',   # common suffix
        'ﬁ': 'fi',       # fi ligature alternate
        'ﬂ': 'fl',       # fl ligature alternate
        'ﬀ': 'ff',       # ff ligature alternate
        'ﬃ': 'ffi',      # ffi ligature alternate
        'ﬄ': 'ffl',      # ffl ligature alternate
    }

    for ligature, replacement in replacements.items():
        text = text.replace(ligature, replacement)

    # Fix "N" commonly misread as "ti" in certain fonts
    ti_patterns = [
        (r'(\w)N(on\b)', r'\1ti\2'),      # -tion
        (r'(\w)N(ons\b)', r'\1ti\2'),     # -tions
        (r'(\w)N(onal\b)', r'\1ti\2'),    # -tional
        (r'(\w)N(ve\b)', r'\1ti\2'),      # -tive
        (r'(\w)N(ves\b)', r'\1ti\2'),     # -tives
        (r'(\w)N(ng\b)', r'\1ti\2'),      # -ting
        (r'(\w)N(me\b)', r'\1ti\2'),      # -time
        (r'(\w)N(mes\b)', r'\1ti\2'),     # -times
        (r'(\w)N(al\b)', r'\1ti\2'),      # -tial
        (r'(\w)N(ally\b)', r'\1ti\2'),    # -tially
        (r'(\w)N(es\b)', r'\1ti\2'),      # -ties
        (r'(\w)N(fy\b)', r'\1ti\2'),      # -tify
        (r'(\w)N(fied\b)', r'\1ti\2'),    # -tified
        (r'(\w)N(c\b)', r'\1ti\2'),       # -tic
        (r'(\w)N(cs\b)', r'\1ti\2'),      # -tics
        (r'(\w)N(cal\b)', r'\1ti\2'),     # -tical
        (r'(\w)N(cally\b)', r'\1ti\2'),   # -tically
        (r'pracN', r'practi'),            # practice, practices, practicing
        (r'acN', r'acti'),                # action, active, activities
        (r'secN', r'secti'),              # section
        (r'opN', r'opti'),                # option, optimize
        (r'esN', r'esti'),                # estimate, estimation
        (r'enN', r'enti'),                # entity, entities, entire
        (r'parN', r'parti'),              # partial, participate
        (r'iniN', r'initi'),              # initial, initiative
        (r'conN', r'conti'),              # continue, continuous
        (r'idenN', r'identi'),            # identify, identity
        (r'quanN', r'quanti'),            # quantity, quantify
        (r'potenN', r'potenti'),          # potential
        (r'essenN', r'essenti'),          # essential
        (r'differenN', r'differenti'),    # differential
        (r'confidenN', r'confidenti'),    # confidential
        (r'authenN', r'authenti'),        # authentication
        (r'automaNo', r'automatio'),      # automation (special case)
        (r'cerNfi', r'certifi'),          # certification, certified
        (r'replicaN', r'replicati'),      # replication
        (r'fricN', r'fricti'),            # friction, frictionless
        (r'ReacN', r'Reacti'),            # Reactive
        (r'mulN', r'multi'),              # multiple
        (r'vulnerabilN', r'vulnerabiliti'),  # vulnerability
        # Also handle "C" as misread "ti" in certain fonts
        (r'ReacC', r'Reacti'),            # Reactive
        (r'fricC', r'fricti'),            # friction, frictionless (C variant)
        (r'(\w)C(on\b)', r'\1ti\2'),      # -tion (C variant) - be careful with this one
        (r'(\w)C(ve\b)', r'\1ti\2'),      # -tive (C variant)
        (r'acC', r'acti'),                # action, active (C variant)
        (r'pracC', r'practi'),            # practice (C variant)
        (r'opC', r'opti'),                # option (C variant)
        (r'iniC', r'initi'),              # initial (C variant)
        (r'authenC', r'authenti'),        # authentication (C variant)
        (r'potenC', r'potenti'),          # potential (C variant)
    ]

    for pattern, replacement in ti_patterns:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

    return text


# =============================================================================
# Data Classes for Results
# =============================================================================

@dataclass
class SectionFeedback:
    """Feedback for a specific resume section."""
    score: int
    findings: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "score": self.score,
            "findings": self.findings,
            "suggestions": self.suggestions,
        }


@dataclass
class ResumeCritiqueResult:
    """Result of comprehensive resume critique."""
    overall_score: int
    formatting_score: int
    content_quality_score: int
    achievements_score: int
    structure_score: int
    top_strengths: list[str] = field(default_factory=list)
    priority_improvements: list[str] = field(default_factory=list)
    executive_summary: str = ""
    section_feedback: dict[str, SectionFeedback] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "overall_score": self.overall_score,
            "formatting_score": self.formatting_score,
            "content_quality_score": self.content_quality_score,
            "achievements_score": self.achievements_score,
            "structure_score": self.structure_score,
            "top_strengths": self.top_strengths,
            "priority_improvements": self.priority_improvements,
            "executive_summary": self.executive_summary,
            "section_feedback": {
                k: v.to_dict() for k, v in self.section_feedback.items()
            },
        }


@dataclass
class ATSIssue:
    """An ATS compatibility issue."""
    category: str  # 'formatting', 'content', 'structure', 'keywords'
    severity: str  # 'high', 'medium', 'low'
    description: str
    suggestion: str
    line_reference: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "severity": self.severity,
            "description": self.description,
            "suggestion": self.suggestion,
            "line_reference": self.line_reference,
        }


@dataclass
class ATSOptimizationResult:
    """Result of ATS optimization analysis."""
    ats_score: int
    issues: list[ATSIssue] = field(default_factory=list)
    format_warnings: list[str] = field(default_factory=list)
    keyword_coverage: float = 0.0
    positive_findings: list[str] = field(default_factory=list)
    optimized_text: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "ats_score": self.ats_score,
            "issues": [i.to_dict() for i in self.issues],
            "format_warnings": self.format_warnings,
            "keyword_coverage": self.keyword_coverage,
            "positive_findings": self.positive_findings,
            "optimized_text": self.optimized_text,
        }


@dataclass
class ContentSuggestion:
    """A content modification suggestion."""
    section: str  # 'summary', 'experience', 'skills'
    original_text: Optional[str]
    suggested_text: str
    reasoning: str

    def to_dict(self) -> dict:
        return {
            "section": self.section,
            "original_text": self.original_text,
            "suggested_text": self.suggested_text,
            "reasoning": self.reasoning,
        }


@dataclass
class TailoredBullet:
    """A tailored experience bullet point."""
    experience_title: str
    company: str
    original_bullet: str
    tailored_bullet: str
    keywords_added: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "experience_title": self.experience_title,
            "company": self.company if self.company else "",
            "original_bullet": self.original_bullet,
            "tailored_bullet": self.tailored_bullet,
            "keywords_added": self.keywords_added,
        }


@dataclass
class TailoredResumeResult:
    """Result of resume tailoring for a specific job."""
    overall_match_score: float
    matched_skills: list[str] = field(default_factory=list)
    skill_gaps: list[str] = field(default_factory=list)
    transferable_skills: list[str] = field(default_factory=list)
    content_suggestions: list[ContentSuggestion] = field(default_factory=list)
    tailored_bullets: list[TailoredBullet] = field(default_factory=list)
    priority_additions: list[str] = field(default_factory=list)
    tailored_summary: str = ""

    def to_dict(self) -> dict:
        return {
            "overall_match_score": self.overall_match_score,
            "matched_skills": self.matched_skills,
            "skill_gaps": self.skill_gaps,
            "transferable_skills": self.transferable_skills,
            "content_suggestions": [s.to_dict() for s in self.content_suggestions],
            "tailored_bullets": [b.to_dict() for b in self.tailored_bullets],
            "priority_additions": self.priority_additions,
            "tailored_summary": self.tailored_summary,
        }


@dataclass
class KeywordSuggestion:
    """A keyword to add to the resume."""
    keyword: str
    importance: str  # 'critical', 'important', 'nice_to_have'
    where_to_add: str  # 'skills', 'experience', 'summary'
    example_usage: str

    def to_dict(self) -> dict:
        return {
            "keyword": self.keyword,
            "importance": self.importance,
            "where_to_add": self.where_to_add,
            "example_usage": self.example_usage,
        }


@dataclass
class KeywordAnalysisResult:
    """Result of keyword analysis."""
    overall_score: int
    detected_industry: str
    industry_coverage: float
    job_coverage: Optional[float] = None
    keyword_density: dict[str, int] = field(default_factory=dict)
    found_keywords: dict[str, list[str]] = field(default_factory=dict)
    missing_critical: list[str] = field(default_factory=list)
    missing_important: list[str] = field(default_factory=list)
    overused_keywords: list[str] = field(default_factory=list)
    suggestions: list[KeywordSuggestion] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "overall_score": self.overall_score,
            "detected_industry": self.detected_industry,
            "industry_coverage": self.industry_coverage,
            "job_coverage": self.job_coverage,
            "keyword_density": self.keyword_density,
            "found_keywords": self.found_keywords,
            "missing_critical": self.missing_critical,
            "missing_important": self.missing_important,
            "overused_keywords": self.overused_keywords,
            "suggestions": [s.to_dict() for s in self.suggestions],
        }


# =============================================================================
# ResumeOptimizer Service
# =============================================================================

class ResumeOptimizer:
    """
    Service for optimizing resumes with AI-powered analysis.

    Provides:
    - Comprehensive resume critique
    - ATS compatibility analysis and optimization
    - Job-specific tailoring suggestions
    - Keyword coverage analysis
    """

    def __init__(self, llm: Optional[LLMService] = None):
        if llm:
            self.llm = llm
        else:
            # Create LLM with higher token limit for detailed JSON responses
            from src.ai.llm import LLMConfig
            config = LLMConfig(max_tokens=2048, temperature=0.3)
            self.llm = LLMService(config=config)

    def _parse_json_response(self, text: str) -> Optional[dict]:
        """Parse JSON from LLM response, handling markdown code blocks."""
        if not text:
            logger.warning("Empty LLM response received")
            return None

        original_text = text
        text = text.strip()

        # Remove markdown code blocks
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        # Try to find JSON object in response
        start = text.find('{')
        end = text.rfind('}') + 1
        if start >= 0 and end > start:
            json_text = text[start:end]
            # Clean up common LLM JSON issues
            json_text = re.sub(r',\s*([}\]])', r'\1', json_text)
            try:
                return json.loads(json_text)
            except json.JSONDecodeError as e:
                logger.warning(f"JSON parse error (first attempt): {e}")
                # Try removing control characters
                json_text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', json_text)
                try:
                    return json.loads(json_text)
                except json.JSONDecodeError as e2:
                    logger.error(f"JSON parse error (second attempt): {e2}")
                    logger.debug(f"Failed JSON text (first 500 chars): {json_text[:500]}")
        else:
            logger.warning(f"No JSON object found in response. Text (first 200 chars): {original_text[:200]}")
        return None

    def _truncate_resume(self, text: str, max_chars: int = 4000) -> str:
        """Truncate resume text for LLM prompt while preserving structure.

        Also applies ligature fixes to handle PDF extraction issues.
        """
        # Apply ligature fix to clean up PDF extraction issues
        text = fix_pdf_ligatures(text)

        if len(text) <= max_chars:
            return text
        return text[:max_chars] + "\n\n[Resume truncated for analysis...]"

    # =========================================================================
    # Resume Critique
    # =========================================================================

    async def critique(self, resume_data: ResumeData) -> ResumeCritiqueResult:
        """
        Generate comprehensive critique of a resume.

        Analyzes:
        - Formatting quality
        - Content quality
        - Achievements and impact
        - Structure and readability

        Returns detailed scores and actionable feedback.
        """
        # Build user prompt with resume context
        resume_text = self._truncate_resume(resume_data.raw_text or "")

        # Check if we have resume text to analyze
        if not resume_text or len(resume_text.strip()) < 50:
            logger.warning(f"Resume text too short for critique: {len(resume_text) if resume_text else 0} chars")
            return ResumeCritiqueResult(
                overall_score=0,
                formatting_score=0,
                content_quality_score=0,
                achievements_score=0,
                structure_score=0,
                top_strengths=["Resume uploaded successfully"],
                priority_improvements=["Resume text is missing or too short. Please upload or paste your resume."],
                executive_summary="Unable to analyze - resume text is missing or too short.",
            )

        prompt = RESUME_CRITIQUE_USER_PROMPT.format(
            resume_text=resume_text,
            name=resume_data.name or "Not detected",
            experience_level=resume_data.experience_level or "Not detected",
            detected_industry=resume_data.detected_industry or "Not detected",
            skills_count=len(resume_data.enhanced_skills),
            achievements_count=len(resume_data.key_achievements),
            work_experience_count=len(resume_data.work_experience),
        )

        try:
            logger.info("Starting resume critique LLM call...")
            response = await self.llm.generate(
                prompt=prompt,
                system_prompt=RESUME_CRITIQUE_SYSTEM_PROMPT,
                use_cache=False,
                json_mode=True,
            )
            logger.info(f"LLM response received, length: {len(response.text) if response.text else 0}")

            result = self._parse_json_response(response.text)

            if result:
                logger.info(f"Successfully parsed JSON with keys: {list(result.keys())}")
                # Build section feedback
                section_feedback = {}
                if "section_feedback" in result:
                    for section, feedback in result["section_feedback"].items():
                        section_feedback[section] = SectionFeedback(
                            score=feedback.get("score", result.get(f"{section}_score", 50)),
                            findings=feedback.get("findings", []),
                            suggestions=feedback.get("suggestions", []),
                        )

                return ResumeCritiqueResult(
                    overall_score=result.get("overall_score", 50),
                    formatting_score=result.get("formatting_score", 50),
                    content_quality_score=result.get("content_quality_score", 50),
                    achievements_score=result.get("achievements_score", 50),
                    structure_score=result.get("structure_score", 50),
                    top_strengths=result.get("top_strengths", [])[:5],
                    priority_improvements=result.get("priority_improvements", [])[:5],
                    executive_summary=result.get("executive_summary", ""),
                    section_feedback=section_feedback,
                )
            else:
                logger.warning("Failed to parse LLM response as JSON, using fallback")
        except Exception as e:
            logger.error(f"Resume critique failed: {e}", exc_info=True)

        # Fallback response
        return ResumeCritiqueResult(
            overall_score=50,
            formatting_score=50,
            content_quality_score=50,
            achievements_score=50,
            structure_score=50,
            top_strengths=["Resume uploaded successfully"],
            priority_improvements=["Add more quantifiable achievements"],
            executive_summary="Unable to perform detailed analysis. Please try again.",
        )

    # =========================================================================
    # ATS Optimization
    # =========================================================================

    async def analyze_ats(
        self,
        resume_data: ResumeData,
        target_industry: Optional[str] = None,
    ) -> ATSOptimizationResult:
        """
        Analyze resume for ATS (Applicant Tracking System) compatibility.

        Identifies issues that could cause parsing problems or reduce
        ATS scores, with specific suggestions for improvement.
        """
        resume_text = self._truncate_resume(resume_data.raw_text or "")
        industry = target_industry or resume_data.detected_industry or "technology"

        # Check if we have resume text to analyze
        if not resume_text or len(resume_text.strip()) < 50:
            logger.warning(f"Resume text too short for ATS analysis: {len(resume_text) if resume_text else 0} chars")
            return ATSOptimizationResult(
                ats_score=0,
                issues=[ATSIssue(
                    category="general",
                    severity="high",
                    description="Resume text is missing or too short",
                    suggestion="Please upload or paste your resume text to enable analysis",
                )],
            )

        prompt = ATS_ANALYSIS_USER_PROMPT.format(
            resume_text=resume_text,
            detected_industry=industry,
        )

        try:
            logger.info(f"Starting ATS analysis for {len(resume_text)} char resume in {industry} industry")
            response = await self.llm.generate(
                prompt=prompt,
                system_prompt=ATS_ANALYSIS_SYSTEM_PROMPT,
                use_cache=False,
                json_mode=True,
            )

            if not response or not response.text:
                logger.error("LLM returned empty response for ATS analysis")
                raise ValueError("Empty LLM response")

            logger.info(f"ATS LLM response length: {len(response.text)} chars")
            logger.debug(f"ATS LLM response (first 500 chars): {response.text[:500]}")

            result = self._parse_json_response(response.text)

            # Check for None OR empty dict (both indicate parsing/LLM failure)
            if result is None:
                logger.warning(f"ATS JSON parsing returned None. Raw response (first 1000 chars): {response.text[:1000]}")
            elif not result or not result.get("ats_score"):
                # Empty dict {} or missing required fields - LLM didn't generate proper response
                logger.warning(f"ATS LLM returned empty/incomplete JSON: {result}. Retrying without json_mode...")

                # Retry without json_mode - sometimes local LLMs handle it better
                response2 = await self.llm.generate(
                    prompt=prompt + "\n\nIMPORTANT: You MUST respond with a complete JSON object containing ats_score, issues, keyword_coverage, format_warnings, and positive_findings fields.",
                    system_prompt=ATS_ANALYSIS_SYSTEM_PROMPT,
                    use_cache=False,
                    json_mode=False,  # Let the model format naturally
                )
                if response2 and response2.text:
                    logger.info(f"Retry response length: {len(response2.text)} chars")
                    result = self._parse_json_response(response2.text)
                    if result and result.get("ats_score"):
                        logger.info(f"Retry successful, keys: {list(result.keys())}")
                    else:
                        logger.warning(f"Retry also failed. Response: {response2.text[:500]}")
                        result = None

            if result and result.get("ats_score") is not None:
                logger.info(f"ATS JSON parsed successfully, keys: {list(result.keys())}")

                # Parse issues
                issues = []
                raw_issues = result.get("issues", [])
                if isinstance(raw_issues, list):
                    for issue_data in raw_issues:
                        if isinstance(issue_data, dict):
                            issues.append(ATSIssue(
                                category=issue_data.get("category", "content"),
                                severity=issue_data.get("severity", "medium"),
                                description=issue_data.get("description", ""),
                                suggestion=issue_data.get("suggestion", ""),
                                line_reference=issue_data.get("line_reference"),
                            ))

                return ATSOptimizationResult(
                    ats_score=int(result.get("ats_score", 50)),
                    issues=issues if issues else [ATSIssue(
                        category="general",
                        severity="low",
                        description="No specific issues found",
                        suggestion="Your resume appears to be ATS-friendly",
                    )],
                    format_warnings=result.get("format_warnings", []) if isinstance(result.get("format_warnings"), list) else [],
                    keyword_coverage=int(result.get("keyword_coverage", 50)) if result.get("keyword_coverage") is not None else 50,
                    positive_findings=result.get("positive_findings", []) if isinstance(result.get("positive_findings"), list) else [],
                )
        except Exception as e:
            logger.error(f"ATS analysis failed: {e}", exc_info=True)

        # Fallback response
        return ATSOptimizationResult(
            ats_score=50,
            issues=[ATSIssue(
                category="general",
                severity="medium",
                description="Unable to perform detailed ATS analysis",
                suggestion="Try again or contact support",
            )],
        )

    async def generate_optimized_resume(
        self,
        resume_data: ResumeData,
        ats_result: ATSOptimizationResult,
    ) -> str:
        """
        Generate an ATS-optimized version of the resume.

        Rewrites the resume to address identified issues while
        maintaining all factual accuracy.
        """
        resume_text = resume_data.raw_text
        industry = resume_data.detected_industry or "technology"

        # Build issues summary
        issues_summary = "\n".join([
            f"- {i.severity.upper()}: {i.description} -> {i.suggestion}"
            for i in ats_result.issues[:10]
        ])

        prompt = ATS_OPTIMIZATION_USER_PROMPT.format(
            resume_text=resume_text,
            issues_summary=issues_summary,
            detected_industry=industry,
        )

        try:
            response = await self.llm.generate(
                prompt=prompt,
                system_prompt=ATS_OPTIMIZATION_SYSTEM_PROMPT,
                use_cache=False,
            )

            if response and response.text:
                return response.text.strip()
        except Exception as e:
            logger.error(f"Resume optimization failed: {e}")

        return resume_text  # Return original if optimization fails

    # =========================================================================
    # Tailor for Job
    # =========================================================================

    async def tailor_for_job(
        self,
        resume_data: ResumeData,
        job_description: str,
        job_title: Optional[str] = None,
        company: Optional[str] = None,
    ) -> TailoredResumeResult:
        """
        Generate tailoring suggestions to align resume with a specific job.

        Analyzes skill gaps, suggests bullet point rewrites, and
        identifies transferable skills to emphasize.
        """
        resume_text = self._truncate_resume(resume_data.raw_text)

        # Extract key skills from resume
        resume_skills = [s.name for s in resume_data.enhanced_skills]

        prompt = TAILOR_FOR_JOB_USER_PROMPT.format(
            resume_text=resume_text,
            experience_level=resume_data.experience_level or "Not detected",
            detected_industry=resume_data.detected_industry or "Not detected",
            job_description=job_description[:3000],
            job_title=job_title or "Not specified",
            company=company or "Not specified",
            required_skills=", ".join(resume_skills[:20]),
        )

        try:
            response = await self.llm.generate(
                prompt=prompt,
                system_prompt=TAILOR_FOR_JOB_SYSTEM_PROMPT,
                use_cache=False,
                json_mode=True,
            )

            result = self._parse_json_response(response.text)

            if result:
                # Parse content suggestions
                content_suggestions = []
                for sugg in result.get("content_suggestions", []):
                    content_suggestions.append(ContentSuggestion(
                        section=sugg.get("section", "experience"),
                        original_text=sugg.get("original_text"),
                        suggested_text=sugg.get("suggested_text", ""),
                        reasoning=sugg.get("reasoning", ""),
                    ))

                # Parse tailored bullets
                tailored_bullets = []
                for bullet in result.get("tailored_bullets", []):
                    tailored_bullets.append(TailoredBullet(
                        experience_title=bullet.get("experience_title", ""),
                        company=bullet.get("company", ""),
                        original_bullet=bullet.get("original_bullet", ""),
                        tailored_bullet=bullet.get("tailored_bullet", ""),
                        keywords_added=bullet.get("keywords_added", []),
                    ))

                return TailoredResumeResult(
                    overall_match_score=result.get("overall_match_score", 50),
                    matched_skills=result.get("matched_skills", []),
                    skill_gaps=result.get("skill_gaps", []),
                    transferable_skills=result.get("transferable_skills", []),
                    content_suggestions=content_suggestions,
                    tailored_bullets=tailored_bullets,
                    priority_additions=result.get("priority_additions", []),
                    tailored_summary=result.get("tailored_summary", ""),
                )
        except Exception as e:
            logger.error(f"Job tailoring failed: {e}")

        # Fallback response
        return TailoredResumeResult(
            overall_match_score=50,
            skill_gaps=["Unable to analyze job requirements"],
            priority_additions=["Review job description manually"],
        )

    # =========================================================================
    # Keyword Analysis
    # =========================================================================

    async def analyze_keywords(
        self,
        resume_data: ResumeData,
        target_industry: Optional[str] = None,
        job_description: Optional[str] = None,
    ) -> KeywordAnalysisResult:
        """
        Analyze keyword coverage and density in resume.

        Compares against industry standards and optionally against
        a specific job description.
        """
        resume_text = self._truncate_resume(resume_data.raw_text)
        industry = target_industry or resume_data.detected_industry or "technology"

        prompt = KEYWORD_ANALYSIS_USER_PROMPT.format(
            resume_text=resume_text,
            detected_industry=industry,
            target_industry=target_industry or "same as detected",
            job_description=job_description[:2000] if job_description else "Not provided",
        )

        try:
            response = await self.llm.generate(
                prompt=prompt,
                system_prompt=KEYWORD_ANALYSIS_SYSTEM_PROMPT,
                use_cache=False,
                json_mode=True,
            )

            result = self._parse_json_response(response.text)

            if result:
                # Parse suggestions
                suggestions = []
                for sugg in result.get("suggestions", []):
                    suggestions.append(KeywordSuggestion(
                        keyword=sugg.get("keyword", ""),
                        importance=sugg.get("importance", "important"),
                        where_to_add=sugg.get("where_to_add", "skills"),
                        example_usage=sugg.get("example_usage", ""),
                    ))

                return KeywordAnalysisResult(
                    overall_score=result.get("overall_score", 50),
                    detected_industry=result.get("detected_industry", industry),
                    industry_coverage=result.get("industry_coverage", 50),
                    job_coverage=result.get("job_coverage"),
                    keyword_density=result.get("keyword_density", {}),
                    found_keywords=result.get("found_keywords", {}),
                    missing_critical=result.get("missing_critical", []),
                    missing_important=result.get("missing_important", []),
                    overused_keywords=result.get("overused_keywords", []),
                    suggestions=suggestions,
                )
        except Exception as e:
            logger.error(f"Keyword analysis failed: {e}")

        # Fallback: Perform basic keyword analysis locally
        return self._basic_keyword_analysis(resume_data, industry, job_description)

    def _basic_keyword_analysis(
        self,
        resume_data: ResumeData,
        industry: str,
        job_description: Optional[str] = None,
    ) -> KeywordAnalysisResult:
        """Perform basic keyword analysis without LLM."""
        resume_text_lower = resume_data.raw_text.lower()

        # Get industry keywords
        industry_kws = INDUSTRY_KEYWORDS.get(industry.lower(), INDUSTRY_KEYWORDS["technology"])

        found_critical = [k for k in industry_kws["critical"] if k in resume_text_lower]
        found_important = [k for k in industry_kws["important"] if k in resume_text_lower]

        missing_critical = [k for k in industry_kws["critical"] if k not in resume_text_lower]
        missing_important = [k for k in industry_kws["important"] if k not in resume_text_lower]

        # Calculate coverage
        total_industry_keywords = len(industry_kws["critical"]) + len(industry_kws["important"])
        found_count = len(found_critical) + len(found_important)
        industry_coverage = (found_count / total_industry_keywords * 100) if total_industry_keywords else 0

        # Calculate keyword density
        keyword_density = {}
        all_keywords = industry_kws["critical"] + industry_kws["important"]
        for kw in all_keywords:
            count = resume_text_lower.count(kw)
            if count > 0:
                keyword_density[kw] = count

        # Generate suggestions
        suggestions = []
        for kw in missing_critical[:3]:
            suggestions.append(KeywordSuggestion(
                keyword=kw,
                importance="critical",
                where_to_add="skills",
                example_usage=f"Add '{kw}' to your skills section if applicable",
            ))

        overall_score = min(100, int(industry_coverage * 1.2))

        return KeywordAnalysisResult(
            overall_score=overall_score,
            detected_industry=industry,
            industry_coverage=round(industry_coverage, 1),
            keyword_density=keyword_density,
            found_keywords={
                "critical": found_critical,
                "important": found_important,
            },
            missing_critical=missing_critical,
            missing_important=missing_important[:10],
            suggestions=suggestions,
        )

    # =========================================================================
    # Utility Methods
    # =========================================================================

    def get_industry_keywords(self, industry: str) -> dict[str, list[str]]:
        """Get keyword database for a specific industry."""
        return INDUSTRY_KEYWORDS.get(industry.lower(), INDUSTRY_KEYWORDS["technology"])

    def list_supported_industries(self) -> list[str]:
        """List all supported industries for keyword analysis."""
        return list(INDUSTRY_KEYWORDS.keys())
