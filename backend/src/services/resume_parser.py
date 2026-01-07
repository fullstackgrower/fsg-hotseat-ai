"""Resume Parser service for extracting candidate information."""

import logging
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Optional
from uuid import uuid4

logger = logging.getLogger(__name__)

from src.ai.llm import LLMService


# =============================================================================
# Universal Skill Categories
# =============================================================================

class SkillCategory(str, Enum):
    """Universal skill categories across all industries."""
    # Technical domains
    PROGRAMMING = "programming"
    DATA_SCIENCE = "data_science"
    CLOUD_DEVOPS = "cloud_devops"
    DATABASES = "databases"
    WEB_DEVELOPMENT = "web_development"
    MOBILE = "mobile"
    SECURITY = "security"
    AI_ML = "ai_ml"

    # Business domains
    SALES = "sales"
    MARKETING = "marketing"
    FINANCE = "finance"
    ACCOUNTING = "accounting"
    PROJECT_MANAGEMENT = "project_management"
    BUSINESS_ANALYSIS = "business_analysis"

    # Science domains
    BIOLOGY = "biology"
    CHEMISTRY = "chemistry"
    PHYSICS = "physics"
    RESEARCH = "research"
    LABORATORY = "laboratory"

    # Healthcare domains
    CLINICAL = "clinical"
    MEDICAL = "medical"
    PHARMACEUTICAL = "pharmaceutical"

    # Creative domains
    DESIGN = "design"
    WRITING = "writing"
    MEDIA = "media"

    # Soft skills
    COMMUNICATION = "communication"
    LEADERSHIP = "leadership"
    ANALYTICAL = "analytical"
    INTERPERSONAL = "interpersonal"

    # General
    TOOLS = "tools"
    METHODOLOGIES = "methodologies"
    CERTIFICATIONS = "certifications"
    LANGUAGES = "languages"
    OTHER = "other"


class ProficiencyLevel(str, Enum):
    """Skill proficiency levels."""
    BEGINNER = "beginner"           # Learning, exposure, familiar with
    INTERMEDIATE = "intermediate"   # Working knowledge, competent
    ADVANCED = "advanced"           # Proficient, experienced
    EXPERT = "expert"               # Expert, master, lead


@dataclass
class EnhancedSkill:
    """A skill with category and proficiency."""
    name: str
    category: SkillCategory
    proficiency: ProficiencyLevel = ProficiencyLevel.INTERMEDIATE
    years_experience: Optional[float] = None
    context: Optional[str] = None  # Where this skill was mentioned

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "name": self.name,
            "category": self.category.value,
            "proficiency": self.proficiency.value,
            "years_experience": self.years_experience,
            "context": self.context,
        }


@dataclass
class Achievement:
    """An extracted achievement with action verb."""
    text: str
    action_verb: str
    impact_metrics: Optional[str] = None
    category: Optional[str] = None  # e.g., "revenue", "efficiency", "team"

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "text": self.text,
            "action_verb": self.action_verb,
            "impact_metrics": self.impact_metrics,
            "category": self.category,
        }


@dataclass
class WorkExperience:
    """A single work experience entry."""
    company: str
    title: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: str = ""
    technologies: list[str] = field(default_factory=list)
    achievements: list[str] = field(default_factory=list)
    enhanced_achievements: list[Achievement] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "company": self.company,
            "title": self.title,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "description": self.description,
            "technologies": self.technologies,
            "achievements": self.achievements,
            "enhanced_achievements": [a.to_dict() for a in self.enhanced_achievements],
        }


@dataclass
class Education:
    """An education entry."""
    institution: str
    degree: str
    field_of_study: Optional[str] = None
    graduation_date: Optional[str] = None
    gpa: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "institution": self.institution,
            "degree": self.degree,
            "field_of_study": self.field_of_study,
            "graduation_date": self.graduation_date,
            "gpa": self.gpa,
        }


