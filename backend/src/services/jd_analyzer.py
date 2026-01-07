"""Job Description Analyzer service for parsing and extracting requirements."""

import logging
import re
from dataclasses import dataclass, field
from typing import Optional
from uuid import uuid4

logger = logging.getLogger(__name__)

from src.ai.llm import LLMService


# =============================================================================
# Skill Synonyms & Aliases for Flexible Matching
# =============================================================================
# Each key is the "canonical" form, values are aliases that should match
SKILL_SYNONYMS: dict[str, list[str]] = {
    # Cloud Platforms
    "gcp": ["google cloud", "google cloud platform", "gcloud", "google cloud services"],
    "aws": ["amazon web services", "amazon aws", "aws cloud"],
    "azure": ["microsoft azure", "azure cloud", "ms azure"],

    # Programming Languages
    "javascript": ["js", "ecmascript", "es6", "es2015"],
    "typescript": ["ts"],
    "python": ["py", "python3", "python 3"],
    "c++": ["cpp", "cplusplus", "c plus plus"],
    "c#": ["csharp", "c sharp", "dotnet", ".net"],
    "golang": ["go", "go lang"],

    # Frontend Frameworks
    "react": ["reactjs", "react.js", "react js"],
    "angular": ["angularjs", "angular.js", "angular js"],
    "vue": ["vuejs", "vue.js", "vue js"],
    "next.js": ["nextjs", "next js", "next"],
    "nuxt": ["nuxtjs", "nuxt.js"],

    # Backend Frameworks
    "node.js": ["nodejs", "node js", "node"],
    "express": ["expressjs", "express.js"],
    "django": ["django python"],
    "fastapi": ["fast api", "fast-api"],
    "spring": ["spring boot", "springboot", "spring framework"],
    "rails": ["ruby on rails", "ror"],

    # Databases
    "postgresql": ["postgres", "psql", "pg"],
    "mysql": ["my sql"],
    "mongodb": ["mongo", "mongo db"],
    "redis": ["redis cache", "redis db"],
    "elasticsearch": ["elastic search", "elastic", "es"],
    "dynamodb": ["dynamo db", "dynamo", "aws dynamodb"],
    "sql server": ["mssql", "ms sql", "microsoft sql server"],

    # DevOps & Infrastructure
    "kubernetes": ["k8s", "kube"],
    "docker": ["containerization", "containers"],
    "terraform": ["tf", "terraform iac", "infrastructure as code"],
    "ansible": ["ansible automation"],
    "ci/cd": ["cicd", "ci cd", "continuous integration", "continuous deployment", "continuous delivery"],
    "jenkins": ["jenkins ci"],
    "github actions": ["gh actions", "github ci"],
    "gitlab ci": ["gitlab cicd", "gitlab ci/cd"],

    # API & Architecture
    "rest": ["restful", "rest api", "restful api", "rest apis"],
    "graphql": ["graph ql", "gql"],
    "grpc": ["g rpc"],
    "microservices": ["micro services", "microservice architecture"],
    "api": ["apis", "web api", "web apis"],

    # AI/ML
    "machine learning": ["ml", "machine-learning"],
    "deep learning": ["dl", "deep-learning"],
    "artificial intelligence": ["ai"],
    "nlp": ["natural language processing", "nlu", "natural language understanding"],
    "llm": ["large language model", "large language models", "llms"],
    "tensorflow": ["tf", "tensor flow"],
    "pytorch": ["py torch", "torch"],

    # Data Engineering
    "apache spark": ["spark", "pyspark"],
    "apache kafka": ["kafka"],
    "airflow": ["apache airflow"],
    "etl": ["extract transform load", "data pipelines"],
    "data warehouse": ["dwh", "data warehousing"],
    "snowflake": ["snowflake db", "snowflake data"],
    "databricks": ["databricks platform"],

    # Security & Compliance
    "compliance": ["compliance standards", "regulatory compliance", "compliance requirements"],
    "security": ["cybersecurity", "cyber security", "information security", "infosec"],
    "soc2": ["soc 2", "soc-2", "soc2 compliance"],
    "hipaa": ["hipaa compliance", "hipaa compliant"],
    "gdpr": ["gdpr compliance", "gdpr compliant"],
    "pci": ["pci dss", "pci compliance", "pci-dss"],
    "oauth": ["oauth2", "oauth 2.0", "oauth2.0"],

    # Project Management & Methodologies
    "agile": ["agile methodology", "agile development", "agile methodologies"],
    "scrum": ["scrum methodology", "scrum master"],
    "kanban": ["kanban board", "kanban methodology"],
    "jira": ["jira software", "atlassian jira"],
    "project management": ["pm", "project mgmt"],

    # Testing
    "unit testing": ["unit tests", "unittest"],
    "integration testing": ["integration tests"],
    "test automation": ["automated testing", "test automation framework"],
    "selenium": ["selenium webdriver"],
    "cypress": ["cypress testing"],
    "jest": ["jest testing"],
    "pytest": ["py test", "python testing"],

    # Version Control
    "git": ["git version control"],
    "github": ["gh", "git hub"],
    "gitlab": ["git lab"],
    "bitbucket": ["bit bucket"],

    # Communication & Soft Skills
    "communication": ["communication skills", "written communication", "verbal communication"],
    "leadership": ["leadership skills", "team leadership", "people leadership"],
    "problem solving": ["problem-solving", "analytical thinking", "critical thinking"],
    "teamwork": ["team collaboration", "collaborative", "cross-functional collaboration"],
    "presentation": ["presentation skills", "public speaking"],

    # Business & Finance
    "financial analysis": ["financial modeling", "financial analytics"],
    "excel": ["microsoft excel", "ms excel", "advanced excel"],
    "sql": ["structured query language", "sql queries"],
    "tableau": ["tableau dashboard", "tableau visualization"],
    "power bi": ["powerbi", "microsoft power bi"],
    "salesforce": ["sfdc", "salesforce crm"],
    "sap": ["sap erp", "sap system"],

    # Design
    "figma": ["figma design"],
    "sketch": ["sketch app"],
    "adobe xd": ["xd"],
    "photoshop": ["adobe photoshop", "ps"],
    "illustrator": ["adobe illustrator", "ai"],
    "ui/ux": ["ui ux", "ux ui", "user experience", "user interface", "ux design", "ui design"],
}

