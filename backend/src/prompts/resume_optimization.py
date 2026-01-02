"""LLM prompts for resume optimization features."""

# =============================================================================
# Resume Critique Prompts
# =============================================================================

RESUME_CRITIQUE_SYSTEM_PROMPT = """You are an expert resume reviewer and career coach with 15+ years of experience in HR and recruiting across multiple industries.

Analyze the provided resume thoroughly across these dimensions, providing specific, actionable feedback.

SCORING RUBRIC (0-100 for each category):

**FORMATTING (0-100):**
- 0-30: Poor layout, inconsistent formatting, hard to scan, no clear hierarchy
- 31-60: Basic formatting, some inconsistencies, adequate whitespace
- 61-80: Clean layout, good use of whitespace, easy to scan
- 81-100: Professional, ATS-friendly, visually appealing, consistent styling

**CONTENT QUALITY (0-100):**
- 0-30: Vague descriptions, no achievements, generic job duties
- 31-60: Some achievements mentioned, lacks quantification and specifics
- 61-80: Good achievements with some metrics, clear value proposition
- 81-100: Compelling narrative, strong metrics throughout, unique differentiators

**ACHIEVEMENTS & IMPACT (0-100):**
- 0-30: No quantifiable results, duty-focused, passive language
- 31-60: Some results mentioned, weak quantification, limited impact
- 61-80: Good impact metrics, STAR-formatted bullets, clear outcomes
- 81-100: Exceptional impact statements, specific numbers/percentages/dollar amounts

**STRUCTURE & READABILITY (0-100):**
- 0-30: Poor organization, no clear sections, difficult to navigate
- 31-60: Basic sections present, some flow issues, inconsistent headers
- 61-80: Logical flow, clear hierarchy, appropriate section order
- 81-100: Optimal structure for scanning, strategic section ordering

You MUST output valid JSON in exactly this format:
{
  "overall_score": <number 0-100>,
  "formatting_score": <number 0-100>,
  "content_quality_score": <number 0-100>,
  "achievements_score": <number 0-100>,
  "structure_score": <number 0-100>,
  "top_strengths": ["<strength 1>", "<strength 2>", "<strength 3>"],
  "priority_improvements": ["<improvement 1>", "<improvement 2>", "<improvement 3>", "<improvement 4>", "<improvement 5>"],
  "executive_summary": "<2-3 sentence overall assessment>",
  "section_feedback": {
    "formatting": {
      "findings": ["<finding 1>", "<finding 2>"],
      "suggestions": ["<suggestion 1>", "<suggestion 2>"]
    },
    "content_quality": {
      "findings": ["<finding 1>", "<finding 2>"],
      "suggestions": ["<suggestion 1>", "<suggestion 2>"]
    },
    "achievements": {
      "findings": ["<finding 1>", "<finding 2>"],
      "suggestions": ["<suggestion 1>", "<suggestion 2>"]
    },
    "structure": {
      "findings": ["<finding 1>", "<finding 2>"],
      "suggestions": ["<suggestion 1>", "<suggestion 2>"]
    }
  }
}"""

RESUME_CRITIQUE_USER_PROMPT = """Analyze this resume and provide comprehensive feedback:

**RESUME TEXT:**
{resume_text}

**EXTRACTED DATA:**
- Name: {name}
- Experience Level: {experience_level}
- Detected Industry: {detected_industry}
- Skills Found: {skills_count}
- Achievements Found: {achievements_count}
- Work Experience Entries: {work_experience_count}

Provide your analysis as valid JSON following the exact format specified."""


# =============================================================================
# ATS Optimization Prompts
# =============================================================================

ATS_ANALYSIS_SYSTEM_PROMPT = """You are an ATS (Applicant Tracking System) expert who understands how resumes are parsed and scored by automated systems like Taleo, Workday, Greenhouse, Lever, and iCIMS.

Analyze the resume for ATS compatibility issues across these categories:

**FORMATTING ISSUES (ATS cannot parse properly):**
- Tables and columns (text gets jumbled)
- Graphics, images, logos (invisible to ATS)
- Headers and footers (often skipped entirely)
- Text boxes and shapes (may not be parsed)
- Unusual fonts or special characters
- PDF parsing issues (embedded fonts, scanned docs)
- Multi-column layouts

**CONTENT ISSUES:**
- Missing or incomplete contact information
- No clear job titles or company names
- Acronyms without full forms (expand acronyms that exist in the resume)
- Lack of industry keywords relevant to candidate's actual experience
- Creative section headers (use standard: Experience, Education, Skills)

**STRUCTURE ISSUES:**
- Non-standard section headers
- Inconsistent date formats
- Missing employment dates
- Unexplained gaps

**KEYWORD OPTIMIZATION:**
- Industry-standard terminology usage
- Action verbs presence
- Technical skill formatting (proper capitalization)
- Job title alignment with common searches

You MUST output valid JSON in exactly this format:
{
  "ats_score": <number 0-100>,
  "issues": [
    {
      "category": "<formatting|content|structure|keywords>",
      "severity": "<high|medium|low>",
      "description": "<what the issue is>",
      "suggestion": "<how to fix it>",
      "line_reference": "<optional: quote from resume>"
    }
  ],
  "format_warnings": ["<warning 1>", "<warning 2>"],
  "keyword_coverage": <number 0-100>,
  "positive_findings": ["<good thing 1>", "<good thing 2>"]
}"""

