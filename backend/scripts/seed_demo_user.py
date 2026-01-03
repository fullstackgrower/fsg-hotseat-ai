#!/usr/bin/env python3
"""
Seed script to create a Demo user with sample interview sessions, jobs, and reports.

Usage:
    cd backend
    python scripts/seed_demo_user.py

This will create:
- A "Demo" user profile with a sample resume
- 3 interviewer personas
- 3 job descriptions
- 5 completed interview sessions with performance reports
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path
from random import randint, choice, uniform

# Set up paths for imports (same pattern as run_server.py)
backend_dir = Path(__file__).parent.parent
src_dir = backend_dir / "src"
sys.path.insert(0, str(src_dir))
sys.path.insert(0, str(backend_dir))

from sqlalchemy import select
from src.storage.database import get_session
from src.models import (
    UserProfile,
    InterviewerPersona,
    InterviewSession,
    JobDescription,
    PerformanceReport,
    ResumeVersion,
    ResumeSource,
    SessionStatus,
    SessionPhase,
    generate_uuid,
)
from src.models.transcript import SessionTranscript


# ============================================================================
# Sample Data
# ============================================================================

DEMO_RESUME = """ALEX JOHNSON
San Francisco, CA | alex.johnson@email.com | (555) 123-4567 | linkedin.com/in/alexjohnson

PROFESSIONAL SUMMARY
Experienced Senior Software Engineer with 7+ years of expertise in full-stack development,
distributed systems, and cloud architecture. Proven track record of leading technical initiatives,
mentoring junior developers, and delivering high-impact products. Passionate about building
scalable, maintainable software solutions.

TECHNICAL SKILLS
Languages: Python, TypeScript, JavaScript, Go, Java, SQL
Frameworks: React, Node.js, FastAPI, Django, Express.js
Cloud & DevOps: AWS (EC2, S3, Lambda, RDS), Docker, Kubernetes, Terraform, CI/CD
Databases: PostgreSQL, MongoDB, Redis, Elasticsearch
Tools: Git, GitHub Actions, Datadog, Grafana, Jira

PROFESSIONAL EXPERIENCE

Senior Software Engineer | TechCorp Inc. | San Francisco, CA | 2021 - Present
- Led the redesign of the core API platform, improving response times by 40% and reducing infrastructure costs by $200K annually
- Architected and implemented a real-time notification system serving 2M+ users using WebSockets and Redis pub/sub
- Mentored a team of 4 junior engineers, conducting code reviews and establishing best practices
- Spearheaded the migration from monolithic architecture to microservices, reducing deployment time by 60%

Software Engineer | StartupXYZ | San Francisco, CA | 2019 - 2021
- Built and maintained customer-facing React applications with 99.9% uptime
- Developed RESTful APIs using Python/FastAPI, handling 10K+ requests per minute
- Implemented automated testing pipeline, increasing code coverage from 45% to 85%
- Collaborated with product and design teams to deliver features on tight deadlines

Software Developer | WebAgency Co. | Oakland, CA | 2017 - 2019
- Created responsive web applications for 15+ clients using modern JavaScript frameworks
- Optimized database queries resulting in 50% improvement in page load times
- Participated in agile ceremonies and contributed to sprint planning and retrospectives

EDUCATION
Bachelor of Science in Computer Science | UC Berkeley | 2017
- GPA: 3.7/4.0
- Relevant Coursework: Data Structures, Algorithms, Distributed Systems, Machine Learning

CERTIFICATIONS
- AWS Certified Solutions Architect - Associate (2023)
- Kubernetes Certified Application Developer (2022)