# Build reverse lookup: alias -> canonical form
_ALIAS_TO_CANONICAL: dict[str, str] = {}
for canonical, aliases in SKILL_SYNONYMS.items():
    _ALIAS_TO_CANONICAL[canonical.lower()] = canonical.lower()
    for alias in aliases:
        _ALIAS_TO_CANONICAL[alias.lower()] = canonical.lower()


def normalize_skill(skill: str) -> str:
    """Normalize a skill to its canonical form."""
    skill_lower = skill.lower().strip()
    return _ALIAS_TO_CANONICAL.get(skill_lower, skill_lower)


def skills_match(skill1: str, skill2: str) -> bool:
    """Check if two skills are equivalent (including synonyms and partial matches)."""
    s1 = skill1.lower().strip()
    s2 = skill2.lower().strip()

    # Exact match
    if s1 == s2:
        return True

    # Normalize both and compare
    norm1 = normalize_skill(s1)
    norm2 = normalize_skill(s2)
    if norm1 == norm2:
        return True

    # Partial/substring match (for multi-word skills)
    # "compliance" should match "compliance standards"
    # "python" should match "python programming"
    if len(s1) >= 3 and len(s2) >= 3:
        # Check if one is a substring of the other (word boundary aware)
        words1 = set(s1.split())
        words2 = set(s2.split())

        # If any significant word matches
        if words1 & words2:
            return True

        # Check if shorter is contained in longer
        if s1 in s2 or s2 in s1:
            return True

    return False


def find_matching_skills(
    source_skills: set[str],
    target_skills: set[str],
) -> tuple[set[str], set[str], set[str]]:
    """
    Find matching skills between two sets using flexible matching.

    Returns:
        (matched_source, matched_target, unmatched_target)
        - matched_source: skills from source that found a match
        - matched_target: skills from target that were matched
        - unmatched_target: skills from target with no match in source
    """
    matched_source = set()
    matched_target = set()

    for src_skill in source_skills:
        for tgt_skill in target_skills:
            if skills_match(src_skill, tgt_skill):
                matched_source.add(src_skill)
                matched_target.add(tgt_skill)

    unmatched_target = target_skills - matched_target

    return matched_source, matched_target, unmatched_target


@dataclass
class ExtractedRequirement:
    """A single extracted requirement from a job description."""
    category: str  # technical, soft_skill, experience, education
    text: str
    importance: str  # required, preferred, nice_to_have
    keywords: list[str] = field(default_factory=list)


