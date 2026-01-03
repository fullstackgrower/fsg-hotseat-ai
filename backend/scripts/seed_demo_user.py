#!/usr/bin/env python3
"""
Seed script to create a Demo user with sample interview sessions, jobs, and reports.

Usage:
    cd backend
    python scripts/seed_demo_user.py

This will create:
- A "Demo" user profile with a sample resume
- 3 interviewer personas
- 3 job descriptions with skill match analysis
- 6 job applications with activity tracking (various statuses)
- Multiple resume versions (original, ATS-optimized, tailored for each job)
- 5 completed interview sessions with full performance reports and transcripts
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
    JobApplication,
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

# ATS-optimized version of the resume
ATS_OPTIMIZED_RESUME = """ALEX JOHNSON
Senior Software Engineer
San Francisco, CA | alex.johnson@email.com | (555) 123-4567 | linkedin.com/in/alexjohnson

PROFESSIONAL SUMMARY
Results-driven Senior Software Engineer with 7+ years of experience in full-stack development, distributed systems, cloud architecture, and technical leadership. Expertise in Python, TypeScript, Go, and Java with proven success in designing scalable microservices, optimizing system performance, and mentoring engineering teams. AWS Certified Solutions Architect with hands-on Kubernetes experience.

CORE COMPETENCIES
- Programming Languages: Python, TypeScript, JavaScript, Go, Java, SQL
- Web Frameworks: React, Node.js, FastAPI, Django, Express.js
- Cloud Platforms: AWS (EC2, S3, Lambda, RDS, CloudFormation), GCP
- DevOps & Infrastructure: Docker, Kubernetes, Terraform, CI/CD, GitHub Actions
- Databases: PostgreSQL, MongoDB, Redis, Elasticsearch
- System Design: Microservices Architecture, Distributed Systems, Event-Driven Architecture
- Methodologies: Agile, Scrum, Test-Driven Development, Code Review

PROFESSIONAL EXPERIENCE

Senior Software Engineer
TechCorp Inc. | San Francisco, CA | January 2021 - Present

- Redesigned core API platform architecture, achieving 40% improvement in response times and $200K annual infrastructure cost savings
- Architected real-time notification system using WebSockets and Redis pub/sub, serving 2M+ active users
- Led migration from monolithic to microservices architecture, reducing deployment time by 60%
- Mentored team of 4 junior engineers through code reviews, pair programming, and technical guidance
- Established engineering best practices and coding standards adopted across 3 development teams

Software Engineer
StartupXYZ | San Francisco, CA | June 2019 - December 2020

- Developed and maintained React-based customer applications with 99.9% uptime SLA
- Built RESTful APIs using Python/FastAPI, processing 10,000+ requests per minute
- Increased test coverage from 45% to 85% through automated testing pipeline implementation
- Collaborated cross-functionally with product and design teams on feature delivery

Software Developer
WebAgency Co. | Oakland, CA | May 2017 - May 2019

- Delivered responsive web applications for 15+ enterprise clients
- Optimized database queries, improving page load performance by 50%
- Contributed to agile sprint planning and retrospectives

EDUCATION

Bachelor of Science in Computer Science
University of California, Berkeley | 2017
GPA: 3.7/4.0

CERTIFICATIONS

- AWS Certified Solutions Architect - Associate (2023)
- Kubernetes Certified Application Developer (CKAD) (2022)

TECHNICAL PROJECTS

