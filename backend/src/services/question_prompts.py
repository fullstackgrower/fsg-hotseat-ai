"""Question templates and prompts for interview question generation.

Contains all prompt templates, scenarios, and constants used by the
QuestionGenerator service for creating interview questions.
"""

import logging

logger = logging.getLogger(__name__)

__all__ = [
    "BEHAVIORAL_TEMPLATES",
    "TECHNICAL_TEMPLATES",
    "SITUATIONAL_TEMPLATES",
    "BEHAVIORAL_SCENARIOS",
    "INDUSTRY_SCENARIOS",
    "PERSONA_ROLE_KEYWORDS",
    "PERSONA_STYLE_WEIGHTS",
]

# Template questions by type
BEHAVIORAL_TEMPLATES = [
    "Tell me about a time when you {scenario}. What was the outcome?",
    "Describe a situation where you had to {scenario}. How did you handle it?",
    "Give me an example of when you {scenario}.",
    "Can you share an experience where you {scenario}?",
]

# Technical/expertise templates (applicable to any domain expertise)
TECHNICAL_TEMPLATES = [
    "How would you approach {concept} in your work?",
    "Explain the key considerations when dealing with {concept}.",
    "What are the best practices for {concept}?",
    "Walk me through how you would handle {scenario}.",
    "How do you stay current with developments in {concept}?",
    "What's your methodology for {concept}?",
]

SITUATIONAL_TEMPLATES = [
    "If you were faced with {scenario}, how would you approach it?",
    "Imagine you're working on a project and {scenario}. What would you do?",
    "How would you handle a situation where {scenario}?",
]

# Common scenarios by skill type (industry-agnostic)
BEHAVIORAL_SCENARIOS: dict[str, list[str]] = {
    "leadership": [
        "led a team through a difficult project",
        "had to motivate team members who were struggling",
        "made an unpopular decision that turned out to be right",
        "had to manage competing priorities across stakeholders",
    ],
    "communication": [
        "had to explain a complex concept to someone unfamiliar with your field",
        "dealt with a miscommunication that affected a project or outcome",
        "had to give critical feedback to a colleague or direct report",
        "presented important information to senior leadership",
    ],
    "problem_solving": [
        "solved a particularly challenging problem in your role",
        "had to find a creative solution with limited resources",
        "identified and resolved an issue that others had overlooked",
        "improved a process or system that wasn't working well",
    ],
    "teamwork": [
        "worked with a difficult team member or stakeholder",
        "had to collaborate across different teams or departments",
        "helped a struggling teammate or colleague succeed",
        "built consensus among people with different viewpoints",
    ],
    "adaptability": [
        "had to quickly learn a new skill, tool, or process",
        "dealt with changing requirements or priorities mid-project",
        "worked on something completely outside your comfort zone",
        "adapted to a significant change in your organization or industry",
    ],
    "customer_focus": [
        "went above and beyond to help a customer or client",
        "handled a difficult customer situation or complaint",
        "identified and addressed an unmet customer need",
    ],
    "decision_making": [
        "had to make a difficult decision with incomplete information",
        "balanced short-term needs against long-term goals",
        "took a calculated risk that paid off",
    ],
}