@dataclass
class SkillMatchAnalysis:
    """Analysis of skill overlap between JD and resume for targeted question generation."""

    # Matched skills (candidate has what JD requires)
    matched_skills: list[str] = field(default_factory=list)
    matched_percentage: float = 0.0

    # Skill gaps (JD requires but candidate lacks on paper)
    gap_skills: list[str] = field(default_factory=list)
    gap_by_importance: dict = field(default_factory=lambda: {"required": [], "preferred": []})

    # Extra skills (candidate has but JD doesn't mention)
    extra_skills: list[str] = field(default_factory=list)
    transferable_skills: list[str] = field(default_factory=list)

    # Experience alignment
    experience_matches: list[dict] = field(default_factory=list)
    experience_gaps: list[str] = field(default_factory=list)

    # For question targeting
    deep_dive_topics: list[str] = field(default_factory=list)      # Matched skills to verify depth (top 5)
    gap_assessment_topics: list[str] = field(default_factory=list)  # Gaps to probe adaptability (top 3)
    experience_stories: list[dict] = field(default_factory=list)    # Resume experiences to explore

    # Recommendation text
    recommendation: str = ""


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


# =============================================================================
# Build comprehensive TECH_KEYWORDS from SKILL_SYNONYMS for JD extraction
# =============================================================================
_SOFT_SKILL_CANONICALS = {
    "communication", "leadership", "problem solving", "teamwork", "presentation"
}

# Start with all canonical skills and their aliases from SKILL_SYNONYMS
_TECH_KEYWORDS: set[str] = set()
for canonical, aliases in SKILL_SYNONYMS.items():
    if canonical not in _SOFT_SKILL_CANONICALS:
        _TECH_KEYWORDS.add(canonical)
        _TECH_KEYWORDS.update(aliases)

# Add additional common tech keywords not covered by synonyms
_TECH_KEYWORDS.update({
    "java", "rust", "flask", "linux", "unix", "windows",
    "html", "css", "sass", "less", "webpack", "babel",
    "npm", "yarn", "pnpm", "maven", "gradle",
    "svn", "mercurial", "perforce",
    "nginx", "apache", "tomcat", "iis",
    "rabbitmq", "activemq", "sqs", "sns",
    "lambda", "cloudformation", "cdk", "pulumi",
    "prometheus", "grafana", "datadog", "splunk", "newrelic",
    "jwt", "saml", "ldap", "active directory",
    "openid", "sso", "mfa", "2fa",
    "xml", "json", "yaml", "toml", "protobuf",
    "websocket", "http", "https", "tcp", "udp",
    "bash", "shell", "powershell", "zsh",
    "vim", "emacs", "vscode", "intellij", "pycharm",
    "postman", "insomnia", "swagger", "openapi",
    "latex", "asciidoc",
})