Open Source Contributions
- FastAPI Framework Contributor: 50+ commits to core framework
- React Component Library Maintainer: 2,000+ GitHub stars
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
        "skill_match": {
            "matched_skills": ["Python", "Java", "Kubernetes", "Distributed Systems", "Microservices", "AWS"],
            "matched_percentage": 78.5,
            "gap_skills": ["Go", "GCP"],
            "extra_skills": ["React", "TypeScript", "FastAPI", "MongoDB"],
        },
        "tailored_resume": """ALEX JOHNSON
Senior Software Engineer | Cloud & Distributed Systems Expert
San Francisco, CA | alex.johnson@email.com | (555) 123-4567 | linkedin.com/in/alexjohnson

PROFESSIONAL SUMMARY
Senior Software Engineer with 7+ years of experience specializing in distributed systems, cloud architecture, and backend development. Proven expertise in Python and Java with extensive Kubernetes experience. Track record of designing scalable microservices serving millions of users. AWS Certified with strong foundation in cloud-native development.

TECHNICAL SKILLS
Languages: Python, Java, TypeScript, JavaScript, Go (learning), SQL
Cloud & Infrastructure: AWS (EC2, S3, Lambda, RDS), Docker, Kubernetes, Terraform
Distributed Systems: Microservices Architecture, Event-Driven Design, Message Queues
Databases: PostgreSQL, Redis, MongoDB, Elasticsearch
DevOps: CI/CD, GitHub Actions, Infrastructure as Code, Monitoring (Datadog, Grafana)

RELEVANT EXPERIENCE

Senior Software Engineer | TechCorp Inc. | 2021 - Present
- Architected microservices platform processing 10M+ daily requests with 99.99% uptime
- Led migration from monolith to Kubernetes-orchestrated microservices, reducing deployment time by 60%
- Designed real-time notification system using Redis pub/sub serving 2M+ concurrent users
- Reduced infrastructure costs by $200K annually through performance optimization
- Mentored 4 engineers on distributed systems best practices and cloud architecture

Software Engineer | StartupXYZ | 2019 - 2021
- Built Python/FastAPI backend services handling 10K+ requests per minute
- Implemented automated testing increasing coverage from 45% to 85%
- Collaborated with cross-functional teams on product feature delivery

EDUCATION
B.S. Computer Science, UC Berkeley (GPA: 3.7/4.0)

CERTIFICATIONS
- AWS Certified Solutions Architect - Associate (2023)
- Kubernetes Certified Application Developer (2022)

OPEN SOURCE
- FastAPI Framework Contributor (50+ commits)
- Distributed systems blog with 5K+ monthly readers
""",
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
        "skill_match": {
            "matched_skills": ["AWS", "Kubernetes", "PostgreSQL", "Redis", "Distributed Systems"],
            "matched_percentage": 62.5,
            "gap_skills": ["Ruby", "Go", "Kafka", "Payments"],
            "extra_skills": ["Python", "React", "TypeScript", "FastAPI"],
        },
        "tailored_resume": """ALEX JOHNSON
Staff Software Engineer | Infrastructure & Reliability
San Francisco, CA | alex.johnson@email.com | (555) 123-4567 | linkedin.com/in/alexjohnson

PROFESSIONAL SUMMARY
Technical leader with 7+ years of experience building reliable, high-scale distributed systems. Expertise in infrastructure engineering, system design, and cross-functional collaboration. Proven ability to drive technical strategy while mentoring engineering teams. Strong foundation in AWS, Kubernetes, and database technologies with interest in payments infrastructure.

TECHNICAL EXPERTISE
Infrastructure: AWS (EC2, S3, Lambda, RDS), Kubernetes, Docker, Terraform
Languages: Python, TypeScript, Java, SQL (eager to learn Ruby and Go)
Databases: PostgreSQL, Redis, MongoDB, Elasticsearch
System Design: Microservices, Event-Driven Architecture, High Availability Systems
Leadership: Technical Strategy, Mentorship, Code Review, Architecture Reviews

LEADERSHIP EXPERIENCE

Senior Software Engineer | TechCorp Inc. | 2021 - Present
- Led architecture decisions for platform serving 2M+ users with 99.99% reliability
- Drove technical strategy for API platform redesign, improving performance by 40%
- Mentored team of 4 engineers, establishing coding standards adopted across organization
- Collaborated with product and business stakeholders on technical roadmap
- Reduced infrastructure costs by $200K through optimization initiatives

Software Engineer | StartupXYZ | 2019 - 2021
- Built high-throughput APIs processing 10K+ requests per minute
- Implemented reliability improvements achieving 99.9% uptime SLA
- Cross-functional collaboration with product and design teams

SYSTEM RELIABILITY ACHIEVEMENTS
- Designed real-time notification system with Redis pub/sub at scale
- Migrated monolith to microservices reducing deployment incidents by 75%
- Established monitoring and alerting practices using Datadog and Grafana

EDUCATION & CERTIFICATIONS
B.S. Computer Science, UC Berkeley
AWS Certified Solutions Architect | Kubernetes Certified (CKAD)
""",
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
        "skill_match": {
            "matched_skills": ["React", "JavaScript", "TypeScript"],
            "matched_percentage": 85.0,
            "gap_skills": ["React Native", "GraphQL", "Mobile Development"],
            "extra_skills": ["Python", "FastAPI", "Kubernetes", "AWS"],
        },
        "tailored_resume": """ALEX JOHNSON
Software Engineer | React & Frontend Specialist
San Francisco, CA | alex.johnson@email.com | (555) 123-4567 | linkedin.com/in/alexjohnson

PROFESSIONAL SUMMARY
Software Engineer with 7+ years of experience and strong expertise in React and frontend development. Passionate about creating exceptional user experiences at scale. Experience building customer-facing applications with 99.9% uptime serving millions of users. Open source contributor with popular React component library.

FRONTEND EXPERTISE
Languages: JavaScript, TypeScript, Python, SQL
Frameworks: React, React Native (learning), Node.js, Express.js
UI/UX: Responsive Design, Performance Optimization, Accessibility
Testing: Jest, React Testing Library, Cypress
Tools: Git, GitHub Actions, Webpack, Vite

RELEVANT EXPERIENCE

Senior Software Engineer | TechCorp Inc. | 2021 - Present
- Built React-based internal tools used by 500+ employees daily
- Implemented real-time UI updates using WebSockets for notification system
- Conducted code reviews focused on frontend best practices and clean code
- Collaborated with design team on component library standardization

Software Engineer | StartupXYZ | 2019 - 2021
- Developed customer-facing React applications with 99.9% uptime
- Optimized frontend performance reducing load times by 35%
- Collaborated closely with product managers and designers on feature delivery
- Implemented A/B testing framework for feature experimentation

Software Developer | WebAgency Co. | 2017 - 2019
- Created responsive web applications for 15+ enterprise clients
- Built reusable React component library used across multiple projects

OPEN SOURCE & COMMUNITY
- React Component Library Maintainer: 2,000+ GitHub stars
- Active contributor to React ecosystem projects
- Technical blog covering React patterns and best practices

EDUCATION
B.S. Computer Science, UC Berkeley (GPA: 3.7/4.0)
""",
    },
]

