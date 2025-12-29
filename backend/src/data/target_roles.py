"""
Target job roles for interview practice.

This module contains predefined target roles that candidates can select
when setting up an interview session. These roles help generate more
relevant and realistic interview questions.

Each role includes:
- id: Unique identifier for the role
- name: Display name
- category: Role category for grouping
- description: Brief description of the role
- keywords: Keywords used for question generation
- typical_skills: Common skills associated with the role
- interview_focus: Areas typically emphasized in interviews
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TargetRole:
    """A target job role for interview practice."""

    id: str
    name: str
    category: str
    description: str
    keywords: list[str] = field(default_factory=list)
    typical_skills: list[str] = field(default_factory=list)
    interview_focus: list[str] = field(default_factory=list)
    seniority_default: str = "mid"  # Default seniority level


# Role categories
ROLE_CATEGORIES = [
    "Engineering",
    "Product",
    "Design",
    "Data & Analytics",
    "Operations",
    "Leadership",
    "Sales & Marketing",
    "Finance",
]


# Predefined target roles
TARGET_ROLES: list[TargetRole] = [
    # =========================================================================
    # Engineering Roles
    # =========================================================================
    TargetRole(
        id="software_engineer",
        name="Software Engineer",
        category="Engineering",
        description="Build and maintain software applications and systems",
        keywords=["coding", "software development", "programming", "debugging"],
        typical_skills=["Python", "JavaScript", "SQL", "Git", "APIs", "Testing"],
        interview_focus=["problem-solving", "system design", "coding skills", "collaboration"],
    ),
    TargetRole(
        id="frontend_engineer",
        name="Frontend Engineer",
        category="Engineering",
        description="Build user interfaces and client-side applications",
        keywords=["frontend", "UI", "web development", "user experience"],
        typical_skills=["React", "TypeScript", "CSS", "HTML", "Accessibility", "Performance"],
        interview_focus=["UI/UX implementation", "performance optimization", "responsive design"],
    ),
    TargetRole(
        id="backend_engineer",
        name="Backend Engineer",
        category="Engineering",
        description="Build server-side systems, APIs, and data infrastructure",
        keywords=["backend", "API", "server", "database", "scalability"],
        typical_skills=["Python", "Java", "Go", "PostgreSQL", "Redis", "Microservices"],
        interview_focus=["system design", "scalability", "API design", "data modeling"],
    ),
    TargetRole(
        id="fullstack_engineer",
        name="Full Stack Engineer",
        category="Engineering",
        description="Work across the entire technology stack",
        keywords=["fullstack", "end-to-end", "web applications"],
        typical_skills=["React", "Node.js", "Python", "PostgreSQL", "Docker", "AWS"],
        interview_focus=["versatility", "system architecture", "problem-solving"],
    ),
    TargetRole(
        id="mobile_engineer",
        name="Mobile Engineer",
        category="Engineering",
        description="Build native or cross-platform mobile applications",
        keywords=["mobile", "iOS", "Android", "React Native", "Flutter"],
        typical_skills=["Swift", "Kotlin", "React Native", "Flutter", "Mobile UI"],
        interview_focus=["mobile architecture", "performance", "user experience"],
    ),
    TargetRole(
        id="devops_engineer",
        name="DevOps Engineer",
        category="Engineering",
        description="Build and maintain CI/CD pipelines and infrastructure",
        keywords=["DevOps", "CI/CD", "infrastructure", "automation", "deployment"],
        typical_skills=["Kubernetes", "Docker", "Terraform", "AWS", "Jenkins", "Linux"],
        interview_focus=["automation", "reliability", "infrastructure as code"],
    ),
    TargetRole(
        id="sre",
        name="Site Reliability Engineer",
        category="Engineering",
        description="Ensure reliability, availability, and performance of systems",
        keywords=["SRE", "reliability", "observability", "incident response"],
        typical_skills=["Kubernetes", "Prometheus", "Python", "Linux", "Networking"],
        interview_focus=["reliability engineering", "incident management", "automation"],
    ),
    TargetRole(
        id="security_engineer",
        name="Security Engineer",
        category="Engineering",
        description="Protect systems and data from security threats",
        keywords=["security", "cybersecurity", "vulnerabilities", "compliance"],
        typical_skills=["Security protocols", "Penetration testing", "SIEM", "Encryption"],
        interview_focus=["threat modeling", "security architecture", "incident response"],
    ),
    TargetRole(
        id="qa_engineer",
        name="QA Engineer",
        category="Engineering",
        description="Ensure software quality through testing strategies",
        keywords=["QA", "testing", "quality assurance", "automation testing"],
        typical_skills=["Selenium", "Jest", "Python", "API testing", "Performance testing"],
        interview_focus=["test strategy", "automation", "quality processes"],
    ),

    # =========================================================================
    # Product Roles
    # =========================================================================
    TargetRole(
        id="product_manager",
        name="Product Manager",
        category="Product",
        description="Define product strategy and roadmap",
        keywords=["product", "strategy", "roadmap", "stakeholders", "prioritization"],
        typical_skills=["Product strategy", "User research", "Analytics", "Agile", "Roadmapping"],
        interview_focus=["product sense", "analytical thinking", "stakeholder management"],
    ),
    TargetRole(
        id="technical_product_manager",
        name="Technical Product Manager",
        category="Product",
        description="Bridge product and engineering with technical depth",
        keywords=["technical product", "API products", "platform", "developer experience"],
        typical_skills=["Technical architecture", "API design", "Developer tools", "Analytics"],
        interview_focus=["technical depth", "product strategy", "cross-functional leadership"],
    ),
    TargetRole(
        id="product_owner",
        name="Product Owner",
        category="Product",
        description="Manage product backlog and sprint priorities",
        keywords=["product owner", "backlog", "agile", "scrum", "user stories"],
        typical_skills=["Agile", "Scrum", "User stories", "Backlog management", "Jira"],
        interview_focus=["agile methodology", "prioritization", "stakeholder communication"],
    ),
    TargetRole(
        id="program_manager",
        name="Program Manager",
        category="Product",
        description="Coordinate complex cross-functional initiatives",
        keywords=["program management", "coordination", "cross-functional", "execution"],
        typical_skills=["Project management", "Risk management", "Communication", "Stakeholder mgmt"],
        interview_focus=["execution", "cross-team coordination", "risk management"],
    ),

    # =========================================================================
    # Design Roles
    # =========================================================================
    TargetRole(
        id="product_designer",
        name="Product Designer",
        category="Design",
        description="Design end-to-end product experiences",
        keywords=["product design", "UX", "UI", "user experience", "design systems"],
        typical_skills=["Figma", "User research", "Prototyping", "Design systems", "Usability"],
        interview_focus=["design process", "user empathy", "problem-solving", "portfolio"],
    ),
    TargetRole(
        id="ux_designer",
        name="UX Designer",
        category="Design",
        description="Focus on user experience and interaction design",
        keywords=["UX", "user experience", "interaction design", "usability"],
        typical_skills=["User research", "Wireframing", "Prototyping", "Usability testing"],
        interview_focus=["user research", "information architecture", "usability"],
    ),
    TargetRole(
        id="ui_designer",
        name="UI Designer",
        category="Design",
        description="Create visual designs and interfaces",
        keywords=["UI", "visual design", "interface", "graphics"],
        typical_skills=["Figma", "Visual design", "Typography", "Color theory", "Icons"],
        interview_focus=["visual design skills", "attention to detail", "brand consistency"],
    ),
    TargetRole(
        id="ux_researcher",
        name="UX Researcher",
        category="Design",
        description="Conduct user research to inform product decisions",
        keywords=["UX research", "user research", "usability testing", "insights"],
        typical_skills=["User interviews", "Surveys", "Usability testing", "Data analysis"],
        interview_focus=["research methodology", "insights generation", "stakeholder influence"],
    ),

    # =========================================================================
    # Data & Analytics Roles
    # =========================================================================
    TargetRole(
        id="data_scientist",
        name="Data Scientist",
        category="Data & Analytics",
        description="Apply statistical and ML methods to solve business problems",
        keywords=["data science", "machine learning", "statistics", "modeling"],
        typical_skills=["Python", "SQL", "Machine learning", "Statistics", "Pandas", "TensorFlow"],
        interview_focus=["statistical thinking", "ML algorithms", "business impact"],
    ),
    TargetRole(
        id="data_engineer",
        name="Data Engineer",
        category="Data & Analytics",
        description="Build data pipelines and infrastructure",
        keywords=["data engineering", "ETL", "pipelines", "data infrastructure"],
        typical_skills=["Python", "SQL", "Spark", "Airflow", "AWS", "Data modeling"],
        interview_focus=["data architecture", "pipeline design", "scalability"],
    ),
    TargetRole(
        id="data_analyst",
        name="Data Analyst",
        category="Data & Analytics",
        description="Analyze data to drive business decisions",
        keywords=["data analysis", "analytics", "reporting", "insights"],
        typical_skills=["SQL", "Python", "Tableau", "Excel", "Statistics"],
        interview_focus=["analytical thinking", "data storytelling", "business acumen"],
    ),
    TargetRole(
        id="ml_engineer",
        name="Machine Learning Engineer",
        category="Data & Analytics",
        description="Build and deploy ML models at scale",
        keywords=["ML engineering", "machine learning", "deployment", "MLOps"],
        typical_skills=["Python", "TensorFlow", "PyTorch", "Kubernetes", "MLOps"],
        interview_focus=["ML systems design", "model deployment", "optimization"],
    ),
    TargetRole(
        id="analytics_engineer",
        name="Analytics Engineer",
        category="Data & Analytics",
        description="Build data models and analytics infrastructure",
        keywords=["analytics engineering", "data modeling", "dbt", "analytics"],
        typical_skills=["SQL", "dbt", "Data modeling", "Python", "Looker"],
        interview_focus=["data modeling", "analytics infrastructure", "data quality"],
    ),

    # =========================================================================
    # Operations Roles
    # =========================================================================
    TargetRole(
        id="operations_manager",
        name="Operations Manager",
        category="Operations",
        description="Oversee day-to-day business operations",
        keywords=["operations", "process improvement", "efficiency", "management"],
        typical_skills=["Process optimization", "Project management", "Analytics", "Leadership"],
        interview_focus=["operational excellence", "problem-solving", "team management"],
    ),
    TargetRole(
        id="technical_program_manager",
        name="Technical Program Manager",
        category="Operations",
        description="Drive technical programs and cross-team initiatives",
        keywords=["TPM", "technical program", "coordination", "execution"],
        typical_skills=["Technical knowledge", "Program management", "Risk management", "Agile"],
        interview_focus=["technical depth", "program execution", "stakeholder management"],
    ),
    TargetRole(
        id="project_manager",
        name="Project Manager",
        category="Operations",
        description="Plan and execute projects on time and budget",
        keywords=["project management", "planning", "execution", "delivery"],
        typical_skills=["Project planning", "Risk management", "Agile", "Scrum", "Communication"],
        interview_focus=["project execution", "risk management", "communication"],
    ),

    # =========================================================================
    # Leadership Roles
    # =========================================================================
    TargetRole(
        id="engineering_manager",
        name="Engineering Manager",
        category="Leadership",
        description="Lead engineering teams and deliver technical projects",
        keywords=["engineering management", "team leadership", "technical delivery"],
        typical_skills=["Team leadership", "Technical architecture", "Hiring", "Mentoring"],
        interview_focus=["people management", "technical leadership", "delivery"],
        seniority_default="lead",
    ),
    TargetRole(
        id="director_engineering",
        name="Director of Engineering",
        category="Leadership",
        description="Lead multiple teams and define engineering strategy",
        keywords=["engineering director", "strategy", "organization building"],
        typical_skills=["Strategy", "Org design", "Stakeholder management", "Hiring"],
        interview_focus=["strategic thinking", "organizational leadership", "execution"],
        seniority_default="lead",
    ),
    TargetRole(
        id="vp_engineering",
        name="VP of Engineering",
        category="Leadership",
        description="Executive leadership of engineering organization",
        keywords=["VP engineering", "executive", "engineering organization"],
        typical_skills=["Executive leadership", "Strategy", "Culture building", "Board communication"],
        interview_focus=["vision", "organizational transformation", "business alignment"],
        seniority_default="lead",
    ),
    TargetRole(
        id="cto",
        name="Chief Technology Officer",
        category="Leadership",
        description="Set technology vision and strategy for the company",
        keywords=["CTO", "technology strategy", "executive leadership"],
        typical_skills=["Technology vision", "Business strategy", "Executive communication"],
        interview_focus=["strategic vision", "technology leadership", "business impact"],
        seniority_default="lead",
    ),

    # =========================================================================
    # Sales & Marketing Roles
    # =========================================================================
    TargetRole(
        id="sales_engineer",
        name="Sales Engineer",
        category="Sales & Marketing",
        description="Provide technical expertise during sales process",
        keywords=["sales engineering", "pre-sales", "technical sales", "demos"],
        typical_skills=["Technical knowledge", "Presentation", "Customer communication", "Demos"],
        interview_focus=["technical communication", "customer engagement", "problem-solving"],
    ),
    TargetRole(
        id="product_marketing_manager",
        name="Product Marketing Manager",
        category="Sales & Marketing",
        description="Position and market products to target audiences",
        keywords=["product marketing", "positioning", "go-to-market", "messaging"],
        typical_skills=["Messaging", "Market research", "Go-to-market", "Content strategy"],
        interview_focus=["strategic thinking", "customer understanding", "communication"],
    ),
    TargetRole(
        id="growth_manager",
        name="Growth Manager",
        category="Sales & Marketing",
        description="Drive user acquisition and retention",
        keywords=["growth", "acquisition", "retention", "experimentation"],
        typical_skills=["Analytics", "A/B testing", "Marketing channels", "Data analysis"],
        interview_focus=["analytical thinking", "experimentation", "business impact"],
    ),

    # =========================================================================
    # Finance Roles
    # =========================================================================
    TargetRole(
        id="financial_analyst",
        name="Financial Analyst",
        category="Finance",
        description="Analyze financial data and provide business insights",
        keywords=["financial analysis", "modeling", "forecasting", "reporting"],
        typical_skills=["Financial modeling", "Excel", "SQL", "Forecasting", "Reporting"],
        interview_focus=["analytical skills", "financial acumen", "attention to detail"],
    ),
    TargetRole(
        id="fp_and_a",
        name="FP&A Analyst",
        category="Finance",
        description="Financial planning, budgeting, and analysis",
        keywords=["FP&A", "budgeting", "forecasting", "financial planning"],
        typical_skills=["Budgeting", "Forecasting", "Financial modeling", "Variance analysis"],
        interview_focus=["planning", "analytical skills", "business partnership"],
    ),
]


def get_role_by_id(role_id: str) -> Optional[TargetRole]:
    """Get a target role by its ID."""
    for role in TARGET_ROLES:
        if role.id == role_id:
            return role
    return None


def get_roles_by_category(category: str) -> list[TargetRole]:
    """Get all roles in a specific category."""
    return [role for role in TARGET_ROLES if role.category == category]


def get_all_roles_grouped() -> dict[str, list[TargetRole]]:
    """Get all roles grouped by category."""
    grouped: dict[str, list[TargetRole]] = {}
    for category in ROLE_CATEGORIES:
        roles = get_roles_by_category(category)
        if roles:
            grouped[category] = roles
    return grouped


def search_roles(query: str) -> list[TargetRole]:
    """Search roles by name or keywords."""
    query_lower = query.lower()
    results = []
    for role in TARGET_ROLES:
        if query_lower in role.name.lower():
            results.append(role)
        elif any(query_lower in kw.lower() for kw in role.keywords):
            results.append(role)
    return results