class JDAnalyzer:
    """
    Service for analyzing job descriptions.

    Extracts requirements, skills, and generates interview focus areas.
    """

    # Use the pre-built comprehensive keyword set
    TECH_KEYWORDS = _TECH_KEYWORDS

    # Soft skill keywords (separate from technical)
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
            # Prefer LLM extracted basic info if regex failed or yielded "Unknown"
            if not result.job_title or result.job_title == "Unknown":
                result.job_title = llm_analysis.get("job_title")
            
            if not result.company or result.company == "Unknown":
                result.company = llm_analysis.get("company")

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
        """Extract key technology keywords.

        Returns all matching technologies (no limit) for accurate skill matching.
        Normalizes to canonical forms to avoid duplicates like 'js' and 'javascript'.
        """
        text_lower = text.lower()
        found_canonical = set()

        for keyword in self.TECH_KEYWORDS:
            if keyword in text_lower:
                # Normalize to canonical form to avoid duplicates
                canonical = normalize_skill(keyword)
                found_canonical.add(canonical)

        # Return as sorted list for consistent ordering
        return sorted(found_canonical)

    def _extract_keywords(self, text: str) -> list[str]:
        """Extract keywords from a text snippet."""
        # Remove common words and extract meaningful terms
        stop_words = {"the", "a", "an", "and", "or", "in", "on", "at", "to", "for", "of", "with"}
        words = re.findall(r'\b[a-z]+\b', text.lower())
        return [w for w in words if w not in stop_words and len(w) > 2][:5]

    async def _llm_analyze(self, text: str) -> Optional[dict]:
        """Use LLM for deeper analysis."""
        prompt = f"""Analyze this job description and extract:
1. The company name (if mentioned, otherwise "Unknown")
2. The job title
3. Key interview focus areas (3-5 topics that would likely be covered in an interview)
4. Suggested interview questions (3-5 specific questions based on the requirements)
5. Any additional technical requirements not obvious from keyword matching

Job Description:
{text[:2000]}

Respond in JSON format:
{{
    "company": "Company Name",
    "job_title": "Position Title",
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
            logger.error(f"LLM analysis error: {e}")

        return None

    def compare_with_resume(
        self,
        jd_analysis: JDAnalysisResult,
        resume_skills: list[str],
    ) -> dict:
        """Compare job requirements with resume skills (legacy method).

        Uses flexible matching with synonyms and partial matching.
        """
        jd_skills = set(jd_analysis.required_skills())
        resume_skills_set = set(s.lower() for s in resume_skills)

        # Use flexible matching instead of exact set intersection
        matched_resume, matched_jd, missing = find_matching_skills(
            resume_skills_set, jd_skills
        )

        # Extra skills: resume skills not matched by any JD skill
        _, matched_in_jd, _ = find_matching_skills(jd_skills, resume_skills_set)
        extra = resume_skills_set - matched_in_jd

        match_percentage = (
            len(matched_jd) / len(jd_skills) * 100 if jd_skills else 100
        )

        return {
            "match_percentage": round(match_percentage, 1),
            "matched_skills": list(matched_jd),
            "missing_skills": list(missing),
            "additional_skills": list(extra),
            "recommendation": self._get_match_recommendation(match_percentage),
        }

    async def analyze_skill_match(
        self,
        jd_analysis: JDAnalysisResult,
        resume_data: "ResumeData",  # Forward reference to avoid circular import
    ) -> SkillMatchAnalysis:
        """
        Perform comprehensive skill match analysis between JD and resume.

        Uses flexible matching with synonyms and partial matching to handle:
        - Abbreviations: "GCP" matches "Google Cloud"
        - Variations: "Compliance Standards" matches "compliance"
        - Partial matches: "Python" matches "Python programming"

        Returns a SkillMatchAnalysis with categorized skills for targeted question generation.
        """
        from src.services.resume_parser import ResumeData

        # Get all JD required/preferred skills
        jd_required = set()
        jd_preferred = set()

        for req in jd_analysis.technical_skills:
            keywords_lower = [k.lower() for k in req.keywords]
            if req.importance == "required":
                jd_required.update(keywords_lower)
            else:
                jd_preferred.update(keywords_lower)

        # Also include key_technologies as required
        jd_required.update(t.lower() for t in jd_analysis.key_technologies)

        # If no JD skills found from pre-computed analysis, re-extract from raw text
        # This handles JDs that were analyzed before TECH_KEYWORDS was expanded
        if not jd_required and not jd_preferred and jd_analysis.raw_text:
            logger.debug("No pre-computed JD skills found, re-extracting from raw text...")
            fresh_technologies = self._extract_technologies(jd_analysis.raw_text)
            jd_required.update(t.lower() for t in fresh_technologies)
            logger.debug(f"Re-extracted {len(fresh_technologies)} skills from raw text")

        all_jd_skills = jd_required | jd_preferred

        # Get resume skills (including enhanced skills for better coverage)
        resume_tech = set(s.lower() for s in (resume_data.technical_skills or []))
        resume_soft = set(s.lower() for s in (resume_data.soft_skills or []))

        # Also include enhanced skill names for broader matching
        if hasattr(resume_data, 'enhanced_skills') and resume_data.enhanced_skills:
            for enh_skill in resume_data.enhanced_skills:
                if hasattr(enh_skill, 'name'):
                    resume_tech.add(enh_skill.name.lower())
                elif isinstance(enh_skill, dict) and 'name' in enh_skill:
                    resume_tech.add(enh_skill['name'].lower())

        all_resume_skills = resume_tech | resume_soft

        # Use flexible matching instead of exact set intersection
        matched_resume, matched_jd, unmatched_jd = find_matching_skills(
            all_resume_skills, all_jd_skills
        )

        # Extra skills: resume skills that didn't match any JD skill
        _, matched_resume_in_jd, _ = find_matching_skills(all_jd_skills, all_resume_skills)
        extra = all_resume_skills - matched_resume_in_jd

        # Categorize gaps by importance using flexible matching
        _, matched_required, required_gaps_set = find_matching_skills(
            all_resume_skills, jd_required
        )
        _, matched_preferred, preferred_gaps_set = find_matching_skills(
            all_resume_skills, jd_preferred
        )

        required_gaps = list(required_gaps_set)
        preferred_gaps = list(preferred_gaps_set)

        # Calculate match percentage (against required skills primarily)
        # Use the flexible matching results
        if jd_required:
            required_matched_count = len(matched_required)
            match_pct = (required_matched_count / len(jd_required)) * 100
        elif all_jd_skills:
            match_pct = (len(matched_jd) / len(all_jd_skills)) * 100
        else:
            # No JD skills extracted - cannot calculate meaningful match
            # Return 0% to indicate "unable to match" rather than misleading 100%
            logger.warning("No JD skills extracted, cannot calculate match percentage")
            match_pct = 0.0

        # Use matched_jd (JD skills that found a match) as the matched skills list
        matched = matched_jd
        gaps = unmatched_jd

        # Identify experience matches (resume experiences that align with JD)
        experience_matches = []
        experience_stories = []
        if resume_data.work_experience:
            for exp in resume_data.work_experience[:5]:  # Top 5 experiences
                exp_techs = set(t.lower() for t in (exp.technologies or []))
                # Use flexible matching for experience technologies
                _, overlap_jd, _ = find_matching_skills(exp_techs, all_jd_skills)
                if overlap_jd:
                    exp_dict = {
                        "company": exp.company,
                        "title": exp.title,
                        "matching_skills": list(overlap_jd),
                        "description": exp.description[:200] if exp.description else "",
                    }
                    experience_matches.append(exp_dict)
                    # Add as a story to explore
                    experience_stories.append({
                        "company": exp.company,
                        "title": exp.title,
                        "technologies": list(exp_techs)[:5],
                        "achievements": exp.achievements[:2] if exp.achievements else [],
                        "relevance": len(overlap_jd),
                    })

        # Sort experience stories by relevance
        experience_stories.sort(key=lambda x: x.get("relevance", 0), reverse=True)

        # Identify experience gaps
        experience_gaps = []
        for req in jd_analysis.experience_requirements[:5]:
            req_text_lower = req.text.lower()
            # Check if any resume experience mentions this
            has_match = False
            for exp in (resume_data.work_experience or []):
                if any(kw in (exp.description or "").lower() for kw in req.keywords):
                    has_match = True
                    break
            if not has_match:
                experience_gaps.append(req.text)

        # Get transferable skills using LLM
        transferable = await self._identify_transferable_skills(
            list(gaps)[:5],  # Top 5 gap skills
            list(extra)[:10],  # Candidate's extra skills
        )

        # Select topics for deep dive (top matched skills)
        deep_dive_topics = list(matched)[:5]

        # Select topics for gap assessment (required gaps first, then preferred)
        gap_assessment_topics = required_gaps[:2] + preferred_gaps[:1]

        return SkillMatchAnalysis(
            matched_skills=list(matched),
            matched_percentage=round(match_pct, 1),
            gap_skills=list(gaps),
            gap_by_importance={"required": required_gaps[:5], "preferred": preferred_gaps[:5]},
            extra_skills=list(extra),
            transferable_skills=transferable,
            experience_matches=experience_matches[:5],
            experience_gaps=experience_gaps[:3],
            deep_dive_topics=deep_dive_topics,
            gap_assessment_topics=gap_assessment_topics[:3],
            experience_stories=experience_stories[:5],
            recommendation=self._get_match_recommendation(match_pct),
        )

    async def _identify_transferable_skills(
        self,
        gap_skills: list[str],
        extra_skills: list[str],
    ) -> list[str]:
        """Use LLM to identify which extra skills could transfer to gap areas."""
        if not gap_skills or not extra_skills:
            return []

        prompt = f"""Given these skill gaps in a job: {', '.join(gap_skills)}
And the candidate's additional skills: {', '.join(extra_skills)}

Which of the candidate's skills could reasonably transfer to help with the gaps?
Consider related technologies, similar concepts, or complementary knowledge.

Return a JSON array of the transferable skills (from the candidate's list):
["skill1", "skill2"]

Only include skills that genuinely transfer. If none transfer, return [].
"""

        try:
            response = await self.llm.generate(prompt)
            if response and response.text:
                import json
                text = response.text
                start = text.find('[')
                end = text.rfind(']') + 1
                if start >= 0 and end > start:
                    return json.loads(text[start:end])
        except Exception as e:
            logger.error(f"Transferable skills analysis error: {e}")

        return []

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
