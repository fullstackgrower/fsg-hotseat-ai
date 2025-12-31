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
    "Healthcare",
    "Retail",
    "Hospitality",
    "Legal",
    "Human Resources",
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
    TargetRole(
        id="accountant",
        name="Accountant",
        category="Finance",
        description="Manage financial records and ensure compliance",
        keywords=["accounting", "bookkeeping", "auditing", "compliance"],
        typical_skills=["GAAP", "QuickBooks", "Excel", "Tax preparation", "Reconciliation"],
        interview_focus=["attention to detail", "regulatory knowledge", "integrity"],
    ),
    TargetRole(
        id="investment_banker",
        name="Investment Banker",
        category="Finance",
        description="Advise on mergers, acquisitions, and capital raising",
        keywords=["investment banking", "M&A", "IPO", "capital markets"],
        typical_skills=["Financial modeling", "Valuation", "Due diligence", "Pitchbooks", "Deal execution"],
        interview_focus=["analytical skills", "deal experience", "market knowledge"],
    ),
    TargetRole(
        id="risk_analyst",
        name="Risk Analyst",
        category="Finance",
        description="Identify and assess financial and operational risks",
        keywords=["risk management", "risk assessment", "compliance", "controls"],
        typical_skills=["Risk modeling", "Regulatory compliance", "Data analysis", "Reporting"],
        interview_focus=["analytical thinking", "regulatory knowledge", "problem identification"],
    ),

    # =========================================================================
    # Healthcare Roles
    # =========================================================================
    TargetRole(
        id="registered_nurse",
        name="Registered Nurse",
        category="Healthcare",
        description="Provide patient care and coordinate treatment plans",
        keywords=["nursing", "patient care", "clinical", "RN"],
        typical_skills=["Patient assessment", "Medication administration", "EMR", "Critical thinking", "Communication"],
        interview_focus=["clinical competency", "patient empathy", "teamwork", "stress management"],
    ),
    TargetRole(
        id="physician",
        name="Physician",
        category="Healthcare",
        description="Diagnose and treat patients, lead medical teams",
        keywords=["doctor", "medicine", "diagnosis", "treatment", "MD"],
        typical_skills=["Clinical diagnosis", "Treatment planning", "Patient communication", "Medical documentation"],
        interview_focus=["clinical judgment", "communication", "ethics", "leadership"],
        seniority_default="lead",
    ),
    TargetRole(
        id="healthcare_administrator",
        name="Healthcare Administrator",
        category="Healthcare",
        description="Manage healthcare facilities and operations",
        keywords=["healthcare management", "hospital administration", "operations"],
        typical_skills=["Healthcare regulations", "Budgeting", "Staff management", "Quality improvement"],
        interview_focus=["operational efficiency", "regulatory compliance", "leadership"],
    ),
    TargetRole(
        id="medical_technologist",
        name="Medical Technologist",
        category="Healthcare",
        description="Perform laboratory tests and analyze results",
        keywords=["lab technician", "clinical laboratory", "diagnostics"],
        typical_skills=["Laboratory procedures", "Quality control", "Data analysis", "Medical equipment"],
        interview_focus=["technical accuracy", "attention to detail", "problem-solving"],
    ),
    TargetRole(
        id="pharmacist",
        name="Pharmacist",
        category="Healthcare",
        description="Dispense medications and provide drug therapy guidance",
        keywords=["pharmacy", "medications", "drug interactions", "patient counseling"],
        typical_skills=["Pharmacology", "Drug interactions", "Patient counseling", "Inventory management"],
        interview_focus=["clinical knowledge", "patient safety", "attention to detail"],
    ),
    TargetRole(
        id="physical_therapist",
        name="Physical Therapist",
        category="Healthcare",
        description="Help patients recover mobility and manage pain",
        keywords=["physical therapy", "rehabilitation", "mobility", "PT"],
        typical_skills=["Patient assessment", "Treatment planning", "Manual therapy", "Exercise prescription"],
        interview_focus=["clinical skills", "patient motivation", "treatment outcomes"],
    ),

    # =========================================================================
    # Retail Roles
    # =========================================================================
    TargetRole(
        id="store_manager",
        name="Store Manager",
        category="Retail",
        description="Oversee daily store operations and staff",
        keywords=["retail management", "store operations", "sales", "customer service"],
        typical_skills=["Team leadership", "Inventory management", "Sales targets", "Customer service", "P&L management"],
        interview_focus=["leadership", "sales performance", "problem-solving", "customer focus"],
    ),
    TargetRole(
        id="retail_buyer",
        name="Retail Buyer",
        category="Retail",
        description="Select and purchase merchandise for retail stores",
        keywords=["buying", "merchandising", "vendor management", "inventory"],
        typical_skills=["Trend analysis", "Vendor negotiation", "Inventory planning", "Market research"],
        interview_focus=["analytical skills", "negotiation", "market awareness"],
    ),
    TargetRole(
        id="visual_merchandiser",
        name="Visual Merchandiser",
        category="Retail",
        description="Create compelling store displays and layouts",
        keywords=["visual merchandising", "store display", "retail design"],
        typical_skills=["Display design", "Brand guidelines", "Space planning", "Trend awareness"],
        interview_focus=["creativity", "brand understanding", "attention to detail"],
    ),
    TargetRole(
        id="ecommerce_manager",
        name="E-commerce Manager",
        category="Retail",
        description="Manage online retail operations and digital sales",
        keywords=["ecommerce", "online retail", "digital commerce", "web sales"],
        typical_skills=["E-commerce platforms", "Digital marketing", "Analytics", "UX optimization", "Inventory systems"],
        interview_focus=["digital strategy", "conversion optimization", "technical proficiency"],
    ),
    TargetRole(
        id="loss_prevention_manager",
        name="Loss Prevention Manager",
        category="Retail",
        description="Protect assets and reduce shrinkage",
        keywords=["loss prevention", "security", "shrinkage", "asset protection"],
        typical_skills=["Security systems", "Investigation", "Training", "Policy development"],
        interview_focus=["analytical skills", "integrity", "leadership"],
    ),

    # =========================================================================
    # Hospitality Roles
    # =========================================================================
    TargetRole(
        id="hotel_general_manager",
        name="Hotel General Manager",
        category="Hospitality",
        description="Oversee all hotel operations and guest experience",
        keywords=["hotel management", "hospitality", "guest services", "operations"],
        typical_skills=["Revenue management", "Staff leadership", "Guest relations", "P&L management", "Quality standards"],
        interview_focus=["leadership", "guest satisfaction", "operational excellence"],
        seniority_default="lead",
    ),
    TargetRole(
        id="front_desk_manager",
        name="Front Desk Manager",
        category="Hospitality",
        description="Manage front desk operations and guest check-in/out",
        keywords=["front desk", "reception", "guest services", "reservations"],
        typical_skills=["PMS systems", "Customer service", "Team management", "Problem resolution"],
        interview_focus=["customer service", "multitasking", "conflict resolution"],
    ),
    TargetRole(
        id="restaurant_manager",
        name="Restaurant Manager",
        category="Hospitality",
        description="Manage restaurant operations, staff, and guest experience",
        keywords=["restaurant management", "food service", "dining", "F&B"],
        typical_skills=["F&B operations", "Staff scheduling", "Cost control", "Guest relations", "Health compliance"],
        interview_focus=["leadership", "customer service", "operational efficiency"],
    ),
    TargetRole(
        id="event_coordinator",
        name="Event Coordinator",
        category="Hospitality",
        description="Plan and execute events and conferences",
        keywords=["event planning", "conferences", "banquets", "coordination"],
        typical_skills=["Event planning", "Vendor management", "Budget management", "Client relations"],
        interview_focus=["organization", "problem-solving", "client communication"],
    ),
    TargetRole(
        id="executive_chef",
        name="Executive Chef",
        category="Hospitality",
        description="Lead kitchen operations and menu development",
        keywords=["culinary", "kitchen management", "chef", "food preparation"],
        typical_skills=["Culinary arts", "Menu development", "Kitchen management", "Food safety", "Cost control"],
        interview_focus=["culinary creativity", "leadership", "operational management"],
        seniority_default="lead",
    ),
    TargetRole(
        id="concierge",
        name="Concierge",
        category="Hospitality",
        description="Provide personalized guest services and recommendations",
        keywords=["concierge", "guest services", "recommendations", "VIP"],
        typical_skills=["Local knowledge", "Customer service", "Problem-solving", "Communication"],
        interview_focus=["service excellence", "resourcefulness", "communication"],
    ),

    # =========================================================================
    # Legal Roles
    # =========================================================================
    TargetRole(
        id="corporate_lawyer",
        name="Corporate Lawyer",
        category="Legal",
        description="Advise on corporate transactions and compliance",
        keywords=["corporate law", "M&A", "contracts", "compliance"],
        typical_skills=["Contract drafting", "Due diligence", "Regulatory compliance", "Negotiation"],
        interview_focus=["legal reasoning", "attention to detail", "business acumen"],
    ),
    TargetRole(
        id="paralegal",
        name="Paralegal",
        category="Legal",
        description="Support attorneys with legal research and documentation",
        keywords=["paralegal", "legal assistant", "research", "documentation"],
        typical_skills=["Legal research", "Document preparation", "Case management", "E-discovery"],
        interview_focus=["attention to detail", "organization", "research skills"],
    ),
    TargetRole(
        id="compliance_officer",
        name="Compliance Officer",
        category="Legal",
        description="Ensure organizational compliance with laws and regulations",
        keywords=["compliance", "regulatory", "risk", "governance"],
        typical_skills=["Regulatory knowledge", "Policy development", "Risk assessment", "Training"],
        interview_focus=["regulatory expertise", "integrity", "communication"],
    ),
    TargetRole(
        id="contracts_manager",
        name="Contracts Manager",
        category="Legal",
        description="Manage contract lifecycle and negotiations",
        keywords=["contracts", "negotiation", "vendor management", "procurement"],
        typical_skills=["Contract negotiation", "Risk analysis", "Vendor management", "Legal documentation"],
        interview_focus=["negotiation skills", "attention to detail", "stakeholder management"],
    ),

    # =========================================================================
    # Human Resources Roles
    # =========================================================================
    TargetRole(
        id="hr_manager",
        name="HR Manager",
        category="Human Resources",
        description="Oversee HR operations and employee relations",
        keywords=["HR", "human resources", "employee relations", "people operations"],
        typical_skills=["Employee relations", "Policy development", "HRIS", "Compliance", "Performance management"],
        interview_focus=["people skills", "conflict resolution", "organizational development"],
    ),
    TargetRole(
        id="recruiter",
        name="Recruiter",
        category="Human Resources",
        description="Source, screen, and hire talent",
        keywords=["recruiting", "talent acquisition", "hiring", "sourcing"],
        typical_skills=["Sourcing", "Interviewing", "ATS", "Employer branding", "Negotiation"],
        interview_focus=["candidate assessment", "communication", "pipeline management"],
    ),
    TargetRole(
        id="hr_business_partner",
        name="HR Business Partner",
        category="Human Resources",
        description="Align HR strategy with business objectives",
        keywords=["HRBP", "strategic HR", "business partnership", "talent strategy"],
        typical_skills=["Strategic planning", "Change management", "Coaching", "Analytics"],
        interview_focus=["business acumen", "strategic thinking", "influence"],
    ),
    TargetRole(
        id="compensation_analyst",
        name="Compensation Analyst",
        category="Human Resources",
        description="Design and analyze compensation programs",
        keywords=["compensation", "benefits", "salary", "total rewards"],
        typical_skills=["Salary benchmarking", "Data analysis", "Excel", "HRIS", "Market research"],
        interview_focus=["analytical skills", "market knowledge", "attention to detail"],
    ),
    TargetRole(
        id="learning_development_manager",
        name="Learning & Development Manager",
        category="Human Resources",
        description="Design and deliver employee training programs",
        keywords=["L&D", "training", "development", "learning"],
        typical_skills=["Instructional design", "LMS", "Facilitation", "Needs assessment"],
        interview_focus=["program design", "facilitation skills", "impact measurement"],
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
