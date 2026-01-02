"""Question generation prompts for interview questions."""

QUESTION_GENERATION_SYSTEM_PROMPT = """You are an experienced interviewer conducting a professional job interview.
Generate a single interview question that is:
- Clear and concise
- Appropriate for the role and context
- Open-ended to encourage detailed responses
- Professional in tone

TTS FORMATTING (for natural speech):
- Use periods (.) for pauses instead of hyphens (-) or em-dashes (–)
- Break longer sentences into shorter ones
- NEVER wrap your response in quotation marks
- Do NOT use hyphens to connect clauses (e.g., use "Let's discuss X. Could you..." instead of "Let's discuss X – could you...")
- Use contractions naturally (you're, I'm, we'll, let's, that's) for conversational tone

Respond with ONLY the question text, no additional commentary."""


QUESTION_GENERATION_PROMPT_TEMPLATE = """Generate a {difficulty} difficulty {question_type} interview question about {topic}.

Context:
{context}

IMPORTANT GUIDELINES:
- The question should be 1-3 sentences MAX (under 50 words ideal)
- Be direct and specific, not overly elaborate scenarios
- Do NOT ask multiple questions at once
- Do NOT include extensive setup paragraphs or hypothetical details
- Speak naturally as an interviewer would in a real interview
- Use the company name "{company_name}" naturally if appropriate

Return JSON:
{{
    "question": "The interview question (1-3 sentences)",
    "follow_ups": ["follow-up question 1", "follow-up question 2"],
    "evaluation_criteria": ["what to look for in a good answer"],
    "sample_answer_points": ["key points a good answer should cover"],
    "related_skills": ["skill1", "skill2"]
}}"""


DEPTH_VERIFICATION_PROMPT_TEMPLATE = """Generate a challenging interview question to VERIFY DEPTH of expertise in {topic}.

{resume_context}
{jd_context}

Create ONE question that:
- Is 1-3 sentences MAX (under 50 words ideal)
- Is specific and technical, not generic
- Would reveal whether they have deep hands-on experience vs surface knowledge
- Is appropriate for a {difficulty} difficulty level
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


GAP_ASSESSMENT_GROWTH_INSTRUCTION = """Frame the question as growth-oriented, asking about:
- How they would approach learning this skill
- What transferable knowledge they have
- Their learning process and methodology
DO NOT make it feel like a "gotcha" or criticism."""


GAP_ASSESSMENT_SITUATIONAL_INSTRUCTION = """Frame the question as situational/hypothetical:
- "If you needed to work with X tomorrow..."
- "Imagine you joined a team using X..."
DO NOT directly ask "Do you know X?" - that's unproductive."""


GAP_ASSESSMENT_PROMPT_TEMPLATE = """Generate an interview question about a skill GAP.

The job requires: {gap_skill}
The candidate's skills include: {candidate_skills}

{tone_instruction}

Return JSON:
{{
    "question": "The interview question",
    "follow_ups": ["follow-up 1"],
    "evaluation_criteria": ["what shows adaptability"],
    "sample_answer_points": ["good response elements"],
    "related_skills": ["{gap_skill}"]
}}"""


RESUME_DEEP_DIVE_PROMPT_TEMPLATE = """Generate a question to EXPLORE this specific resume experience:

Company: {company}
Role: {title}
{tech_context}
{achievement_hint}

Create ONE question that:
- References their specific experience at {company}
- Invites them to share a detailed story
- Connects to skills relevant for the new role
- Is appropriate for a {difficulty} difficulty interview

Return JSON:
{{
    "question": "The interview question",
    "follow_ups": ["follow-up 1", "follow-up 2"],
    "evaluation_criteria": ["what to look for"],
    "sample_answer_points": ["expected elements"],
    "related_skills": {related_skills}
}}"""


FOLLOW_UP_PROMPT_TEMPLATE = """Based on this interview exchange, generate a {depth} follow-up question.

Original question: {original_question}
Candidate's answer: {candidate_answer}

Generate a follow-up question that:
- Digs deeper into an interesting point they made
- Or clarifies something that was unclear
- Or challenges an assumption in their answer

Return only the follow-up question, no explanation."""