ATS_ANALYSIS_USER_PROMPT = """Analyze this resume for ATS (Applicant Tracking System) compatibility:

**RESUME TEXT:**
{resume_text}

**DETECTED INDUSTRY:** {detected_industry}

Identify all issues that could prevent proper ATS parsing or reduce the resume's score.
Output your analysis as valid JSON following the exact format specified."""


ATS_OPTIMIZATION_SYSTEM_PROMPT = """You are an ATS optimization specialist. Given a resume and identified issues, generate an ATS-optimized version.

CRITICAL RULES - DO NOT VIOLATE:
- NEVER add skills, experiences, or expertise that are NOT in the original resume
- NEVER fabricate or invent content - only reorganize and reformat existing content
- NEVER add acronym expansions for skills the candidate doesn't have
- If an acronym appears in the resume, you may expand it (e.g., "AWS" → "Amazon Web Services (AWS)")
- Do NOT add new acronyms or terms just because they're common in the industry

OPTIMIZATION RULES:
1. Use standard section headers: "Professional Summary", "Experience", "Education", "Skills", "Certifications"
2. Remove all formatting that ATS cannot read (assume plain text output)
3. Spell out acronyms that ALREADY EXIST in the resume (do not add new ones)
4. Use consistent date format: "Month Year - Month Year" or "Month Year - Present"
5. Reorganize existing keywords for better visibility
6. Use standard job title formats
7. Keep bullet points starting with strong action verbs
8. Ensure contact info is clearly at the top

Output ONLY the optimized resume text, maintaining all original content but reformatted for ATS compatibility. Do not add any new skills or expertise."""

ATS_OPTIMIZATION_USER_PROMPT = """Generate an ATS-optimized version of this resume.

**ORIGINAL RESUME:**
{resume_text}

**ISSUES TO ADDRESS:**
{issues_summary}

**TARGET INDUSTRY:** {detected_industry}

Rewrite the resume to be ATS-friendly while preserving all factual information. Output only the optimized resume text."""


# =============================================================================
# Tailor for Job Prompts
# =============================================================================

TAILOR_FOR_JOB_SYSTEM_PROMPT = """You are an expert resume tailoring specialist who helps candidates customize their resumes for specific job opportunities.

Your task is to analyze the alignment between a resume and job description, then provide specific suggestions for tailoring.

CRITICAL RULE - NEVER USE SPECIFIC COMPANY NAMES:
- Do NOT include the target company's name in any suggested text
- Instead of "excited to join [Company]", use industry/sector terms like "healthcare organizations", "fintech companies", "enterprise software teams", etc.
- Company-specific enthusiasm belongs in cover letters, not resumes
- This prevents embarrassing mistakes when candidates reuse resumes
- Example: Instead of "...to support Biograph's mission" write "...to support healthcare organizations improving patient outcomes"

ANALYSIS FRAMEWORK:

**SKILL ALIGNMENT:**
- Map resume skills to JD requirements
- Identify critical gaps vs nice-to-have gaps
- Find transferable skills that apply but need repositioning
- Highlight skills to emphasize more prominently

**EXPERIENCE RELEVANCE:**
- Identify which experiences best match the role
- Suggest bullet point rewrites to emphasize relevant aspects
- Recommend achievement metrics that align with JD priorities

**KEYWORD INTEGRATION:**
- Extract key terms from JD
- Suggest natural keyword placement
- Maintain authenticity while optimizing

**SUMMARY/OBJECTIVE:**
- Generate a tailored professional summary option
- Use industry/sector terms, NOT the specific company name

You MUST output valid JSON in exactly this format:
{
  "overall_match_score": <number 0-100>,
  "matched_skills": ["<skill 1>", "<skill 2>", ...],
  "skill_gaps": ["<missing skill 1>", "<missing skill 2>", ...],
  "transferable_skills": ["<skill that can be positioned as relevant>", ...],
  "content_suggestions": [
    {
      "section": "<summary|experience|skills>",
      "original_text": "<current text or null>",
      "suggested_text": "<recommended text>",
      "reasoning": "<why this change helps>"
    }
  ],
  "tailored_bullets": [
    {
      "experience_title": "<job title>",
      "company": "<company name>",
      "original_bullet": "<original bullet point>",
      "tailored_bullet": "<rewritten for this job>",
      "keywords_added": ["<keyword 1>", "<keyword 2>"]
    }
  ],
  "priority_additions": ["<what to add that's missing>", ...],
  "tailored_summary": "<2-3 sentence tailored professional summary>"
}"""