# Sample interview transcripts
SAMPLE_TRANSCRIPTS = [
    # Session 1 - Google interview (high score)
    [
        {"speaker": "interviewer", "text": "Good morning! Thanks for joining us today. I'm Michael, a Senior Engineering Manager at Google Cloud. Before we dive in, could you tell me a bit about yourself?"},
        {"speaker": "candidate", "text": "Good morning Michael, thank you for having me. I'm Alex, a Senior Software Engineer with about 7 years of experience. I'm currently at TechCorp where I lead our API platform development. My background is primarily in distributed systems and cloud architecture, and I'm really excited about the opportunity to work on Google Cloud Platform."},
        {"speaker": "interviewer", "text": "That's great background. Let's talk about system design. How would you approach designing a distributed cache system that needs to handle millions of requests per second?"},
        {"speaker": "candidate", "text": "Great question. I'd start by understanding the access patterns - read-heavy versus write-heavy, and the consistency requirements. For a read-heavy system, I'd likely use a distributed cache like Redis Cluster with consistent hashing for data distribution. We'd need replication for fault tolerance, and I'd implement a cache-aside pattern where the application checks the cache first, then falls back to the database. For write operations, I'd consider write-through or write-behind caching depending on consistency needs. I've implemented similar systems at TechCorp where we achieved sub-millisecond response times for 90% of requests."},
        {"speaker": "interviewer", "text": "Excellent breakdown. How would you handle cache invalidation in this system?"},
        {"speaker": "candidate", "text": "Cache invalidation is definitely one of the harder problems. I'd implement a TTL-based expiration as a baseline, but for more immediate consistency, I'd use event-driven invalidation. When data changes in the primary store, we'd publish an event to a message queue like Kafka, and cache nodes would subscribe to invalidate their local copies. For cross-region scenarios, I'd consider a hierarchical approach with local and global invalidation. At TechCorp, we reduced cache inconsistency incidents by 90% after implementing this pattern."},
        {"speaker": "interviewer", "text": "Now let's discuss leadership. Tell me about a time you had to mentor a struggling team member."},
        {"speaker": "candidate", "text": "Last year, I worked with a junior engineer who was having trouble with our codebase complexity. Instead of just assigning simpler tasks, I set up regular pair programming sessions where we'd work through challenging problems together. I also created a documentation wiki for our system architecture, which helped the whole team. Within three months, this engineer was confidently taking on complex features independently and even started helping onboard other new team members. It taught me that investing time upfront in mentorship pays dividends."},
        {"speaker": "interviewer", "text": "That's a great example. We're running low on time - do you have any questions for me about the role or team?"},
        {"speaker": "candidate", "text": "Yes, I'd love to know more about the team's current technical challenges. What's the most complex distributed systems problem you're currently working on?"},
    ],
    # Session 2 - Stripe interview (medium score)
    [
        {"speaker": "interviewer", "text": "Hi there! I'm Sarah, a Staff Engineer at Stripe. Thanks for taking the time to chat today. Can you start by giving me an overview of your background?"},
        {"speaker": "candidate", "text": "Hi Sarah, great to meet you. I'm Alex, currently a Senior Software Engineer at TechCorp. I've been in the industry for about 7 years, focusing mainly on backend systems and API development. I'm really interested in Stripe because of the technical challenges around payments infrastructure."},
        {"speaker": "interviewer", "text": "Payments definitely has unique challenges. Tell me about a time you had to design a system with strict reliability requirements."},
        {"speaker": "candidate", "text": "At TechCorp, I designed our notification system which needed high reliability since it handles critical alerts. We implemented... let me think... we used Redis for the pub/sub layer with persistence enabled. We also added a fallback mechanism where if real-time delivery fails, messages go to a retry queue. We achieved 99.9% delivery rate, though I think we could have done better with more redundancy."},
        {"speaker": "interviewer", "text": "What would you do differently if you could redesign it?"},
        {"speaker": "candidate", "text": "I'd probably add more geographic redundancy. We had issues when our primary data center had problems. I'd also implement better idempotency handling - we had some duplicate notifications early on that we had to address reactively."},
        {"speaker": "interviewer", "text": "How do you approach learning new technologies? I noticed you don't have Ruby experience, which is part of our stack."},
        {"speaker": "candidate", "text": "I'm actually really eager to learn Ruby. I've picked up new languages before - I learned Go recently for a side project. My approach is usually to build something practical, read well-written codebases, and pair with experienced developers. I find that my strong fundamentals in Python and general programming concepts transfer well to new languages."},
        {"speaker": "interviewer", "text": "That's fair. Any questions for me about Stripe's engineering culture?"},
        {"speaker": "candidate", "text": "Yes, I'm curious about how Stripe handles incident response and post-mortems. What does that process look like for the payments team?"},
    ],
    # Session 3 - Meta interview (highest score)
    [
        {"speaker": "interviewer", "text": "Welcome! I'm David, VP of Engineering. We're excited to learn more about you. Please tell me about your journey as an engineer."},
        {"speaker": "candidate", "text": "Thank you David. I started my career at a small web agency where I learned the fundamentals of web development. From there, I joined StartupXYZ where I really grew as an engineer, working on React applications at scale. Now at TechCorp, I've moved into more of a technical leadership role, architecting systems and mentoring junior engineers. Throughout my career, I've been passionate about building products that users love and fostering collaborative engineering cultures."},
        {"speaker": "interviewer", "text": "That's a nice progression. At Meta, user experience is paramount. How do you think about performance optimization in frontend applications?"},
        {"speaker": "candidate", "text": "Performance is really about understanding the user's perspective. I start by measuring - using tools like Lighthouse, Core Web Vitals, and custom metrics for business-critical interactions. Then I prioritize based on impact. Common wins include code splitting to reduce initial bundle size, lazy loading for below-the-fold content, and optimizing re-renders in React with useMemo and useCallback. At StartupXYZ, we reduced Time to Interactive by 40% through these techniques. But I also believe in setting performance budgets upfront and making them part of CI/CD so we don't regress."},
        {"speaker": "interviewer", "text": "Excellent systematic approach. How do you collaborate with designers and product managers?"},
        {"speaker": "candidate", "text": "I believe engineering, design, and product should be partners throughout the entire process, not just at handoffs. I like to be involved early in ideation to flag technical constraints and opportunities. During development, I share work-in-progress frequently to get feedback. I've also found that building strong relationships outside of project work helps - understanding designers' and PMs' perspectives makes collaboration much smoother. At TechCorp, I started cross-functional lunch sessions where we discuss upcoming features, which has significantly improved our alignment."},
        {"speaker": "interviewer", "text": "You've mentioned mentoring. How do you create an environment where engineers can grow?"},
        {"speaker": "candidate", "text": "Growth happens when people feel safe to take risks and learn from failures. I try to create psychological safety by being open about my own mistakes and learnings. Practically, I pair junior engineers with stretch assignments that push them just beyond their comfort zone, while providing support. Regular one-on-ones focus on their career goals, not just project status. I also advocate for their visibility - making sure their contributions are recognized in team meetings and reviews. Seeing engineers I've mentored grow into senior roles and start mentoring others is honestly the most rewarding part of my job."},
        {"speaker": "interviewer", "text": "That's a thoughtful approach. What questions do you have about Meta's culture or the Instagram team?"},
        {"speaker": "candidate", "text": "I'd love to understand how Instagram balances moving fast with maintaining quality and reliability at your scale. How does the team approach that tension?"},
    ],
    # Session 4 - Quick start practice (lower score)
    [
        {"speaker": "interviewer", "text": "Hello, let's begin our practice session. Please introduce yourself."},
        {"speaker": "candidate", "text": "Hi, I'm Alex. I work as a software engineer. I have experience with Python and JavaScript."},
        {"speaker": "interviewer", "text": "Tell me about a challenging project you worked on."},
        {"speaker": "candidate", "text": "Umm, we had a project where we needed to improve performance. I worked on caching and it helped. The response times got better after we added Redis."},
        {"speaker": "interviewer", "text": "Can you elaborate on the specific improvements and how you measured them?"},
        {"speaker": "candidate", "text": "We tracked response times before and after. They went down by like 40 percent I think. We used some monitoring tools to see the difference."},
        {"speaker": "interviewer", "text": "How do you handle disagreements with teammates?"},
        {"speaker": "candidate", "text": "I try to listen to their perspective and find common ground. Usually we can work it out by discussing the pros and cons."},
        {"speaker": "interviewer", "text": "Do you have any questions for me?"},
        {"speaker": "candidate", "text": "Not really, I think we covered everything."},
    ],
    # Session 5 - Google targeted (good score)
    [
        {"speaker": "interviewer", "text": "Good afternoon! I'm Sarah from the Cloud team. Let's start with your background."},
        {"speaker": "candidate", "text": "Good afternoon Sarah. I'm Alex Johnson, a Senior Software Engineer with 7 years of experience. Currently I'm at TechCorp where I focus on API platform development and distributed systems. I'm particularly interested in Google Cloud because I've been working with cloud technologies throughout my career and want to work at a larger scale."},
        {"speaker": "interviewer", "text": "Great. Can you walk me through how you would design a rate limiting system for a large-scale API?"},
        {"speaker": "candidate", "text": "For a rate limiting system, I'd consider several approaches depending on the requirements. For simplicity, a token bucket algorithm works well - each client gets a bucket that refills at a constant rate. For distributed systems, I'd use Redis to store the token counts with atomic operations for thread safety. The key considerations are: choosing the right granularity (per user, per API key, per IP), handling burst traffic, and ensuring the rate limiter itself doesn't become a bottleneck. We'd also need to return proper headers so clients know their limit status."},
        {"speaker": "interviewer", "text": "How would you handle the distributed nature - making sure rate limits are consistent across multiple servers?"},
        {"speaker": "candidate", "text": "That's the tricky part. With a centralized Redis store, we get consistency but add latency and a single point of failure. An alternative is sliding window counters with eventual consistency - each server tracks locally and syncs periodically. For most use cases, slight over-allowance is acceptable. At TechCorp, we used a hybrid approach where critical limits went through Redis and less critical ones used local counters with periodic sync."},
        {"speaker": "interviewer", "text": "Tell me about your experience with Kubernetes."},
        {"speaker": "candidate", "text": "I've been working with Kubernetes for about 3 years. At TechCorp, I led our migration from EC2 instances to EKS. I've configured deployments, services, ingress controllers, and handled autoscaling with HPA. I'm also CKAD certified. One interesting challenge was setting up proper resource limits - we had some noisy neighbor issues initially that we solved through better resource quotas and pod priority classes."},
        {"speaker": "interviewer", "text": "What draws you specifically to working on cloud infrastructure?"},
        {"speaker": "candidate", "text": "I love the scale and the impact. When you're building infrastructure, you're enabling thousands of developers and millions of end users. There's also constant evolution in this space - new services, new patterns, new challenges. I find that intellectually stimulating. Plus, I enjoy the operational aspects - there's something satisfying about building systems that are resilient and self-healing."},
    ],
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

# Sample job applications data
SAMPLE_APPLICATIONS = [
    {
        "company": "Google",
        "role": "Senior Software Engineer",
        "status": "interview",
        "days_ago": 5,
        "source": "LinkedIn",
        "location": "Mountain View, CA",
        "salary_range": "$180k - $250k",
        "job_posting_url": "https://careers.google.com/jobs/12345",
        "contact_name": "Michael Chen",
        "contact_email": "recruiting@google.com",
        "notes": "Had initial phone screen, moving to onsite interviews.",
        "job_idx": 0,  # Link to Google job
        "activities": [
            {"type": "applied", "description": "Submitted application through LinkedIn", "days_ago": 5},
            {"type": "email", "description": "Received confirmation email from recruiter", "days_ago": 4},
            {"type": "call", "description": "30-minute phone screen with recruiter", "days_ago": 2},
            {"type": "interview", "description": "Scheduled onsite for next week", "days_ago": 1},
        ],
    },
    {
        "company": "Stripe",
        "role": "Staff Engineer",
        "status": "screening",
        "days_ago": 10,
        "source": "Company Website",
        "location": "San Francisco, CA",
        "salary_range": "$200k - $300k",
        "job_posting_url": "https://stripe.com/jobs/staff-engineer",
        "contact_name": "Sarah Williams",
        "contact_email": "careers@stripe.com",
        "notes": "Waiting to hear back about technical screen scheduling.",
        "job_idx": 1,  # Link to Stripe job
        "activities": [
            {"type": "applied", "description": "Applied through Stripe careers page", "days_ago": 10},
            {"type": "email", "description": "Received acknowledgment, application under review", "days_ago": 8},
        ],
    },
    {
        "company": "Meta",
        "role": "Software Engineer II",
        "status": "applied",
        "days_ago": 3,
        "source": "Referral",
        "location": "Menlo Park, CA",
        "salary_range": "$170k - $220k",
        "job_posting_url": "https://metacareers.com/instagram",
        "contact_name": "David Park",
        "notes": "Referred by former colleague. Waiting to hear back.",
        "job_idx": 2,  # Link to Meta job
        "activities": [
            {"type": "note", "description": "Got referral from Alex at Meta", "days_ago": 4},
            {"type": "applied", "description": "Submitted application with referral code", "days_ago": 3},
        ],
    },
    {
        "company": "Anthropic",
        "role": "Backend Engineer",
        "status": "saved",
        "days_ago": 0,
        "source": "Hacker News",
        "location": "San Francisco, CA (Remote OK)",
        "salary_range": "$180k - $280k",
        "notes": "Interesting AI safety company. Need to tailor resume before applying.",
        "job_idx": None,
        "activities": [],
    },
    {
        "company": "Databricks",
        "role": "Senior Software Engineer",
        "status": "offer",
        "days_ago": 30,
        "source": "Recruiter Outreach",
        "location": "San Francisco, CA",
        "salary_range": "$185k - $230k",
        "salary_expectations": "$220k base + equity",
        "contact_name": "Jennifer Lee",
        "contact_email": "jennifer.lee@databricks.com",
        "notes": "Received offer! Negotiating salary and start date.",
        "job_idx": None,
        "activities": [
            {"type": "email", "description": "Recruiter reached out on LinkedIn", "days_ago": 30},
            {"type": "call", "description": "Initial call with recruiter", "days_ago": 28},
            {"type": "interview", "description": "Technical phone screen", "days_ago": 21},
            {"type": "interview", "description": "Virtual onsite (4 rounds)", "days_ago": 14},
            {"type": "offer", "description": "Received verbal offer!", "days_ago": 3},
            {"type": "note", "description": "Negotiating for higher base salary", "days_ago": 1},
        ],
    },
    {
        "company": "Coinbase",
        "role": "Staff Software Engineer",
        "status": "rejected",
        "days_ago": 45,
        "source": "LinkedIn",
        "location": "Remote",
        "salary_range": "$200k - $280k",
        "notes": "Rejected after final round. Feedback: wanted more crypto/web3 experience.",
        "job_idx": None,
        "activities": [
            {"type": "applied", "description": "Applied via LinkedIn Easy Apply", "days_ago": 45},
            {"type": "interview", "description": "Phone screen with hiring manager", "days_ago": 38},
            {"type": "interview", "description": "Technical assessment", "days_ago": 31},
            {"type": "interview", "description": "Final round panel interviews", "days_ago": 24},
            {"type": "email", "description": "Received rejection email", "days_ago": 20},
        ],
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

        # Create job descriptions with skill match cache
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
                skill_match_cache=j_data.get("skill_match"),
            )
            db.add(job)
            jobs.append(job)
            print(f"  Created job: {job.title} at {job.company}")

        await db.flush()

        # Create resume versions
        print("Creating resume versions...")

        # Original resume
        original_resume = ResumeVersion(
            id=generate_uuid(),
            profile_id=profile.id,
            name="Original Resume",
            source=ResumeSource.PASTED.value,
            is_default=False,
            raw_text=DEMO_RESUME,
            extracted_skills=profile.resume_skills,
        )
        db.add(original_resume)
        print("  Created: Original Resume")

        # ATS-optimized resume (set as default)
        ats_resume = ResumeVersion(
            id=generate_uuid(),
            profile_id=profile.id,
            name="ATS Optimized",
            source=ResumeSource.ATS_OPTIMIZED.value,
            is_default=True,
            raw_text=ATS_OPTIMIZED_RESUME,
            extracted_skills=profile.resume_skills + ["Microservices Architecture", "Event-Driven Architecture", "High Availability"],
        )
        db.add(ats_resume)
        print("  Created: ATS Optimized (default)")

        # Tailored resumes for each job
        for i, job in enumerate(jobs):
            j_data = DEMO_JOBS[i]
            tailored_resume = ResumeVersion(
                id=generate_uuid(),
                profile_id=profile.id,
                name=f"Tailored for {job.company}",
                source=ResumeSource.TAILORED.value,
                is_default=False,
                job_description_id=job.id,
                raw_text=j_data.get("tailored_resume", DEMO_RESUME),
                extracted_skills=j_data["key_skills"],
            )
            db.add(tailored_resume)
            print(f"  Created: Tailored for {job.company}")

        await db.flush()

        # Create job applications
        print("Creating job applications...")
        for app_data in SAMPLE_APPLICATIONS:
            app_time = datetime.utcnow() - timedelta(days=app_data["days_ago"])

            # Build activities list with proper dates and IDs
            activities = []
            for act in app_data.get("activities", []):
                act_time = datetime.utcnow() - timedelta(days=act["days_ago"])
                activities.append({
                    "id": generate_uuid(),
                    "date": act_time.strftime("%Y-%m-%d"),
                    "type": act["type"],
                    "description": act["description"],
                })

            application = JobApplication(
                id=generate_uuid(),
                profile_id=profile.id,
                job_description_id=jobs[app_data["job_idx"]].id if app_data.get("job_idx") is not None else None,
                company=app_data["company"],
                company_url=app_data.get("company_url"),
                role=app_data["role"],
                status=app_data["status"],
                applied_date=app_time.strftime("%Y-%m-%d") if app_data["status"] != "saved" else None,
                source=app_data.get("source"),
                location=app_data.get("location"),
                salary_range=app_data.get("salary_range"),
                salary_expectations=app_data.get("salary_expectations"),
                job_posting_url=app_data.get("job_posting_url"),
                contact_name=app_data.get("contact_name"),
                contact_email=app_data.get("contact_email"),
                notes=app_data.get("notes"),
                activities=activities,
            )
            db.add(application)
            print(f"  Created application: {application.company} - {application.role} ({application.status})")

        await db.flush()

        # Create interview sessions with reports and transcripts
        print("Creating interview sessions with reports...")

        session_configs = [
            {"days_ago": 1, "score": 85, "persona_idx": 0, "job_idx": 0, "duration": 25, "mode": "targeted", "transcript_idx": 0},
            {"days_ago": 3, "score": 72, "persona_idx": 1, "job_idx": 1, "duration": 30, "mode": "targeted", "transcript_idx": 1},
            {"days_ago": 7, "score": 91, "persona_idx": 2, "job_idx": 2, "duration": 20, "mode": "quick_start", "transcript_idx": 2},
            {"days_ago": 14, "score": 65, "persona_idx": 0, "job_idx": None, "duration": 30, "mode": "quick_start", "transcript_idx": 3},
            {"days_ago": 21, "score": 79, "persona_idx": 1, "job_idx": 0, "duration": 25, "mode": "targeted", "transcript_idx": 4},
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

            # Create transcript
            transcript_data = SAMPLE_TRANSCRIPTS[config["transcript_idx"]]
            transcript_entries = []
            for i, entry in enumerate(transcript_data):
                entry_time = session_time + timedelta(minutes=i * 3)
                transcript_entries.append({
                    "id": generate_uuid(),
                    "timestamp": entry_time.isoformat() + "Z",
                    "speaker": entry["speaker"],
                    "text": entry["text"],
                    "is_final": True,
                    "confidence": uniform(0.92, 0.99) if entry["speaker"] == "candidate" else None,
                })

            transcript = SessionTranscript(
                id=generate_uuid(),
                session_id=session.id,
                entries=transcript_entries,
            )
            db.add(transcript)

            # Create performance report
            base_score = config["score"]
            report = PerformanceReport(
                id=generate_uuid(),
                session_id=session.id,
                overall_score=base_score,
                clarity_score=min(100, max(0, base_score + randint(-5, 8))),
                technical_accuracy_score=min(100, max(0, base_score + randint(-8, 10))),
                confidence_score=min(100, max(0, base_score + randint(-10, 5))),
                relevance_score=min(100, max(0, base_score + randint(-3, 7))),
                communication_score=min(100, max(0, base_score + randint(-5, 8))),
                problem_solving_score=min(100, max(0, base_score + randint(-8, 10))),
                leadership_score=min(100, max(0, base_score + randint(-10, 10))),
                feedback_items=[
                    {
                        "category": "communication",
                        "score": min(100, max(0, base_score + randint(-5, 5))),
                        "feedback": "Clear and structured responses with good examples." if base_score > 75 else "Responses could be more structured and detailed.",
                        "suggestion": "Consider using more specific metrics when discussing achievements." if base_score > 75 else "Practice using the STAR method for behavioral questions.",
                    },
                    {
                        "category": "technical",
                        "score": min(100, max(0, base_score + randint(-3, 7))),
                        "feedback": "Demonstrated strong technical knowledge in system design." if base_score > 75 else "Technical explanations need more depth.",
                        "suggestion": "Dive deeper into trade-offs when discussing architecture decisions." if base_score > 75 else "Prepare more detailed technical examples from your experience.",
                    },
                    {
                        "category": "behavioral",
                        "score": min(100, max(0, base_score + randint(-8, 5))),
                        "feedback": "Good use of STAR method in behavioral responses." if base_score > 75 else "Behavioral answers lack specific outcomes.",
                        "suggestion": "Add more emphasis on team collaboration aspects." if base_score > 75 else "Focus on quantifying the impact of your actions.",
                    },
                ],
                recommendations=[
                    "Practice articulating technical trade-offs more concisely",
                    "Prepare more specific metrics for past achievements",
                    "Work on maintaining consistent energy throughout longer interviews",
                ] if base_score > 75 else [
                    "Structure answers using the STAR method consistently",
                    "Prepare 5-7 strong examples from past experience",
                    "Practice speaking more slowly and deliberately",
                    "Research the company and role more thoroughly before interviews",
                ],
                strengths=[
                    "Strong technical foundation in distributed systems",
                    "Clear communication style",
                    "Good problem-solving approach",
                    "Relevant industry experience",
                ] if base_score > 75 else [
                    "Relevant technical background",
                    "Willing to learn and grow",
                ],
                areas_for_improvement=[
                    "Could provide more quantified results",
                    "Occasionally rushed through complex explanations",
                    "Consider pausing before answering to gather thoughts",
                ] if base_score > 75 else [
                    "Need more structured responses",
                    "Should provide more specific examples",
                    "Work on technical depth in answers",
                    "Practice answering questions more confidently",
                ],
                qa_details=SAMPLE_QA_DETAILS[:randint(3, 5)],
                transcript_summary=f"The candidate demonstrated {'strong' if base_score > 75 else 'developing'} technical skills and communication abilities throughout the {config['duration']}-minute interview. Key discussion topics included system design, past project experiences, and {'leadership approaches' if base_score > 75 else 'technical fundamentals'}.",
                executive_summary=f"Overall score: {base_score}%. {'Strong' if base_score > 75 else 'Moderate'} performance with {'particular strength in technical discussions' if base_score > 75 else 'room for improvement in structured responses'}. Recommended areas for improvement include {'providing more specific metrics and taking time to structure complex answers' if base_score > 75 else 'practicing STAR method and preparing more detailed examples'}.",
                star_analysis={
                    "overall_star_score": min(100, max(0, base_score + randint(-5, 5))),
                    "behavioral_questions_count": 3,
                    "questions": [],
                    "recommendations": ["Continue using STAR method", "Add more specific outcomes"] if base_score > 75 else ["Practice STAR method consistently", "Focus on quantifiable results"],
                },
                phase_scores={
                    "introduction": {"score": min(100, max(0, base_score + randint(-5, 10))), "feedback": ["Good opening" if base_score > 75 else "Could be more engaging"], "qa_count": 1},
                    "qa": {"score": min(100, max(0, base_score + randint(-3, 5))), "feedback": ["Strong responses" if base_score > 75 else "Need more depth"], "qa_count": 4},
                    "closing": {"score": min(100, max(0, base_score + randint(-5, 5))), "feedback": ["Professional wrap-up" if base_score > 75 else "Asked good questions"], "qa_count": 1},
                },
                generated_at=end_time,
            )
            db.add(report)

            persona_name = personas[config["persona_idx"]].name
            job_info = f" for {jobs[config['job_idx']].company}" if config["job_idx"] is not None else ""
            print(f"  Created session: {config['days_ago']} days ago, score {base_score}%, with {persona_name}{job_info}")

        await db.commit()

        print("\n" + "=" * 60)
        print("Demo user seeded successfully!")
        print("=" * 60)
        print(f"\n  Profile: Demo")
        print(f"  Personas: {len(personas)}")
        print(f"  Jobs: {len(jobs)}")
        print(f"  Applications: {len(SAMPLE_APPLICATIONS)} (with activity tracking)")
        print(f"  Resume Versions: {2 + len(jobs)} (Original, ATS Optimized, + tailored for each job)")
        print(f"  Sessions: {len(session_configs)} (with transcripts and reports)")
        print("\nYou can now select the 'Demo' profile in the app to explore:")
        print("  - Job applications tracking (Jobs > Applications)")
        print("  - Resume optimization (Jobs > Resumes/Optimizations)")
        print("  - Session feedback and reports (Reports page)")
        print("  - Interview analytics and progress tracking")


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