@dataclass
class ResumeData:
    """Parsed resume data with enhanced skill categorization."""
    id: str
    raw_text: str

    # Contact info
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None

    # Professional summary
    summary: Optional[str] = None

    # Legacy skills (flat lists for backward compatibility)
    technical_skills: list[str] = field(default_factory=list)
    soft_skills: list[str] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)

    # Enhanced skills with categorization and proficiency
    enhanced_skills: list[EnhancedSkill] = field(default_factory=list)

    # Enhanced achievements with action verbs
    key_achievements: list[Achievement] = field(default_factory=list)

    # Experience and education
    work_experience: list[WorkExperience] = field(default_factory=list)
    education: list[Education] = field(default_factory=list)

    # Projects
    projects: list[dict] = field(default_factory=list)

    # Metadata
    detected_industry: Optional[str] = None
    experience_level: Optional[str] = None  # entry, mid, senior, executive

    def all_skills(self) -> list[str]:
        """Get all skills as a flat list."""
        return self.technical_skills + self.soft_skills

    def skills_by_category(self, category: SkillCategory) -> list[EnhancedSkill]:
        """Get skills filtered by category."""
        return [s for s in self.enhanced_skills if s.category == category]

    def skills_by_proficiency(self, min_level: ProficiencyLevel) -> list[EnhancedSkill]:
        """Get skills at or above a proficiency level."""
        level_order = [ProficiencyLevel.BEGINNER, ProficiencyLevel.INTERMEDIATE,
                       ProficiencyLevel.ADVANCED, ProficiencyLevel.EXPERT]
        min_idx = level_order.index(min_level)
        return [s for s in self.enhanced_skills
                if level_order.index(s.proficiency) >= min_idx]

    def top_skills(self, n: int = 10) -> list[EnhancedSkill]:
        """Get top N skills by proficiency."""
        level_order = {ProficiencyLevel.EXPERT: 4, ProficiencyLevel.ADVANCED: 3,
                       ProficiencyLevel.INTERMEDIATE: 2, ProficiencyLevel.BEGINNER: 1}
        sorted_skills = sorted(self.enhanced_skills,
                               key=lambda s: level_order.get(s.proficiency, 0),
                               reverse=True)
        return sorted_skills[:n]

    def years_of_experience(self) -> Optional[int]:
        """Calculate approximate years of experience."""
        if not self.work_experience:
            return None

        # Simple calculation based on work entries
        return len(self.work_experience) * 2  # Rough estimate

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization and caching."""
        return {
            "id": self.id,
            "raw_text": self.raw_text,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "location": self.location,
            "linkedin": self.linkedin,
            "github": self.github,
            "summary": self.summary,
            "technical_skills": self.technical_skills,
            "soft_skills": self.soft_skills,
            "certifications": self.certifications,
            "languages": self.languages,
            "enhanced_skills": [s.to_dict() for s in self.enhanced_skills],
            "key_achievements": [a.to_dict() for a in self.key_achievements],
            "work_experience": [w.to_dict() for w in self.work_experience],
            "education": [e.to_dict() for e in self.education],
            "projects": self.projects,
            "detected_industry": self.detected_industry,
            "experience_level": self.experience_level,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ResumeData":
        """Create ResumeData from dictionary (for loading cached data)."""
        # Reconstruct enhanced skills
        enhanced_skills = []
        for s in data.get("enhanced_skills", []):
            enhanced_skills.append(EnhancedSkill(
                name=s["name"],
                category=SkillCategory(s["category"]),
                proficiency=ProficiencyLevel(s["proficiency"]),
                years_experience=s.get("years_experience"),
                context=s.get("context"),
            ))

        # Reconstruct achievements
        key_achievements = []
        for a in data.get("key_achievements", []):
            key_achievements.append(Achievement(
                text=a["text"],
                action_verb=a["action_verb"],
                impact_metrics=a.get("impact_metrics"),
                category=a.get("category"),
            ))

        # Reconstruct work experience
        work_experience = []
        for w in data.get("work_experience", []):
            enhanced_achv = []
            for a in w.get("enhanced_achievements", []):
                enhanced_achv.append(Achievement(
                    text=a["text"],
                    action_verb=a["action_verb"],
                    impact_metrics=a.get("impact_metrics"),
                    category=a.get("category"),
                ))
            work_experience.append(WorkExperience(
                company=w["company"],
                title=w["title"],
                start_date=w.get("start_date"),
                end_date=w.get("end_date"),
                description=w.get("description", ""),
                technologies=w.get("technologies", []),
                achievements=w.get("achievements", []),
                enhanced_achievements=enhanced_achv,
            ))

        # Reconstruct education
        education = []
        for e in data.get("education", []):
            education.append(Education(
                institution=e["institution"],
                degree=e["degree"],
                field_of_study=e.get("field_of_study"),
                graduation_date=e.get("graduation_date"),
                gpa=e.get("gpa"),
            ))

        return cls(
            id=data.get("id", ""),
            raw_text=data.get("raw_text", ""),
            name=data.get("name"),
            email=data.get("email"),
            phone=data.get("phone"),
            location=data.get("location"),
            linkedin=data.get("linkedin"),
            github=data.get("github"),
            summary=data.get("summary"),
            technical_skills=data.get("technical_skills", []),
            soft_skills=data.get("soft_skills", []),
            certifications=data.get("certifications", []),
            languages=data.get("languages", []),
            enhanced_skills=enhanced_skills,
            key_achievements=key_achievements,
            work_experience=work_experience,
            education=education,
            projects=data.get("projects", []),
            detected_industry=data.get("detected_industry"),
            experience_level=data.get("experience_level"),
        )


class ResumeParser:
    """
    Service for parsing resumes.

    Extracts structured information from resume text with enhanced
    skill categorization, proficiency detection, and achievement extraction.
    """

    # ==========================================================================
    # Universal Skill Taxonomy - Multi-Industry
    # ==========================================================================

    SKILL_TAXONOMY: dict[SkillCategory, set[str]] = {
        # Programming Languages
        SkillCategory.PROGRAMMING: {
            "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
            "ruby", "php", "swift", "kotlin", "scala", "r", "matlab", "perl", "lua",
            "haskell", "erlang", "elixir", "clojure", "f#", "objective-c", "dart",
            "assembly", "cobol", "fortran", "julia", "groovy", "vba", "powershell",
        },

        # Data Science & Analytics
        SkillCategory.DATA_SCIENCE: {
            "pandas", "numpy", "scipy", "scikit-learn", "jupyter", "tableau", "power bi",
            "looker", "data visualization", "statistical analysis", "a/b testing",
            "regression", "hypothesis testing", "data mining", "etl", "data pipeline",
            "data warehousing", "big data", "hadoop", "spark", "kafka", "airflow",
            "dbt", "snowflake", "databricks", "redshift", "bigquery", "sas", "spss",
            "data modeling", "predictive analytics", "business intelligence",
        },

        # Cloud & DevOps
        SkillCategory.CLOUD_DEVOPS: {
            "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ansible",
            "jenkins", "circleci", "github actions", "gitlab ci", "travis ci",
            "prometheus", "grafana", "datadog", "new relic", "splunk", "elk stack",
            "nginx", "apache", "load balancing", "cdn", "cloudflare", "vercel",
            "heroku", "digitalocean", "serverless", "lambda", "cloud functions",
            "microservices", "service mesh", "istio", "helm", "argocd", "pulumi",
        },

        # Databases
        SkillCategory.DATABASES: {
            "sql", "postgresql", "mysql", "mariadb", "oracle", "sql server",
            "mongodb", "redis", "elasticsearch", "cassandra", "dynamodb", "couchdb",
            "neo4j", "graphql", "fauna", "supabase", "firebase", "sqlite", "memcached",
            "influxdb", "timescaledb", "cockroachdb", "planetscale",
        },

        # Web Development
        SkillCategory.WEB_DEVELOPMENT: {
            "react", "angular", "vue", "svelte", "next.js", "nuxt", "gatsby",
            "node.js", "express", "django", "flask", "fastapi", "spring", "rails",
            ".net", "laravel", "asp.net", "html", "css", "sass", "less", "tailwind",
            "bootstrap", "material ui", "chakra ui", "styled components", "webpack",
            "vite", "rollup", "parcel", "rest api", "websockets", "oauth", "jwt",
        },

        # Mobile Development
        SkillCategory.MOBILE: {
            "ios", "android", "react native", "flutter", "swift", "kotlin",
            "objective-c", "xamarin", "ionic", "cordova", "expo", "swiftui",
            "jetpack compose", "mobile ui", "app store", "play store",
        },

        # Security
        SkillCategory.SECURITY: {
            "cybersecurity", "penetration testing", "vulnerability assessment",
            "siem", "soc", "incident response", "threat modeling", "encryption",
            "ssl/tls", "oauth", "saml", "identity management", "access control",
            "compliance", "gdpr", "hipaa", "pci-dss", "sox", "iso 27001",
            "security audit", "risk assessment", "firewall", "vpn", "ids/ips",
        },

        # AI & Machine Learning
        SkillCategory.AI_ML: {
            "machine learning", "deep learning", "tensorflow", "pytorch", "keras",
            "nlp", "natural language processing", "computer vision", "opencv",
            "llm", "large language models", "gpt", "bert", "transformers",
            "neural networks", "cnn", "rnn", "lstm", "gan", "reinforcement learning",
            "mlops", "ml pipeline", "model deployment", "hugging face", "langchain",
        },

        # Sales
        SkillCategory.SALES: {
            "salesforce", "hubspot", "pipedrive", "zoho crm", "crm", "lead generation",
            "cold calling", "prospecting", "account management", "territory management",
            "quota attainment", "pipeline management", "sales forecasting",
            "negotiation", "closing", "upselling", "cross-selling", "b2b sales",
            "b2c sales", "enterprise sales", "saas sales", "solution selling",
            "consultative selling", "value selling", "sales enablement", "outreach",
            "gong", "chorus", "clari", "revenue operations", "sales operations",
        },

        # Marketing
        SkillCategory.MARKETING: {
            "seo", "sem", "ppc", "google ads", "facebook ads", "linkedin ads",
            "content marketing", "social media marketing", "email marketing",
            "marketing automation", "mailchimp", "marketo", "pardot", "eloqua",
            "google analytics", "mixpanel", "amplitude", "segment", "brand strategy",
            "market research", "competitive analysis", "campaign management",
            "copywriting", "conversion optimization", "growth hacking", "demand gen",
            "product marketing", "influencer marketing", "affiliate marketing",
        },

        # Finance
        SkillCategory.FINANCE: {
            "financial analysis", "financial modeling", "valuation", "dcf",
            "m&a", "mergers and acquisitions", "due diligence", "investment banking",
            "private equity", "venture capital", "portfolio management", "risk management",
            "derivatives", "options", "fixed income", "equities", "forex", "trading",
            "bloomberg terminal", "reuters", "capital iq", "pitchbook", "excel modeling",
            "budgeting", "forecasting", "variance analysis", "fp&a", "treasury",
            "corporate finance", "credit analysis", "underwriting", "securities",
        },

        # Accounting
        SkillCategory.ACCOUNTING: {
            "gaap", "ifrs", "financial reporting", "audit", "internal audit",
            "external audit", "tax", "tax planning", "tax compliance", "bookkeeping",
            "accounts payable", "accounts receivable", "general ledger", "reconciliation",
            "quickbooks", "xero", "sage", "netsuite", "sap", "oracle financials",
            "cpa", "cost accounting", "management accounting", "consolidation",
            "revenue recognition", "lease accounting", "sox compliance",
        },

        # Project Management
        SkillCategory.PROJECT_MANAGEMENT: {
            "agile", "scrum", "kanban", "waterfall", "prince2", "pmp", "pmbok",
            "jira", "confluence", "asana", "monday.com", "trello", "notion",
            "project planning", "resource allocation", "risk management",
            "stakeholder management", "sprint planning", "retrospectives",
            "gantt charts", "roadmap", "okr", "kpi", "milestone tracking",
            "change management", "program management", "portfolio management",
        },

        # Business Analysis
        SkillCategory.BUSINESS_ANALYSIS: {
            "requirements gathering", "business requirements", "functional requirements",
            "use cases", "user stories", "process mapping", "bpmn", "gap analysis",
            "swot analysis", "business case", "roi analysis", "cost-benefit analysis",
            "stakeholder analysis", "data analysis", "reporting", "dashboards",
            "sql", "excel", "visio", "lucidchart", "miro", "figma",
        },

        # Biology & Life Sciences
        SkillCategory.BIOLOGY: {
            "molecular biology", "cell biology", "genetics", "genomics", "proteomics",
            "biochemistry", "microbiology", "immunology", "virology", "bacteriology",
            "pcr", "qpcr", "elisa", "western blot", "flow cytometry", "crispr",
            "gene editing", "cloning", "sequencing", "ngs", "bioinformatics",
            "phylogenetics", "cell culture", "tissue culture", "histology",
            "microscopy", "confocal", "electron microscopy", "mass spectrometry",
        },

        # Chemistry
        SkillCategory.CHEMISTRY: {
            "organic chemistry", "inorganic chemistry", "analytical chemistry",
            "physical chemistry", "polymer chemistry", "medicinal chemistry",
            "chromatography", "hplc", "gc-ms", "nmr", "spectroscopy", "synthesis",
            "formulation", "quality control", "gmp", "glp", "method development",
            "method validation", "stability testing", "material science",
        },

        # Physics & Engineering Sciences
        SkillCategory.PHYSICS: {
            "mechanics", "thermodynamics", "electromagnetism", "optics", "quantum",
            "nuclear physics", "particle physics", "solid state", "materials science",
            "simulation", "modeling", "finite element", "computational physics",
            "cad", "autocad", "solidworks", "matlab", "labview", "oscilloscope",
        },

        # Research
        SkillCategory.RESEARCH: {
            "research design", "experimental design", "literature review",
            "hypothesis testing", "statistical analysis", "data collection",
            "qualitative research", "quantitative research", "mixed methods",
            "survey design", "interview techniques", "focus groups", "ethnography",
            "peer review", "publication", "grant writing", "irb", "ethics",
            "clinical trials", "cohort studies", "meta-analysis", "systematic review",
        },

        # Laboratory
        SkillCategory.LABORATORY: {
            "lab management", "equipment maintenance", "calibration", "sop",
            "sample preparation", "specimen handling", "safety protocols",
            "hazardous materials", "biosafety", "clean room", "sterile technique",
            "lab notebook", "lims", "quality assurance", "iso 17025",
        },

        # Clinical & Healthcare
        SkillCategory.CLINICAL: {
            "patient care", "clinical assessment", "diagnosis", "treatment planning",
            "electronic health records", "ehr", "epic", "cerner", "emr",
            "hipaa compliance", "medical coding", "icd-10", "cpt", "billing",
            "clinical documentation", "care coordination", "case management",
            "patient education", "infection control", "vital signs",
        },

        # Medical
        SkillCategory.MEDICAL: {
            "anatomy", "physiology", "pathology", "pharmacology", "radiology",
            "cardiology", "neurology", "oncology", "pediatrics", "surgery",
            "emergency medicine", "internal medicine", "family medicine",
            "medical imaging", "mri", "ct scan", "x-ray", "ultrasound",
            "medical devices", "clinical research", "medical writing",
        },

        # Pharmaceutical
        SkillCategory.PHARMACEUTICAL: {
            "drug development", "drug discovery", "clinical trials", "fda",
            "regulatory affairs", "pharmacovigilance", "adverse events",
            "drug safety", "formulation development", "scale-up", "manufacturing",
            "quality control", "quality assurance", "validation", "cgmp",
            "ich guidelines", "ind", "nda", "anda", "biosimilars",
        },

        # Design
        SkillCategory.DESIGN: {
            "ui design", "ux design", "user research", "wireframing", "prototyping",
            "figma", "sketch", "adobe xd", "invision", "framer", "principle",
            "design systems", "interaction design", "visual design", "typography",
            "color theory", "layout", "responsive design", "accessibility",
            "a11y", "usability testing", "user testing", "design thinking",
            "graphic design", "photoshop", "illustrator", "indesign", "after effects",
        },

        # Writing & Content
        SkillCategory.WRITING: {
            "copywriting", "content writing", "technical writing", "creative writing",
            "editing", "proofreading", "blog writing", "article writing", "seo writing",
            "ux writing", "microcopy", "storytelling", "brand voice", "style guide",
            "documentation", "api documentation", "user manuals", "white papers",
            "case studies", "press releases", "grant writing", "proposal writing",
        },

        # Media & Production
        SkillCategory.MEDIA: {
            "video production", "video editing", "premiere pro", "final cut",
            "davinci resolve", "after effects", "motion graphics", "animation",
            "photography", "lightroom", "photo editing", "audio production",
            "podcast", "sound design", "pro tools", "logic pro", "ableton",
            "streaming", "obs", "live production", "broadcast", "youtube",
        },

        # Soft Skills - Communication
        SkillCategory.COMMUNICATION: {
            "public speaking", "presentation skills", "written communication",
            "verbal communication", "active listening", "storytelling",
            "cross-functional collaboration", "executive communication",
            "client communication", "technical communication", "facilitation",
        },

        # Soft Skills - Leadership
        SkillCategory.LEADERSHIP: {
            "team leadership", "people management", "mentoring", "coaching",
            "delegation", "performance management", "conflict resolution",
            "decision making", "strategic thinking", "vision setting",
            "team building", "hiring", "talent development", "succession planning",
        },

        # Soft Skills - Analytical
        SkillCategory.ANALYTICAL: {
            "problem solving", "critical thinking", "analytical thinking",
            "root cause analysis", "troubleshooting", "debugging", "research",
            "data-driven decision making", "pattern recognition", "systems thinking",
        },

        # Soft Skills - Interpersonal
        SkillCategory.INTERPERSONAL: {
            "teamwork", "collaboration", "empathy", "emotional intelligence",
            "relationship building", "networking", "customer service",
            "stakeholder management", "influence", "persuasion", "adaptability",
        },

        # Tools
        SkillCategory.TOOLS: {
            "jira", "confluence", "slack", "teams", "zoom", "google workspace",
            "microsoft office", "excel", "powerpoint", "word", "outlook",
            "git", "github", "gitlab", "bitbucket", "vs code", "intellij",
            "postman", "insomnia", "terminal", "command line", "vim", "emacs",
        },

        # Methodologies
        SkillCategory.METHODOLOGIES: {
            "agile", "scrum", "kanban", "lean", "six sigma", "waterfall",
            "devops", "ci/cd", "tdd", "bdd", "pair programming", "code review",
            "design patterns", "solid principles", "clean code", "refactoring",
        },

        # Certifications
        SkillCategory.CERTIFICATIONS: {
            "pmp", "csm", "psm", "safe", "itil", "aws certified", "azure certified",
            "gcp certified", "cka", "ckad", "cissp", "cism", "comptia", "ccna",
            "ccnp", "cpa", "cfa", "frm", "six sigma green belt", "six sigma black belt",
        },

        # Languages (spoken)
        SkillCategory.LANGUAGES: {
            "english", "spanish", "french", "german", "mandarin", "chinese",
            "japanese", "korean", "portuguese", "italian", "russian", "arabic",
            "hindi", "dutch", "swedish", "norwegian", "danish", "polish",
        },
    }

    # Action verbs for achievement extraction
    ACTION_VERBS = {
        # Leadership
        "led", "managed", "directed", "supervised", "coordinated", "oversaw",
        "headed", "spearheaded", "orchestrated", "championed", "pioneered",
        # Achievement
        "achieved", "accomplished", "attained", "exceeded", "surpassed", "delivered",
        "completed", "finished", "realized", "won", "earned", "secured",
        # Creation
        "created", "developed", "designed", "built", "established", "launched",
        "initiated", "founded", "introduced", "implemented", "architected",
        # Improvement
        "improved", "enhanced", "optimized", "streamlined", "accelerated",
        "increased", "boosted", "elevated", "strengthened", "maximized",
        # Reduction
        "reduced", "decreased", "cut", "eliminated", "minimized", "lowered",
        # Growth
        "grew", "expanded", "scaled", "doubled", "tripled", "quadrupled",
        # Analysis
        "analyzed", "assessed", "evaluated", "identified", "discovered",
        "investigated", "researched", "diagnosed", "examined", "audited",
        # Communication
        "presented", "negotiated", "persuaded", "influenced", "collaborated",
        "partnered", "communicated", "trained", "mentored", "coached",
        # Technical
        "engineered", "programmed", "automated", "integrated", "migrated",
        "deployed", "configured", "troubleshot", "debugged", "refactored",
    }

    # Proficiency indicators
    PROFICIENCY_INDICATORS = {
        ProficiencyLevel.EXPERT: {
            "expert", "master", "lead", "principal", "senior", "architect",
            "10+ years", "8+ years", "extensive experience", "deep expertise",
            "recognized", "authority", "specialist", "guru", "advanced proficiency",
        },
        ProficiencyLevel.ADVANCED: {
            "advanced", "proficient", "strong", "experienced", "5+ years",
            "6+ years", "7+ years", "solid experience", "in-depth knowledge",
            "skilled", "competent", "capable",
        },
        ProficiencyLevel.INTERMEDIATE: {
            "intermediate", "working knowledge", "3+ years", "4+ years",
            "2+ years", "practical experience", "hands-on", "familiar",
        },
        ProficiencyLevel.BEGINNER: {
            "beginner", "basic", "learning", "exposure", "foundational",
            "introductory", "entry-level", "1 year", "some experience",
        },
    }

    # Industry detection keywords
    INDUSTRY_KEYWORDS = {
        "technology": {"software", "tech", "startup", "saas", "platform", "app", "developer"},
        "finance": {"bank", "financial", "investment", "trading", "hedge fund", "asset management"},
        "healthcare": {"hospital", "clinic", "medical", "health", "patient", "pharmaceutical"},
        "retail": {"retail", "e-commerce", "store", "merchandise", "consumer"},
        "manufacturing": {"manufacturing", "factory", "production", "assembly", "supply chain"},
        "consulting": {"consulting", "advisory", "strategy", "management consulting"},
        "education": {"university", "school", "education", "academic", "teaching"},
        "government": {"government", "federal", "state", "public sector", "agency"},
        "nonprofit": {"nonprofit", "ngo", "foundation", "charity", "social impact"},
    }

    def __init__(self, llm: Optional[LLMService] = None):
        self.llm = llm or LLMService()
        # Build reverse lookup for skill categorization
        self._skill_to_category: dict[str, SkillCategory] = {}
        for category, skills in self.SKILL_TAXONOMY.items():
            for skill in skills:
                self._skill_to_category[skill.lower()] = category

    async def parse(self, resume_text: str) -> ResumeData:
        """Parse a resume and extract structured data with enhanced categorization."""
        result = ResumeData(
            id=str(uuid4()),
            raw_text=resume_text,
        )

        # Extract contact information
        result.name = self._extract_name(resume_text)
        result.email = self._extract_email(resume_text)
        result.phone = self._extract_phone(resume_text)
        result.location = self._extract_location(resume_text)
        result.linkedin = self._extract_linkedin(resume_text)
        result.github = self._extract_github(resume_text)

        # Extract legacy skills (for backward compatibility)
        result.technical_skills = self._extract_technical_skills(resume_text)
        result.certifications = self._extract_certifications(resume_text)

        # Extract sections
        result.summary = self._extract_summary(resume_text)
        result.work_experience = self._extract_work_experience(resume_text)
        result.education = self._extract_education(resume_text)
        result.projects = self._extract_projects(resume_text)

        # NEW: Enhanced skill extraction with categorization and proficiency
        result.enhanced_skills = self._extract_enhanced_skills(resume_text)

        # NEW: Extract achievements with action verbs
        result.key_achievements = self._extract_achievements(resume_text)

        # NEW: Detect industry
        result.detected_industry = self._detect_industry(resume_text)

        # NEW: Detect experience level
        result.experience_level = self._detect_experience_level(resume_text, result)

        # Use LLM for enhanced extraction
        llm_data = await self._llm_enhanced_parse(resume_text)
        if llm_data:
            # Merge LLM-extracted data
            if llm_data.get("soft_skills"):
                result.soft_skills = llm_data["soft_skills"]
            if llm_data.get("additional_skills"):
                result.technical_skills.extend(llm_data["additional_skills"])
                result.technical_skills = list(set(result.technical_skills))
            # Merge LLM-extracted enhanced skills
            if llm_data.get("enhanced_skills"):
                for skill_data in llm_data["enhanced_skills"]:
                    # Check if skill already exists
                    existing_names = {s.name.lower() for s in result.enhanced_skills}
                    if skill_data.get("name", "").lower() not in existing_names:
                        try:
                            result.enhanced_skills.append(EnhancedSkill(
                                name=skill_data["name"],
                                category=SkillCategory(skill_data.get("category", "other")),
                                proficiency=ProficiencyLevel(skill_data.get("proficiency", "intermediate")),
                                context=skill_data.get("context"),
                            ))
                        except (ValueError, KeyError):
                            pass
            # Merge LLM-extracted achievements
            if llm_data.get("achievements"):
                for achv_data in llm_data["achievements"]:
                    result.key_achievements.append(Achievement(
                        text=achv_data.get("text", ""),
                        action_verb=achv_data.get("action_verb", "achieved"),
                        impact_metrics=achv_data.get("impact_metrics"),
                        category=achv_data.get("category"),
                    ))

        return result

    def _extract_enhanced_skills(self, text: str) -> list[EnhancedSkill]:
        """Extract skills with category and proficiency detection."""
        text_lower = text.lower()
        found_skills: list[EnhancedSkill] = []
        seen_skills: set[str] = set()

        # Search through all categories
        for category, skills in self.SKILL_TAXONOMY.items():
            for skill in skills:
                if skill.lower() in seen_skills:
                    continue

                # Handle skills with special characters
                pattern = r'\b' + re.escape(skill) + r'\b'
                matches = list(re.finditer(pattern, text_lower))

                if matches:
                    seen_skills.add(skill.lower())
                    # Get context around first match for proficiency detection
                    first_match = matches[0]
                    start = max(0, first_match.start() - 100)
                    end = min(len(text), first_match.end() + 100)
                    context = text[start:end]

                    # Detect proficiency from context
                    proficiency = self._detect_proficiency(skill, context)

                    # Detect years of experience if mentioned
                    years = self._extract_years_for_skill(skill, context)

                    found_skills.append(EnhancedSkill(
                        name=skill,
                        category=category,
                        proficiency=proficiency,
                        years_experience=years,
                        context=context.strip(),
                    ))

        return found_skills

    def _detect_proficiency(self, skill: str, context: str) -> ProficiencyLevel:
        """Detect proficiency level from context around skill mention."""
        context_lower = context.lower()

        # Check for explicit proficiency indicators
        for level, indicators in self.PROFICIENCY_INDICATORS.items():
            for indicator in indicators:
                if indicator in context_lower:
                    return level

        # Check for years pattern (e.g., "5 years of Python")
        years_pattern = r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s*)?' + re.escape(skill.lower())
        match = re.search(years_pattern, context_lower)
        if match:
            years = int(match.group(1))
            if years >= 8:
                return ProficiencyLevel.EXPERT
            elif years >= 5:
                return ProficiencyLevel.ADVANCED
            elif years >= 2:
                return ProficiencyLevel.INTERMEDIATE
            else:
                return ProficiencyLevel.BEGINNER

        # Check reverse pattern (e.g., "Python for 5 years")
        reverse_pattern = re.escape(skill.lower()) + r'\s*(?:for\s*)?(\d+)\+?\s*(?:years?|yrs?)'
        match = re.search(reverse_pattern, context_lower)
        if match:
            years = int(match.group(1))
            if years >= 8:
                return ProficiencyLevel.EXPERT
            elif years >= 5:
                return ProficiencyLevel.ADVANCED
            elif years >= 2:
                return ProficiencyLevel.INTERMEDIATE
            else:
                return ProficiencyLevel.BEGINNER

        # Default to intermediate if no indicators found
        return ProficiencyLevel.INTERMEDIATE

    def _extract_years_for_skill(self, skill: str, context: str) -> Optional[float]:
        """Extract years of experience for a skill from context."""
        context_lower = context.lower()

        # Pattern: "5 years of Python" or "5+ years Python"
        pattern1 = r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s*)?' + re.escape(skill.lower())
        match = re.search(pattern1, context_lower)
        if match:
            return float(match.group(1))

        # Pattern: "Python for 5 years"
        pattern2 = re.escape(skill.lower()) + r'\s*(?:for\s*)?(\d+)\+?\s*(?:years?|yrs?)'
        match = re.search(pattern2, context_lower)
        if match:
            return float(match.group(1))

        return None

    def _extract_achievements(self, text: str) -> list[Achievement]:
        """Extract achievements with action verbs and metrics."""
        achievements: list[Achievement] = []

        # Split into sentences
        sentences = re.split(r'[.!?\n]', text)

        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20:
                continue

            # Check if sentence starts with or contains an action verb
            words = sentence.lower().split()
            if not words:
                continue

            action_verb = None
            for word in words[:5]:  # Check first 5 words
                # Remove common leading characters
                clean_word = re.sub(r'^[•\-\*\d\.]+', '', word).strip()
                if clean_word in self.ACTION_VERBS:
                    action_verb = clean_word
                    break

            if action_verb:
                # Extract metrics if present
                metrics = self._extract_metrics(sentence)
                # Categorize achievement
                category = self._categorize_achievement(sentence)

                achievements.append(Achievement(
                    text=sentence,
                    action_verb=action_verb,
                    impact_metrics=metrics,
                    category=category,
                ))

        return achievements[:20]  # Limit to top 20 achievements

    def _extract_metrics(self, text: str) -> Optional[str]:
        """Extract quantifiable metrics from achievement text."""
        patterns = [
            r'(\d+%)',  # Percentages
            r'(\$[\d,]+(?:\.\d+)?[KMB]?)',  # Dollar amounts
            r'(\d+[xX])',  # Multipliers (2x, 10x)
            r'(\d+(?:,\d+)*)\s*(?:users?|customers?|clients?|people|employees)',  # People counts
            r'(\d+(?:,\d+)*)\s*(?:hours?|days?|weeks?|months?)',  # Time savings
            r'by\s+(\d+%?)',  # "by 50%" patterns
        ]

        metrics = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            metrics.extend(matches)

        return ", ".join(metrics) if metrics else None

    def _categorize_achievement(self, text: str) -> Optional[str]:
        """Categorize achievement by type."""
        text_lower = text.lower()

        categories = {
            "revenue": {"revenue", "sales", "profit", "income", "earnings", "deal", "contract"},
            "efficiency": {"reduced", "saved", "optimized", "streamlined", "automated", "faster"},
            "growth": {"grew", "increased", "expanded", "scaled", "doubled", "tripled"},
            "team": {"team", "hired", "mentored", "trained", "led", "managed"},
            "technical": {"built", "developed", "implemented", "architected", "deployed"},
            "customer": {"customer", "client", "user", "satisfaction", "retention", "nps"},
        }

        for category, keywords in categories.items():
            if any(kw in text_lower for kw in keywords):
                return category

        return None

    def _detect_industry(self, text: str) -> Optional[str]:
        """Detect primary industry from resume content."""
        text_lower = text.lower()
        industry_scores: dict[str, int] = {}

        for industry, keywords in self.INDUSTRY_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                industry_scores[industry] = score

        if industry_scores:
            return max(industry_scores, key=industry_scores.get)
        return None

    def _detect_experience_level(self, text: str, result: ResumeData) -> Optional[str]:
        """Detect experience level (entry, mid, senior, executive)."""
        text_lower = text.lower()

        # Check for executive indicators
        executive_keywords = {"ceo", "cto", "cfo", "coo", "chief", "vp ", "vice president",
                              "director", "head of", "partner", "founder"}
        if any(kw in text_lower for kw in executive_keywords):
            return "executive"

        # Check for senior indicators
        senior_keywords = {"senior", "sr.", "lead", "principal", "staff", "architect"}
        if any(kw in text_lower for kw in senior_keywords):
            return "senior"

        # Check years of experience
        years_patterns = [
            r'(\d+)\+?\s*years?\s*(?:of\s*)?experience',
            r'(\d+)\+?\s*years?\s*in\s*the\s*industry',
        ]
        for pattern in years_patterns:
            match = re.search(pattern, text_lower)
            if match:
                years = int(match.group(1))
                if years >= 10:
                    return "senior"
                elif years >= 3:
                    return "mid"
                else:
                    return "entry"

        # Check work experience count
        if result.work_experience:
            if len(result.work_experience) >= 4:
                return "senior"
            elif len(result.work_experience) >= 2:
                return "mid"

        # Check for entry indicators
        entry_keywords = {"entry", "junior", "jr.", "graduate", "intern", "new grad",
                          "recent graduate", "associate"}
        if any(kw in text_lower for kw in entry_keywords):
            return "entry"

        return "mid"  # Default to mid if uncertain

    def _extract_name(self, text: str) -> Optional[str]:
        """Extract candidate name from resume."""
        # Usually the first line or prominently placed
        lines = text.strip().split('\n')

        for line in lines[:5]:
            line = line.strip()
            # Skip empty lines
            if not line:
                continue
            # Skip lines that look like contact info
            if '@' in line or 'http' in line.lower() or 'linkedin' in line.lower():
                continue
            if re.match(r'^[\d\-\(\)\+\s]+$', line):  # Phone number only
                continue
            # Skip pipe-delimited contact lines (e.g., "City | Phone | Email")
            if '|' in line and ('@' in line or re.search(r'\d{3}[-.\s]?\d{3}', line)):
                continue

            # Match name patterns:
            # - "First Last" or "First Middle Last"
            # - Can include common prefixes like "Dr." or suffixes like "Jr."
            # - Allow for names like "Nedzad Joldic" or "Mary Jane Watson"
            name_pattern = r'^(?:Dr\.?\s+)?([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})(?:\s+(?:Jr\.?|Sr\.?|II|III|IV))?$'
            match = re.match(name_pattern, line)
            if match and len(line) < 50:
                return match.group(0).strip()

            # Also accept all-caps names: "NEDZAD JOLDIC"
            if re.match(r'^[A-Z]+(\s+[A-Z]+){1,3}$', line) and len(line) < 50:
                # Convert to title case
                return line.title()

        return None

    def _extract_email(self, text: str) -> Optional[str]:
        """Extract email address."""
        match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
        return match.group(0) if match else None

    def _extract_phone(self, text: str) -> Optional[str]:
        """Extract phone number."""
        patterns = [
            r'\+?1?\s*\(?[0-9]{3}\)?[\s\-\.]*[0-9]{3}[\s\-\.]*[0-9]{4}',
            r'\+?[0-9]{1,3}[\s\-\.]*[0-9]{2,4}[\s\-\.]*[0-9]{3,4}[\s\-\.]*[0-9]{3,4}',
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0).strip()

        return None

    def _extract_linkedin(self, text: str) -> Optional[str]:
        """Extract LinkedIn URL."""
        match = re.search(r'linkedin\.com/in/[\w\-]+', text, re.IGNORECASE)
        return f"https://www.{match.group(0)}" if match else None

    def _extract_github(self, text: str) -> Optional[str]:
        """Extract GitHub URL."""
        match = re.search(r'github\.com/[\w\-]+', text, re.IGNORECASE)
        return f"https://{match.group(0)}" if match else None

    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location from resume contact info."""
        lines = text.strip().split('\n')

        # Look for location patterns in first 10 lines
        for line in lines[:10]:
            line = line.strip()
            if not line:
                continue

            # Skip lines that are just name, email, phone, or URLs
            if '@' in line and '|' not in line:
                continue
            if 'linkedin.com' in line.lower() and '|' not in line:
                continue
            if 'github.com' in line.lower() and '|' not in line:
                continue

            # Look for pipe-delimited contact line (e.g., "Greater NYC | 917-280-8573 | email@...")
            if '|' in line:
                parts = [p.strip() for p in line.split('|')]
                for part in parts:
                    # Skip parts that look like phone, email, or URL
                    if '@' in part:
                        continue
                    if re.search(r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}', part):
                        continue
                    if 'linkedin.com' in part.lower() or 'github.com' in part.lower():
                        continue
                    if 'http' in part.lower() or 'www.' in part.lower():
                        continue
                    # This might be location - check for location patterns
                    # Common patterns: "City, ST", "City, State", "Greater Area", etc.
                    if re.search(r'[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*(?:,\s*[A-Z]{2})?', part):
                        # Make sure it's not too long (likely not a location if very long)
                        if len(part) < 50:
                            return part

            # Look for standalone location patterns
            # Pattern: "City, ST" or "City, State"
            location_match = re.search(r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z]{2})\s*$', line)
            if location_match:
                return location_match.group(1)

            # Pattern: "Greater City Area" or similar
            if line.lower().startswith('greater ') and len(line) < 30:
                return line

        return None

    def _extract_technical_skills(self, text: str) -> list[str]:
        """Extract technical skills mentioned in resume (legacy flat list)."""
        text_lower = text.lower()
        found_skills = []

        # Technical categories to search
        tech_categories = [
            SkillCategory.PROGRAMMING,
            SkillCategory.DATA_SCIENCE,
            SkillCategory.CLOUD_DEVOPS,
            SkillCategory.DATABASES,
            SkillCategory.WEB_DEVELOPMENT,
            SkillCategory.MOBILE,
            SkillCategory.SECURITY,
            SkillCategory.AI_ML,
        ]

        for category in tech_categories:
            for skill in self.SKILL_TAXONOMY.get(category, set()):
                # Handle skills with special characters
                pattern = r'\b' + re.escape(skill) + r'\b'
                if re.search(pattern, text_lower):
                    found_skills.append(skill)

        return list(set(found_skills))

    def _extract_certifications(self, text: str) -> list[str]:
        """Extract certifications."""
        certifications = []

        # Common certification patterns
        cert_patterns = [
            r'(?:certified|certification)[:\s]+([^\n]+)',
            r'(AWS\s+\w+\s+(?:associate|professional|specialty))',
            r'(Azure\s+\w+)',
            r'(Google\s+Cloud\s+\w+)',
            r'(PMP|CISSP|CCNA|CCNP|CKA|CKAD)',
            r'(Scrum\s+Master|Product\s+Owner)',
        ]

        for pattern in cert_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            certifications.extend([m.strip() for m in matches if m])

        return list(set(certifications))[:10]

    def _extract_summary(self, text: str) -> Optional[str]:
        """Extract professional summary section."""
        patterns = [
            r'(?:summary|profile|objective|about)[:\s]*\n+(.+?)(?=\n\s*\n|\n[A-Z])',
            r'^(.+?(?:years?|experience|professional).+?)(?=\n\s*\n)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            if match:
                summary = match.group(1).strip()
                if 50 < len(summary) < 1000:
                    return summary

        return None

    def _extract_work_experience(self, text: str) -> list[WorkExperience]:
        """Extract work experience entries."""
        experiences = []

        # Look for experience section
        exp_section = self._find_section(text, ["experience", "work history", "employment"])
        if not exp_section:
            return experiences

        # Split into individual entries
        # Look for patterns like "Company Name | Title | Date" or similar
        entry_pattern = r'([A-Z][^|•\n]{3,50})\s*[|•]\s*([^|•\n]{3,50})\s*[|•]?\s*(\w+\s+\d{4}\s*[-–]\s*(?:\w+\s+\d{4}|present|current))?'

        matches = re.findall(entry_pattern, exp_section, re.IGNORECASE)

        for match in matches[:5]:  # Limit to 5 entries
            company, title, dates = match
            experiences.append(WorkExperience(
                company=company.strip(),
                title=title.strip(),
                start_date=dates.split('-')[0].strip() if dates and '-' in dates else None,
                end_date=dates.split('-')[-1].strip() if dates and '-' in dates else None,
            ))

        return experiences

    def _extract_education(self, text: str) -> list[Education]:
        """Extract education entries."""
        education = []

        # Look for education section
        edu_section = self._find_section(text, ["education", "academic", "degrees"])
        if not edu_section:
            return education

        # Look for degree patterns
        degree_patterns = [
            r"(bachelor'?s?|master'?s?|ph\.?d\.?|b\.?s\.?|m\.?s\.?|m\.?b\.?a\.?)\s+(?:of\s+)?(?:science\s+)?(?:in\s+)?([^,\n]+)",
        ]

        for pattern in degree_patterns:
            matches = re.findall(pattern, edu_section, re.IGNORECASE)
            for degree, field in matches[:3]:
                education.append(Education(
                    institution="",  # Hard to extract reliably
                    degree=degree.strip(),
                    field_of_study=field.strip(),
                ))

        return education

    def _extract_projects(self, text: str) -> list[dict]:
        """Extract project entries."""
        projects = []

        # Look for projects section
        proj_section = self._find_section(text, ["projects", "portfolio", "personal projects"])
        if not proj_section:
            return projects

        # Simple extraction - look for project names (capitalized phrases)
        lines = proj_section.split('\n')
        current_project = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Check if this looks like a project title
            if re.match(r'^[A-Z][A-Za-z\s\-]+$', line) and len(line) < 50:
                if current_project:
                    projects.append(current_project)
                current_project = {"name": line, "description": ""}
            elif current_project:
                current_project["description"] += " " + line

        if current_project:
            projects.append(current_project)

        return projects[:5]

    def _find_section(self, text: str, section_names: list[str]) -> Optional[str]:
        """Find a section in the resume by header name."""
        for name in section_names:
            pattern = rf'(?:^|\n)\s*{name}\s*\n(.+?)(?=\n\s*(?:education|experience|skills|projects|certifications|references)\s*\n|\Z)'
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(1)
        return None

    async def _llm_enhanced_parse(self, text: str) -> Optional[dict]:
        """Use LLM for enhanced parsing with skill categorization and achievements."""
        # Get list of valid categories for the prompt
        valid_categories = [c.value for c in SkillCategory]
        valid_proficiencies = [p.value for p in ProficiencyLevel]

        prompt = f"""Analyze this resume and extract structured information.

Resume text (first 2000 chars):
{text[:2000]}

Return JSON with the following structure:
{{
    "soft_skills": ["communication", "leadership", ...],
    "additional_skills": ["any technical/domain skill not commonly known", ...],
    "enhanced_skills": [
        {{
            "name": "skill name",
            "category": "one of: {', '.join(valid_categories[:15])}...",
            "proficiency": "one of: {', '.join(valid_proficiencies)}",
            "context": "brief context of how this skill is used"
        }}
    ],
    "achievements": [
        {{
            "text": "the achievement statement",
            "action_verb": "the main action verb (led, developed, increased, etc.)",
            "impact_metrics": "any quantifiable impact (%, $, numbers)",
            "category": "one of: revenue, efficiency, growth, team, technical, customer"
        }}
    ]
}}

Guidelines:
- For enhanced_skills, focus on skills that show expertise or specialization
- For achievements, look for statements with measurable impact
- Proficiency should be inferred from context (years, depth of involvement, role)
- Only include 5-10 most significant enhanced skills
- Only include 3-5 most impactful achievements with metrics"""

        try:
            response = await self.llm.generate(prompt)
            if response and response.text:
                import json
                resp_text = response.text
                start = resp_text.find('{')
                end = resp_text.rfind('}') + 1
                if start >= 0 and end > start:
                    json_text = resp_text[start:end]
                    # Clean up common JSON issues from LLM output
                    json_text = re.sub(r',\s*([}\]])', r'\1', json_text)
                    try:
                        return json.loads(json_text)
                    except json.JSONDecodeError:
                        # Try removing control characters
                        json_text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', json_text)
                        return json.loads(json_text)
        except Exception as e:
            logger.error(f"LLM enhanced parsing error: {e}")

        return None

    def generate_summary(self, resume_data: ResumeData) -> str:
        """Generate a brief summary of the candidate."""
        parts = []

        if resume_data.name:
            parts.append(f"Candidate: {resume_data.name}")

        exp_years = resume_data.years_of_experience()
        if exp_years:
            parts.append(f"Experience: ~{exp_years} years")

        if resume_data.technical_skills:
            top_skills = resume_data.technical_skills[:5]
            parts.append(f"Key skills: {', '.join(top_skills)}")

        if resume_data.education:
            edu = resume_data.education[0]
            parts.append(f"Education: {edu.degree} in {edu.field_of_study or 'N/A'}")

        return " | ".join(parts) if parts else "No summary available"