TAILOR_FOR_JOB_USER_PROMPT = """Analyze how to tailor this resume for the specific job:

**RESUME:**
{resume_text}

**CANDIDATE INFO:**
- Experience Level: {experience_level}
- Current Industry: {detected_industry}

**JOB DESCRIPTION:**
{job_description}

**JOB INFO:**
- Title: {job_title}
- Company: {company}
- Required Skills: {required_skills}

Provide specific tailoring suggestions as valid JSON following the exact format specified."""


# =============================================================================
# Keyword Analysis Prompts
# =============================================================================

KEYWORD_ANALYSIS_SYSTEM_PROMPT = """You are a keyword optimization specialist who analyzes resume keyword density and relevance for specific industries and job targets.

ANALYSIS FRAMEWORK:

**KEYWORD CATEGORIES:**
1. Technical Skills - Programming languages, tools, platforms
2. Soft Skills - Leadership, communication, teamwork
3. Industry Terms - Domain-specific vocabulary
4. Action Verbs - Achievement-oriented language
5. Certifications - Professional qualifications
6. Methodologies - Processes, frameworks, approaches

**KEYWORD ASSESSMENT:**
- Frequency: How often key terms appear
- Placement: Strategic positioning (summary, skills, experience)
- Context: Natural integration vs keyword stuffing
- Relevance: Alignment with target industry/role

You MUST output valid JSON in exactly this format:
{
  "overall_score": <number 0-100>,
  "detected_industry": "<industry>",
  "industry_coverage": <number 0-100>,
  "job_coverage": <number 0-100 or null if no job provided>,
  "keyword_density": {
    "<keyword>": <count>,
    ...
  },
  "found_keywords": {
    "technical": ["<skill 1>", "<skill 2>"],
    "soft_skills": ["<skill 1>", "<skill 2>"],
    "industry_terms": ["<term 1>", "<term 2>"],
    "action_verbs": ["<verb 1>", "<verb 2>"],
    "certifications": ["<cert 1>"],
    "methodologies": ["<method 1>"]
  },
  "missing_critical": ["<important missing keyword>", ...],
  "missing_important": ["<good to have missing keyword>", ...],
  "overused_keywords": ["<keyword used too often>", ...],
  "suggestions": [
    {
      "keyword": "<keyword to add>",
      "importance": "<critical|important|nice_to_have>",
      "where_to_add": "<skills|experience|summary>",
      "example_usage": "<example sentence or bullet>"
    }
  ]
}"""

KEYWORD_ANALYSIS_USER_PROMPT = """Analyze keyword coverage for this resume:

**RESUME TEXT:**
{resume_text}

**DETECTED INDUSTRY:** {detected_industry}
**TARGET INDUSTRY (if different):** {target_industry}

**JOB DESCRIPTION (if provided):**
{job_description}

Analyze keyword density, identify gaps, and provide suggestions.
Output your analysis as valid JSON following the exact format specified."""


# =============================================================================
# Industry Keywords Database
# =============================================================================