PROJECTS
Open Source Contributions
- Contributor to FastAPI framework (50+ commits)
- Maintainer of popular React component library (2K+ GitHub stars)
"""

DEMO_PERSONAS = [
    {
        "name": "Michael Chen",
        "gender": "male",
        "role": "Senior Engineering Manager",
        "company": "TechCorp",
        "voice_model": "en_US-joe-medium",
        "style_notes": "Focus on system design, leadership, and technical depth. Ask about scaling challenges.",
    },
    {
        "name": "Sarah Williams",
        "gender": "female",
        "role": "Staff Software Engineer",
        "company": "StartupXYZ",
        "voice_model": "en_US-amy-medium",
        "style_notes": "Deep technical questions about architecture and coding practices. Values clean code.",
    },
    {
        "name": "David Park",
        "gender": "male",
        "role": "VP of Engineering",
        "company": "CloudScale",
        "voice_model": "en_US-ryan-medium",
        "style_notes": "Executive perspective. Focus on leadership, strategy, and cross-team collaboration.",
    },
]

DEMO_JOBS = [
    {
        "title": "Senior Software Engineer",
        "company": "Google",
        "seniority_level": "senior",
        "raw_text": """Senior Software Engineer - Google Cloud Platform

About the Role:
We're looking for a Senior Software Engineer to join our Cloud Platform team. You'll be
working on distributed systems that power millions of applications worldwide.

Requirements:
- 5+ years of software development experience
- Strong proficiency in Python, Go, or Java
- Experience with distributed systems and microservices architecture
- Knowledge of cloud platforms (GCP, AWS, or Azure)
- Experience with Kubernetes and containerization
- Strong problem-solving and communication skills

Preferred Qualifications:
- Experience with large-scale data processing
- Contributions to open-source projects
- Experience leading technical projects
- MS or PhD in Computer Science

Responsibilities:
- Design and implement scalable backend services
- Collaborate with cross-functional teams
- Mentor junior engineers
- Participate in on-call rotations
- Drive technical decisions and architecture reviews
""",
        "key_skills": ["Python", "Go", "Java", "Kubernetes", "Distributed Systems", "GCP", "Microservices"],
        "question_themes": ["System Design", "Scalability", "Leadership", "Technical Problem Solving"],
    },
    {
        "title": "Staff Engineer",
        "company": "Stripe",
        "seniority_level": "lead",
        "raw_text": """Staff Engineer - Payments Infrastructure

About Stripe:
Stripe is a financial infrastructure platform for businesses. Millions of companies use Stripe
to accept payments, grow their revenue, and accelerate new business opportunities.

What You'll Do:
- Lead the design and implementation of critical payment processing systems
- Drive technical strategy for the infrastructure team
- Mentor engineers across the organization
- Collaborate with product and business teams on technical decisions

Requirements:
- 8+ years of software engineering experience
- Experience building and scaling distributed systems
- Strong background in reliability engineering and system design
- Excellent communication and leadership skills
- Experience with financial systems or payments (preferred)

Tech Stack:
Ruby, Go, AWS, Kubernetes, PostgreSQL, Redis, Kafka
""",
        "key_skills": ["Ruby", "Go", "AWS", "Kubernetes", "PostgreSQL", "Kafka", "Payments", "Distributed Systems"],
        "question_themes": ["Technical Leadership", "System Reliability", "Architecture", "Cross-team Collaboration"],
    },
    {
        "title": "Software Engineer II",
        "company": "Meta",
        "seniority_level": "mid",
        "raw_text": """Software Engineer II - Instagram

About the Team:
Join the Instagram team to build products that connect billions of people. We're looking for
engineers who are passionate about creating great user experiences at scale.

Minimum Qualifications:
- 3+ years of programming experience
- Experience with mobile or web development
- BS/MS in Computer Science or equivalent
- Experience with React, React Native, or similar frameworks

Preferred Qualifications:
- Experience with iOS or Android development
- Knowledge of GraphQL
- Experience with A/B testing and experimentation
- Performance optimization experience