# Industry-specific behavioral scenarios
INDUSTRY_SCENARIOS: dict[str, dict[str, list[str]]] = {
    "retail": {
        "customer_service": [
            "turned an unhappy customer into a satisfied one",
            "handled a customer complaint about a product or policy",
            "upsold or cross-sold products to increase a transaction",
            "dealt with a long line or rush period while maintaining service quality",
        ],
        "loss_prevention": [
            "noticed and addressed potential theft or fraud",
            "handled a situation involving shoplifting",
            "identified a discrepancy in inventory or cash handling",
        ],
        "merchandising": [
            "improved the display or organization of products",
            "adapted to a last-minute planogram or layout change",
            "managed inventory during a high-demand period or sale",
        ],
        "team_dynamics": [
            "covered for a coworker who called in sick during a busy shift",
            "trained a new team member on store procedures",
            "resolved a scheduling conflict with a colleague",
        ],
    },
    "hospitality": {
        "guest_experience": [
            "went above and beyond to make a guest's stay memorable",
            "handled a guest complaint about their room or service",
            "accommodated a special request on short notice",
            "turned a negative review situation into a positive outcome",
        ],
        "service_recovery": [
            "fixed a mistake made by yourself or a colleague",
            "compensated for something that was unavailable or delayed",
            "dealt with an overbooking or reservation error",
        ],
        "high_pressure": [
            "managed a fully booked restaurant or hotel during peak hours",
            "handled multiple demanding guests at the same time",
            "stayed calm during an unexpected event or emergency",
        ],
        "cultural_sensitivity": [
            "served guests from different cultural backgrounds",
            "adapted your communication style for international guests",
            "handled a dietary or religious accommodation request",
        ],
    },
    "sales": {
        "closing_deals": [
            "closed a particularly difficult or complex sale",
            "overcame multiple objections from a hesitant prospect",
            "salvaged a deal that was about to fall through",
            "exceeded your sales quota or target",
        ],
        "relationship_building": [
            "built a long-term relationship with a key client",
            "won back a client who had gone to a competitor",
            "turned a cold lead into a significant opportunity",
        ],
        "negotiation": [
            "negotiated a win-win outcome with a demanding client",
            "handled a request for a significant discount",
            "navigated a complex multi-stakeholder buying decision",
        ],
        "pipeline_management": [
            "prioritized your leads when you had too many opportunities",
            "recovered from a slow quarter or missed target",
            "balanced prospecting with managing existing accounts",
        ],
    },
    "healthcare": {
        "patient_care": [
            "went above and beyond for a patient's comfort or wellbeing",
            "handled a difficult patient or family member",
            "advocated for a patient when you saw something concerning",
            "provided care to a patient with special needs or considerations",
        ],
        "crisis_response": [
            "responded to a medical emergency or code situation",
            "made a quick decision that impacted patient safety",
            "managed a high-stress situation while maintaining composure",
        ],
        "communication": [
            "explained a complex medical situation to a patient or family",
            "delivered difficult news with compassion",
            "coordinated care with other healthcare providers",
        ],
        "compliance": [
            "caught and prevented a potential medication error",
            "ensured proper documentation under time pressure",
            "handled a HIPAA or privacy concern",
        ],
    },
    "finance": {
        "analysis": [
            "identified an error or discrepancy in financial data",
            "made a recommendation that saved money or increased revenue",
            "presented complex financial information to non-financial stakeholders",
        ],
        "compliance": [
            "ensured adherence to regulations under tight deadlines",
            "identified and escalated a potential compliance issue",
            "balanced business needs with regulatory requirements",
        ],
        "client_service": [
            "helped a client understand a complex financial product or situation",
            "managed client expectations during market volatility",
            "resolved a billing or account discrepancy",
        ],
        "deadline_pressure": [
            "closed the books or completed reporting under extreme time pressure",
            "handled multiple urgent requests during month-end or year-end",
            "managed accuracy while working against a tight deadline",
        ],
    },
    "operations": {
        "process_improvement": [
            "identified and eliminated a bottleneck in a process",
            "implemented a change that improved efficiency",
            "reduced waste or cost in an operation",
        ],
        "supply_chain": [
            "resolved a supplier delay or shortage",
            "managed inventory during unexpected demand changes",
            "negotiated with vendors to improve terms or delivery",
        ],
        "quality_control": [
            "caught a quality issue before it reached customers",
            "implemented a quality improvement that reduced defects",
            "handled a product recall or quality crisis",
        ],
        "safety": [
            "identified and addressed a safety hazard",
            "responded to a workplace accident or near-miss",
            "improved safety procedures in your area",
        ],
    },
    "creative": {
        "design_process": [
            "took a project from concept to completion",
            "incorporated feedback that significantly changed your direction",
            "balanced creative vision with business requirements",
        ],
        "client_collaboration": [
            "managed a client with unclear or changing requirements",
            "presented work that was initially rejected and won them over",
            "educated a client on design principles or best practices",
        ],
        "deadline_creativity": [
            "delivered quality work under a very tight deadline",
            "managed multiple projects with competing priorities",
            "adapted when a project scope changed mid-stream",
        ],
    },
    "legal": {
        "case_management": [
            "managed a complex case with multiple parties or issues",
            "handled a case that took an unexpected turn",
            "prioritized when workload exceeded capacity",
        ],
        "client_relations": [
            "managed client expectations during an uncertain outcome",
            "explained complex legal concepts to a non-legal audience",
            "delivered unwelcome news to a client",
        ],
        "negotiation": [
            "negotiated a favorable settlement or agreement",
            "found common ground between opposing parties",
            "handled a particularly difficult opposing counsel",
        ],
        "ethics": [
            "faced an ethical dilemma and how you resolved it",
            "maintained confidentiality under pressure",
            "balanced client interests with professional obligations",
        ],
    },
    "marketing": {
        "campaign_management": [
            "launched a successful campaign under tight deadlines",
            "pivoted a campaign strategy based on early results",
            "managed a campaign that didn't perform as expected",
        ],
        "data_driven": [
            "used data to make a marketing decision",
            "identified an insight that changed your approach",
            "measured and reported on campaign performance",
        ],
        "cross_functional": [
            "collaborated with sales on a marketing initiative",
            "aligned marketing efforts with product launches",
            "got buy-in from stakeholders for a new idea",
        ],
        "brand": [
            "maintained brand consistency across channels",
            "handled a brand crisis or negative publicity",
            "refreshed or evolved a brand element",
        ],
    },
    "customer_success": {
        "retention": [
            "saved an at-risk account or customer",
            "turned a churning customer into an advocate",
            "identified warning signs before a customer escalated",
        ],
        "onboarding": [
            "successfully onboarded a complex or demanding customer",
            "created or improved an onboarding process",
            "handled a customer who struggled with adoption",
        ],
        "escalation": [
            "de-escalated a frustrated or angry customer",
            "handled an executive escalation",
            "resolved a situation where the customer felt unheard",
        ],
        "growth": [
            "identified an upsell or expansion opportunity",
            "helped a customer realize more value from the product",
            "gathered feedback that led to product improvements",
        ],
    },
}