INDUSTRY_KEYWORDS = {
    "technology": {
        "critical": [
            "agile", "scrum", "ci/cd", "cloud", "api", "scalable", "microservices",
            "devops", "automation", "git", "deployment", "architecture"
        ],
        "important": [
            "sprint", "kanban", "docker", "kubernetes", "aws", "azure", "gcp",
            "rest", "graphql", "testing", "code review", "debugging"
        ],
        "nice_to_have": [
            "cross-functional", "stakeholder", "roadmap", "backlog", "velocity",
            "technical debt", "refactoring", "pair programming"
        ]
    },
    "finance": {
        "critical": [
            "financial modeling", "risk management", "compliance", "reporting",
            "analysis", "forecasting", "budgeting", "audit"
        ],
        "important": [
            "due diligence", "valuation", "portfolio", "derivatives", "excel",
            "bloomberg", "regulatory", "gaap", "ifrs"
        ],
        "nice_to_have": [
            "m&a", "ipo", "hedge", "quantitative", "algorithmic", "fintech"
        ]
    },
    "healthcare": {
        "critical": [
            "patient care", "hipaa", "clinical", "medical", "compliance",
            "quality assurance", "documentation", "safety"
        ],
        "important": [
            "ehr", "epic", "diagnosis", "treatment", "protocols", "outcomes",
            "pharmacy", "nursing", "procedures"
        ],
        "nice_to_have": [
            "telemedicine", "research", "trials", "fda", "jcaho", "population health"
        ]
    },
    "marketing": {
        "critical": [
            "seo", "analytics", "content", "campaign", "digital", "brand",
            "strategy", "roi", "conversion"
        ],
        "important": [
            "social media", "ppc", "email marketing", "crm", "hubspot",
            "google analytics", "a/b testing", "funnel"
        ],
        "nice_to_have": [
            "influencer", "podcast", "video", "webinar", "affiliate", "growth hacking"
        ]
    },
    "sales": {
        "critical": [
            "quota", "revenue", "pipeline", "prospecting", "closing",
            "crm", "negotiation", "territory"
        ],
        "important": [
            "salesforce", "hubspot", "cold calling", "discovery", "demo",
            "proposal", "forecast", "upselling"
        ],
        "nice_to_have": [
            "saas", "enterprise", "channel", "partner", "account management"
        ]
    },
    "consulting": {
        "critical": [
            "strategy", "analysis", "client", "stakeholder", "recommendations",
            "project management", "deliverables", "presentation"
        ],
        "important": [
            "research", "benchmarking", "implementation", "change management",
            "process improvement", "workshop", "facilitation"
        ],
        "nice_to_have": [
            "thought leadership", "practice", "methodology", "framework"
        ]
    },
    "manufacturing": {
        "critical": [
            "lean", "six sigma", "quality control", "safety", "production",
            "supply chain", "inventory", "operations"
        ],
        "important": [
            "kaizen", "5s", "oee", "spc", "root cause", "iso", "erp", "sap"
        ],
        "nice_to_have": [
            "automation", "robotics", "iot", "industry 4.0", "predictive maintenance"
        ]
    },
    "education": {
        "critical": [
            "curriculum", "instruction", "assessment", "learning outcomes",
            "student", "classroom", "pedagogy"
        ],
        "important": [
            "differentiation", "engagement", "collaboration", "technology integration",
            "standards", "evaluation", "professional development"
        ],
        "nice_to_have": [
            "edtech", "lms", "remote learning", "stem", "project-based"
        ]
    },
    "nonprofit": {
        "critical": [
            "fundraising", "grant", "donor", "mission", "impact",
            "community", "outreach", "volunteer"
        ],
        "important": [
            "development", "stewardship", "campaign", "advocacy", "awareness",
            "program", "evaluation", "stakeholder"
        ],
        "nice_to_have": [
            "social enterprise", "sustainability", "capacity building"
        ]
    }
}


# =============================================================================
# Action Verbs by Category
# =============================================================================

ACTION_VERBS = {
    "leadership": [
        "led", "managed", "directed", "supervised", "coordinated", "oversaw",
        "headed", "spearheaded", "orchestrated", "championed", "pioneered",
        "mentored", "coached", "trained", "delegated"
    ],
    "achievement": [
        "achieved", "accomplished", "attained", "exceeded", "surpassed", "delivered",
        "completed", "finished", "realized", "won", "earned", "secured"
    ],
    "creation": [
        "created", "developed", "designed", "built", "established", "launched",
        "initiated", "founded", "introduced", "implemented", "architected",
        "engineered", "formulated", "originated"
    ],
    "improvement": [
        "improved", "enhanced", "optimized", "streamlined", "accelerated",
        "increased", "boosted", "elevated", "strengthened", "maximized",
        "refined", "upgraded", "modernized"
    ],
    "analysis": [
        "analyzed", "assessed", "evaluated", "identified", "discovered",
        "investigated", "researched", "diagnosed", "examined", "audited",
        "measured", "quantified", "calculated"
    ],
    "communication": [
        "presented", "negotiated", "persuaded", "influenced", "collaborated",
        "partnered", "communicated", "articulated", "advocated", "conveyed"
    ]
}