Responsibilities:
- Build new features for the Instagram app
- Write clean, maintainable code
- Collaborate with designers and product managers
- Participate in code reviews and technical discussions
""",
        "key_skills": ["React", "React Native", "JavaScript", "TypeScript", "GraphQL", "Mobile Development"],
        "question_themes": ["Frontend Development", "User Experience", "Performance", "Collaboration"],
    },
]

# Sample Q&A details for reports
SAMPLE_QA_DETAILS = [
    {
        "question_number": 1,
        "question": "Tell me about yourself and your background.",
        "answer": "I'm a senior software engineer with 7 years of experience, currently at TechCorp where I lead API platform development. I started my career building web applications and gradually moved into distributed systems and cloud architecture. I'm passionate about building scalable solutions and mentoring other engineers.",
        "skipped": False,
        "scores": {"clarity": 85, "relevance": 90, "technical_accuracy": 88, "confidence": 82},
        "feedback": "Good structured introduction covering experience and current role.",
        "suggestion": "Consider adding a specific achievement to make it more memorable.",
    },
    {
        "question_number": 2,
        "question": "Describe a challenging technical problem you solved recently.",
        "answer": "At TechCorp, we had performance issues with our API platform. I analyzed the bottlenecks using profiling tools and found that database queries were the main issue. I implemented caching with Redis and optimized our query patterns, which improved response times by 40% and saved significant infrastructure costs.",
        "skipped": False,
        "scores": {"clarity": 88, "relevance": 92, "technical_accuracy": 90, "confidence": 85},
        "feedback": "Excellent STAR method usage with clear situation, action, and quantified results.",
        "suggestion": "Could elaborate on the specific optimization techniques used.",
    },
    {
        "question_number": 3,
        "question": "How do you approach mentoring junior engineers?",
        "answer": "I believe in a hands-on approach. I pair program with juniors on complex tasks, conduct thorough code reviews with explanations, and hold regular one-on-ones to discuss their growth. I also encourage them to take ownership of small projects to build confidence.",
        "skipped": False,
        "scores": {"clarity": 82, "relevance": 88, "technical_accuracy": 85, "confidence": 80},
        "feedback": "Good practical examples of mentoring activities.",
        "suggestion": "Add a specific success story of someone you mentored.",
    },
    {
        "question_number": 4,
        "question": "How would you design a real-time notification system?",
        "answer": "I'd use WebSockets for real-time connections, with Redis pub/sub for message distribution across servers. The architecture would include a connection manager, message queue for reliability, and fallback to polling for clients that don't support WebSockets. I'd also implement rate limiting and priority queues for different notification types.",
        "skipped": False,
        "scores": {"clarity": 90, "relevance": 95, "technical_accuracy": 92, "confidence": 88},
        "feedback": "Comprehensive system design answer covering key components and considerations.",
        "suggestion": "Consider discussing scalability limits and monitoring.",
    },
    {
        "question_number": 5,
        "question": "Tell me about a time you disagreed with a team decision.",
        "answer": "Our team wanted to adopt a new framework without proper evaluation. I disagreed but instead of just objecting, I proposed we do a quick proof-of-concept comparing both options. The POC revealed performance issues with the new framework. We ended up choosing a different solution that everyone agreed on.",
        "skipped": False,
        "scores": {"clarity": 85, "relevance": 88, "technical_accuracy": 82, "confidence": 84},
        "feedback": "Good example of constructive disagreement with a positive outcome.",
        "suggestion": "Emphasize the collaborative resolution more.",
    },
]


async def seed_demo_user():
    """Create demo user with sample data."""

    async with get_session() as db:
        # Check if Demo user already exists
        existing = await db.execute(
            select(UserProfile).where(UserProfile.name == "Demo")
        )
        if existing.scalar_one_or_none():
            print("Demo user already exists. Skipping seed.")
            print("To reset, delete the Demo profile from the app first.")
            return

        print("Creating Demo user profile...")

        # Create profile
        profile = UserProfile(
            id=generate_uuid(),
            name="Demo",
            resume_text=DEMO_RESUME,
            resume_skills=[
                "Python", "TypeScript", "JavaScript", "Go", "Java", "SQL",
                "React", "Node.js", "FastAPI", "Django",
                "AWS", "Docker", "Kubernetes", "PostgreSQL", "MongoDB", "Redis"
            ],
            preferences={
                "default_duration_minutes": 30,
                "video_enabled": True,
                "theme": "system",
                "target_role": "Senior Software Engineer",
                "experience_level": "senior",
            },
            storage_path="~/.hotseat-ai/profiles/Demo",
        )
        db.add(profile)
        await db.flush()

        # Create default resume version
        resume_version = ResumeVersion(
            id=generate_uuid(),
            profile_id=profile.id,
            name="Original Resume",
            source=ResumeSource.PASTED.value,
            is_default=True,
            raw_text=DEMO_RESUME,
            extracted_skills=profile.resume_skills,
        )
        db.add(resume_version)

        print(f"  Created profile: {profile.name} (ID: {profile.id})")

        # Create personas
        print("Creating interviewer personas...")
        personas = []
        for p_data in DEMO_PERSONAS:
            persona = InterviewerPersona(
                id=generate_uuid(),
                profile_id=profile.id,
                name=p_data["name"],
                gender=p_data["gender"],
                role=p_data["role"],
                company=p_data["company"],
                voice_model=p_data["voice_model"],
                style_notes=p_data["style_notes"],
                is_template=False,
            )
            db.add(persona)
            personas.append(persona)
            print(f"  Created persona: {persona.name} - {persona.role}")

        await db.flush()

        # Create job descriptions
        print("Creating job descriptions...")
        jobs = []
        for j_data in DEMO_JOBS:
            job = JobDescription(
                id=generate_uuid(),
                profile_id=profile.id,
                title=j_data["title"],
                company=j_data["company"],
                seniority_level=j_data["seniority_level"],
                raw_text=j_data["raw_text"],
                key_skills=j_data["key_skills"],
                question_themes=j_data["question_themes"],
                extracted_requirements={
                    "required": j_data["key_skills"][:4],
                    "preferred": j_data["key_skills"][4:],
                    "responsibilities": j_data["question_themes"],
                },
            )
            db.add(job)
            jobs.append(job)
            print(f"  Created job: {job.title} at {job.company}")

        await db.flush()

        # Create interview sessions with reports
        print("Creating interview sessions with reports...")

        session_configs = [
            {"days_ago": 1, "score": 82, "persona_idx": 0, "job_idx": 0, "duration": 25, "mode": "targeted"},
            {"days_ago": 3, "score": 75, "persona_idx": 1, "job_idx": 1, "duration": 30, "mode": "targeted"},
            {"days_ago": 7, "score": 88, "persona_idx": 2, "job_idx": 2, "duration": 20, "mode": "quick_start"},
            {"days_ago": 14, "score": 71, "persona_idx": 0, "job_idx": None, "duration": 30, "mode": "quick_start"},
            {"days_ago": 21, "score": 78, "persona_idx": 1, "job_idx": 0, "duration": 25, "mode": "targeted"},
        ]

        for config in session_configs:
            session_time = datetime.utcnow() - timedelta(days=config["days_ago"])
            end_time = session_time + timedelta(minutes=config["duration"])

            session = InterviewSession(
                id=generate_uuid(),
                profile_id=profile.id,
                persona_id=personas[config["persona_idx"]].id,
                job_description_id=jobs[config["job_idx"]].id if config["job_idx"] is not None else None,
                session_folder=session_time.strftime("%Y-%m-%d_%H%M%S"),
                duration_minutes=config["duration"],
                actual_duration_seconds=config["duration"] * 60 - randint(30, 120),
                phase=SessionPhase.COMPLETED.value,
                status=SessionStatus.COMPLETED.value,
                interview_mode=config["mode"],
                target_role="software_engineer",
                grading_scale="normal",
                started_at=session_time,
                ended_at=end_time,
            )
            db.add(session)
            await db.flush()

            # Create performance report
            base_score = config["score"]
            report = PerformanceReport(
                id=generate_uuid(),
                session_id=session.id,
                overall_score=base_score,
                clarity_score=base_score + randint(-5, 5),
                technical_accuracy_score=base_score + randint(-8, 8),
                confidence_score=base_score + randint(-10, 5),
                relevance_score=base_score + randint(-3, 7),
                communication_score=base_score + randint(-5, 5),
                problem_solving_score=base_score + randint(-8, 8),
                leadership_score=base_score + randint(-10, 10),
                feedback_items=[
                    {
                        "category": "communication",
                        "score": base_score + randint(-5, 5),
                        "feedback": "Clear and structured responses with good examples.",
                        "suggestion": "Consider using more specific metrics when discussing achievements.",
                    },
                    {
                        "category": "technical",
                        "score": base_score + randint(-3, 7),
                        "feedback": "Demonstrated strong technical knowledge in system design.",
                        "suggestion": "Dive deeper into trade-offs when discussing architecture decisions.",
                    },
                    {
                        "category": "behavioral",
                        "score": base_score + randint(-8, 5),
                        "feedback": "Good use of STAR method in behavioral responses.",
                        "suggestion": "Add more emphasis on team collaboration aspects.",
                    },
                ],
                recommendations=[
                    "Practice articulating technical trade-offs more concisely",
                    "Prepare more specific metrics for past achievements",
                    "Work on maintaining consistent energy throughout longer interviews",
                ],
                strengths=[
                    "Strong technical foundation in distributed systems",
                    "Clear communication style",
                    "Good problem-solving approach",
                    "Relevant industry experience",
                ],
                areas_for_improvement=[
                    "Could provide more quantified results",
                    "Occasionally rushed through complex explanations",
                    "Consider pausing before answering to gather thoughts",
                ],
                qa_details=SAMPLE_QA_DETAILS[:randint(3, 5)],
                transcript_summary=f"The candidate demonstrated strong technical skills and communication abilities throughout the {config['duration']}-minute interview. Key discussion topics included system design, past project experiences, and leadership approaches.",
                executive_summary=f"Overall score: {base_score}%. Strong performance with particular strength in technical discussions. Recommended areas for improvement include providing more specific metrics and taking time to structure complex answers.",
                star_analysis={
                    "overall_star_score": base_score + randint(-5, 5),
                    "behavioral_questions_count": 3,
                    "questions": [],
                    "recommendations": ["Continue using STAR method", "Add more specific outcomes"],
                },
                phase_scores={
                    "introduction": {"score": base_score + randint(-5, 10), "feedback": ["Good opening"], "qa_count": 1},
                    "qa": {"score": base_score + randint(-3, 5), "feedback": ["Strong responses"], "qa_count": 4},
                    "closing": {"score": base_score + randint(-5, 5), "feedback": ["Professional wrap-up"], "qa_count": 1},
                },
                generated_at=end_time,
            )
            db.add(report)

            persona_name = personas[config["persona_idx"]].name
            job_info = f" for {jobs[config['job_idx']].company}" if config["job_idx"] is not None else ""
            print(f"  Created session: {config['days_ago']} days ago, score {base_score}%, with {persona_name}{job_info}")

        await db.commit()

        print("\nDemo user seeded successfully!")
        print(f"  Profile: Demo")
        print(f"  Personas: {len(personas)}")
        print(f"  Jobs: {len(jobs)}")
        print(f"  Sessions: {len(session_configs)}")
        print("\nYou can now select the 'Demo' profile in the app to explore the sample data.")


async def main():
    """Main entry point."""
    print("=" * 60)
    print("HotSeatAI Demo User Seed Script")
    print("=" * 60)
    print()

    try:
        await seed_demo_user()
    except Exception as e:
        print(f"\nError seeding demo user: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