# Persona role keyword mappings for style detection
# Maps persona style names to lists of keywords that identify that style
PERSONA_ROLE_KEYWORDS: dict[str, list[str]] = {
    "friendly": ["hr", "people", "culture", "talent", "recruiter", "recruiting"],
    "technical": [
        "engineer",
        "technical",
        "developer",
        "architect",
        "programmer",
        "software",
        "devops",
        "sre",
        "qa",
        "data scientist",
        "machine learning",
        "ai ",
    ],
    "challenging": [
        "director",
        "vp",
        "cto",
        "ceo",
        "cfo",
        "coo",
        "chief",
        "president",
        "executive",
        "head of",
    ],
    "sales": [
        "sales",
        "business development",
        "account",
        "revenue",
        "partnerships",
        "bd ",
    ],
    "marketing": [
        "marketing",
        "brand",
        "content",
        "digital",
        "growth",
        "communications",
        "pr ",
        "public relations",
        "social media",
    ],
    "finance": [
        "finance",
        "accounting",
        "financial",
        "banking",
        "investment",
        "analyst",
        "controller",
        "auditor",
        "treasury",
    ],
    "healthcare": [
        "medical",
        "nurse",
        "doctor",
        "healthcare",
        "clinical",
        "patient",
        "hospital",
        "pharmacy",
        "therapist",
        "physician",
        "caregiver",
    ],
    "retail": [
        "retail",
        "store",
        "merchandis",
        "buyer",
        "visual",
        "loss prevention",
        "inventory",
    ],
    "hospitality": [
        "hospitality",
        "hotel",
        "restaurant",
        "food service",
        "front desk",
        "concierge",
        "catering",
        "event",
        "guest",
    ],
    "operations": [
        "operations",
        "logistics",
        "supply chain",
        "manufacturing",
        "warehouse",
        "production",
        "quality",
        "process",
        "facilities",
    ],
    "creative": [
        "design",
        "creative",
        "art",
        "ux",
        "ui",
        "graphic",
        "visual",
        "product design",
        "media",
        "video",
        "animation",
    ],
    "legal": [
        "legal",
        "attorney",
        "lawyer",
        "paralegal",
        "compliance",
        "regulatory",
        "counsel",
        "contract",
    ],
    "product": ["product", "pm ", "product manager", "product owner"],
    "customer_success": [
        "customer success",
        "customer support",
        "support",
        "help desk",
        "service",
    ],
}

# Question type weights by persona style
# Each style maps to question type -> weight (should sum to 1.0)
PERSONA_STYLE_WEIGHTS: dict[str, dict[str, float]] = {
    # HR/Recruiting - focus on culture and soft skills
    "friendly": {
        "behavioral": 0.35,
        "experience": 0.25,
        "cultural_fit": 0.20,
        "technical": 0.15,
        "problem_solving": 0.05,
    },
    # Engineering/Technical - deep technical probing
    "technical": {
        "technical": 0.50,
        "problem_solving": 0.30,
        "experience": 0.10,
        "situational": 0.10,
    },
    # Executive/Leadership - strategic and challenging
    "challenging": {
        "technical": 0.40,
        "problem_solving": 0.25,
        "situational": 0.20,
        "behavioral": 0.10,
        "experience": 0.05,
    },
    # Sales/BD - relationship building and results
    "sales": {
        "behavioral": 0.30,
        "situational": 0.25,
        "experience": 0.25,
        "problem_solving": 0.15,
        "cultural_fit": 0.05,
    },
    # Marketing - creative and analytical balance
    "marketing": {
        "experience": 0.30,
        "behavioral": 0.25,
        "situational": 0.20,
        "problem_solving": 0.15,
        "cultural_fit": 0.10,
    },
    # Finance/Accounting - analytical and detail-oriented
    "finance": {
        "technical": 0.35,
        "situational": 0.25,
        "problem_solving": 0.20,
        "experience": 0.15,
        "behavioral": 0.05,
    },
    # Healthcare - patient care and compliance focused
    "healthcare": {
        "situational": 0.35,
        "behavioral": 0.25,
        "experience": 0.20,
        "problem_solving": 0.15,
        "cultural_fit": 0.05,
    },
    # Retail - customer service and sales focused
    "retail": {
        "situational": 0.30,
        "behavioral": 0.30,
        "experience": 0.20,
        "cultural_fit": 0.15,
        "problem_solving": 0.05,
    },
    # Hospitality - service excellence and guest relations
    "hospitality": {
        "situational": 0.35,
        "behavioral": 0.30,
        "experience": 0.15,
        "cultural_fit": 0.15,
        "problem_solving": 0.05,
    },
    # Operations/Logistics - process and efficiency
    "operations": {
        "problem_solving": 0.30,
        "situational": 0.25,
        "experience": 0.25,
        "technical": 0.15,
        "behavioral": 0.05,
    },
    # Creative/Design - portfolio and process
    "creative": {
        "experience": 0.40,
        "behavioral": 0.20,
        "situational": 0.20,
        "problem_solving": 0.15,
        "cultural_fit": 0.05,
    },
    # Legal - precision and analytical
    "legal": {
        "situational": 0.30,
        "experience": 0.25,
        "problem_solving": 0.25,
        "technical": 0.15,
        "behavioral": 0.05,
    },
    # Product Management - balanced technical and business
    "product": {
        "situational": 0.25,
        "behavioral": 0.25,
        "experience": 0.20,
        "problem_solving": 0.20,
        "technical": 0.10,
    },
    # Customer Success/Support - service and relationship
    "customer_success": {
        "situational": 0.35,
        "behavioral": 0.30,
        "experience": 0.15,
        "problem_solving": 0.15,
        "cultural_fit": 0.05,
    },
    # Default balanced mix
    "balanced": {
        "technical": 0.25,
        "behavioral": 0.25,
        "experience": 0.20,
        "situational": 0.20,
        "cultural_fit": 0.10,
    },
}
