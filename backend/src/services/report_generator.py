"""Report generator for performance analysis."""

import logging
import re
from datetime import UTC, datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.ai.llm import LLMService
from src.data.benchmarks import get_benchmarks_for_role
from src.models.job_description import JobDescription
from src.models.report import FeedbackItem, PerformanceReport
from src.models.session import InterviewSession
from src.models.snapshot import VideoSnapshot
from src.models.user_profile import UserProfile
from src.services.body_language_analyzer import (
    BodyLanguageAnalyzer,
    SessionBodyLanguageSummary,
)
from src.services.eye_contact_tracker import EyeContactSummary, EyeContactTracker
from src.services.jd_analyzer import JDAnalysisResult, JDAnalyzer
from src.services.transcript_service import TranscriptService

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Service for generating performance reports from interview sessions."""

    def __init__(
        self,
        db: AsyncSession,
        llm: Optional[LLMService] = None,
        transcript_service: Optional[TranscriptService] = None,
    ):
        self.db = db
        self.llm = llm or LLMService()
        self.transcript_service = transcript_service
        self.jd_analyzer = JDAnalyzer(self.llm)
        self.body_language_analyzer = BodyLanguageAnalyzer()
        self.eye_contact_tracker = EyeContactTracker()

    async def get_by_session(self, session_id: str) -> Optional[PerformanceReport]:
        """Get report for a session."""
        result = await self.db.execute(
            select(PerformanceReport).where(PerformanceReport.session_id == session_id)
        )
        return result.scalar_one_or_none()

    async def generate(
        self,
        session: InterviewSession,
        job_description: Optional[str] = None,
    ) -> PerformanceReport:
        """Generate a performance report for a completed session."""
        logger.info(f"Starting report generation for session {session.id}")

        # Check if report already exists (with fresh query to avoid race conditions)
        existing = await self.get_by_session(session.id)
        if existing:
            logger.debug(f"Report already exists for session {session.id}")
            return existing

        # Double-check with a direct query to handle race conditions
        from sqlalchemy import select

        result = await self.db.execute(
            select(PerformanceReport).where(PerformanceReport.session_id == session.id)
        )
        if result.scalar_one_or_none():
            logger.debug(
                f"Report already exists (race condition check) for session {session.id}"
            )
            return await self.get_by_session(session.id)

        # Get transcript service
        if not self.transcript_service:
            self.transcript_service = TranscriptService(self.db)

        # Get transcript data
        logger.debug("Getting transcript data...")
        qa_pairs = await self.transcript_service.get_qa_pairs(session.id)
        full_transcript = await self.transcript_service.get_full_transcript_text(
            session.id
        )
        word_counts = await self.transcript_service.calculate_word_count(session.id)
        logger.debug(
            f"Found {len(qa_pairs)} Q&A pairs, transcript length: {len(full_transcript)}"
        )
        logger.debug(f"Word counts by speaker: {word_counts}")

        # Debug: show first few Q&A pairs
        for i, pair in enumerate(qa_pairs[:3]):
            q = pair.get("question", "")
            a = pair.get("answer", "")
            q_preview = q[:60] if q else "(empty)"
            a_preview = a[:60] if a else "(empty)"
            logger.debug(
                f"Q&A {i+1} ({pair.get('phase')}): Q='{q_preview}...' A='{a_preview}'"
            )

        # Debug: show raw transcript snippet
        if full_transcript:
            logger.debug(f"Transcript preview:\n{full_transcript[:500]}...")

        # Get JD analysis if job_description_id is set on session
        jd_analysis: Optional[JDAnalysisResult] = None
        logger.debug(
            f"Checking for job description (id: {session.job_description_id})..."
        )
        if session.job_description_id and not job_description:
            jd_result = await self.db.execute(
                select(JobDescription).where(
                    JobDescription.id == session.job_description_id
                )
            )
            jd_record = jd_result.scalar_one_or_none()
            if jd_record:
                job_description = jd_record.raw_text
                logger.debug(f"Analyzing JD ({len(job_description)} chars)...")
                try:
                    jd_analysis = await self.jd_analyzer.analyze(job_description)
                    logger.debug("JD analysis complete")
                except Exception as e:
                    logger.error(f"JD analysis failed: {e}")
        elif job_description:
            jd_analysis = await self.jd_analyzer.analyze(job_description)

        # Generate analysis using LLM
        logger.debug("Starting interview analysis...")
        try:
            analysis = await self._analyze_interview(
                qa_pairs=qa_pairs,
                full_transcript=full_transcript,
                job_description=job_description,
                jd_analysis=jd_analysis,
                grading_scale=getattr(session, "grading_scale", "normal"),
            )
            logger.debug(f"Interview analysis complete: {list(analysis.keys())}")
        except Exception as e:
            logger.error(f"Interview analysis failed: {e}")
            import traceback

            traceback.print_exc()
            raise

        # Calculate scores
        scores = analysis.get("scores", {})
        overall_score = self._calculate_overall_score(scores)

        # Create feedback items
        feedback_items = []
        for item_data in analysis.get("feedback", []):
            feedback_items.append(
                FeedbackItem(
                    category=item_data.get("category", "general"),
                    score=item_data.get("score", 70),
                    feedback=item_data.get("feedback", ""),
                    suggestion=item_data.get("suggestion", ""),
                    timestamp=item_data.get("timestamp"),
                )
            )

        # Analyze nonverbal communication if video snapshots exist
        nonverbal_feedback = None
        # Check if session has snapshots (video was enabled)
        has_video = getattr(session, "video_enabled", None)
        if has_video is None:
            # Fallback: check if any snapshots exist for this session
            has_video = await self._has_snapshots(session.id)
        if has_video:
            nonverbal_feedback = await self._analyze_nonverbal(session.id)
            if nonverbal_feedback:
                # Add nonverbal recommendations
                analysis["recommendations"].extend(
                    nonverbal_feedback.get("recommendations", [])[:2]
                )

        # ===== Enhanced Analysis (v2) =====
        logger.debug("Running enhanced analysis...")

        # Run STAR, communication, problem-solving, leadership analysis
        enhanced = await self._run_enhanced_analysis(
            qa_pairs,
            analysis.get("qa_details", []),
            grading_scale=getattr(session, "grading_scale", "normal"),
        )
        logger.debug(
            f"Enhanced analysis complete: comm={enhanced.get('communication_score')}, ps={enhanced.get('problem_solving_score')}, lead={enhanced.get('leadership_score')}"
        )

        # Get industry benchmarks based on job title
        job_title = jd_analysis.job_title if jd_analysis else None
        benchmark_data = get_benchmarks_for_role(job_title)
        logger.debug(
            f"Benchmarks: role={benchmark_data['role_type']}, seniority={benchmark_data['seniority']}"
        )

        # Add candidate scores to benchmarks for comparison
        benchmark_data["benchmarks"] = {
            metric: {
                **bench,
                "candidate": (
                    scores.get(metric.replace("_score", ""), 0)
                    if metric != "overall"
                    else overall_score
                ),
            }
            for metric, bench in benchmark_data["benchmarks"].items()
        }
        # Add enhanced scores to benchmarks
        if enhanced.get("communication_score"):
            benchmark_data["benchmarks"]["communication"]["candidate"] = enhanced[
                "communication_score"
            ]
        if enhanced.get("problem_solving_score"):
            benchmark_data["benchmarks"]["problem_solving"]["candidate"] = enhanced[
                "problem_solving_score"
            ]
        if enhanced.get("leadership_score"):
            benchmark_data["benchmarks"]["leadership"]["candidate"] = enhanced[
                "leadership_score"
            ]

        # Calculate phase scores
        phase_scores = self._aggregate_scores_by_phase(
            analysis.get("qa_details", []),
            len(qa_pairs),
        )
        logger.debug(f"Phase scores: {list(phase_scores.keys())}")

        # Generate executive summary
        benchmark_comparison = self._calculate_benchmark_comparison(
            overall_score, benchmark_data
        )
        top_strength = (
            analysis.get("strengths", ["Strong overall performance"])[0]
            if analysis.get("strengths")
            else "Consistent responses"
        )
        top_improvement = (
            analysis.get("areas_for_improvement", ["Continue developing skills"])[0]
            if analysis.get("areas_for_improvement")
            else "More specific examples"
        )

        executive_summary = None
        try:
            subscores = {
                "clarity": scores.get("clarity", 70),
                "technical_accuracy": scores.get("technical_accuracy", 70),
                "confidence": scores.get("confidence", 70),
                "relevance": scores.get("relevance", 70),
                "communication": enhanced.get("communication_score", 70),
                "problem_solving": enhanced.get("problem_solving_score", 70),
            }
            executive_summary = await self.llm.generate_executive_summary(
                overall_score=overall_score,
                subscores=subscores,
                top_strength=top_strength,
                top_improvement=top_improvement,
                benchmark_comparison=benchmark_comparison,
                job_title=job_title,
            )
            logger.debug(f"Executive summary generated: {len(executive_summary)} chars")
        except Exception as e:
            logger.warning(f"Failed to generate executive summary: {e}")

        # Create report
        report = PerformanceReport(
            id=str(uuid4()),
            session_id=session.id,
            overall_score=overall_score,
            clarity_score=scores.get("clarity", 70),
            technical_accuracy_score=scores.get("technical_accuracy", 70),
            confidence_score=scores.get("confidence", 70),
            relevance_score=scores.get("relevance", 70),
            feedback_items=[item.to_dict() for item in feedback_items],
            nonverbal_feedback=nonverbal_feedback,
            recommendations=analysis.get("recommendations", []),
            strengths=analysis.get("strengths", []),
            areas_for_improvement=analysis.get("areas_for_improvement", []),
            qa_details=analysis.get("qa_details", []),
            transcript_summary=analysis.get("summary", ""),
            # Enhanced metrics (v2)
            communication_score=enhanced.get("communication_score"),
            problem_solving_score=enhanced.get("problem_solving_score"),
            leadership_score=enhanced.get("leadership_score"),
            star_analysis=enhanced.get("star_analysis"),
            answer_structure_analysis=enhanced.get("answer_structure_analysis"),
            phase_scores=phase_scores if phase_scores else None,
            industry_benchmarks=benchmark_data,
            executive_summary=executive_summary,
            generated_at=datetime.now(UTC),
        )

        self.db.add(report)
        await self.db.commit()
        await self.db.refresh(report)
        logger.info(
            f"Report saved! ID: {report.id}, Overall score: {report.overall_score}"
        )
        return report

    async def _analyze_interview(
        self,
        qa_pairs: list[dict],
        full_transcript: str,
        job_description: Optional[str] = None,
        jd_analysis: Optional[JDAnalysisResult] = None,
        grading_scale: str = "normal",
    ) -> dict:
        """Use LLM to analyze the interview and generate feedback."""
        if not qa_pairs:
            return self._empty_analysis()

        # Analyze each Q&A pair
        feedback_items = []
        qa_details = []  # Per-question details for review
        all_scores = {
            "clarity": [],
            "technical_accuracy": [],
            "confidence": [],
            "relevance": [],
        }
        skills_demonstrated = []

        analyzed_count = 0
        for i, pair in enumerate(qa_pairs):
            question = pair.get("question", "")
            answer = pair.get("answer", "")
            phase = pair.get("phase", "qa")
            q_id = pair.get("question_id")
            a_id = pair.get("answer_id")

            if not answer or answer == "[skipped]":
                logger.debug(f"Skipping Q&A {i+1} (empty or skipped)")
                # Still add to qa_details with empty answer indicator
                qa_details.append(
                    {
                        "question_number": i + 1,
                        "question": question,
                        "question_id": q_id,
                        "answer": "",
                        "answer_id": None,
                        "phase": phase,
                        "skipped": True,
                        "scores": None,
                        "feedback": "No response captured for this question.",
                    }
                )
                continue

            analysis = await self.llm.analyze_response(
                question=question,
                response=answer,
                job_description=job_description,
                grading_scale=grading_scale,
            )
            analyzed_count += 1
            logger.debug(
                f"Q&A {i+1} analysis: scores={analysis.get('clarity_score', 'N/A')}/{analysis.get('technical_accuracy_score', 'N/A')}/{analysis.get('confidence_score', 'N/A')}/{analysis.get('relevance_score', 'N/A')}"
            )

            if analysis:
                # Calculate overall score from individual scores
                clarity = analysis.get("clarity_score", 70)
                technical = analysis.get("technical_accuracy_score", 70)
                confidence = analysis.get("confidence_score", 70)
                relevance = analysis.get("relevance_score", 70)
                overall = (clarity + technical + confidence + relevance) // 4

                feedback_items.append(
                    {
                        "category": analysis.get("category", "general"),
                        "score": overall,
                        "feedback": analysis.get("feedback", ""),
                        "suggestion": analysis.get("suggestion", ""),
                        "phase": phase,
                        "related_entry_ids": (
                            [q_id, a_id] if q_id and a_id else ([q_id] if q_id else [])
                        ),
                    }
                )

                # Add to qa_details for per-question review
                qa_details.append(
                    {
                        "question_number": i + 1,
                        "question": question,
                        "question_id": q_id,
                        "answer": answer,
                        "answer_id": a_id,
                        "phase": phase,
                        "skipped": False,
                        "scores": {
                            "overall": overall,
                            "clarity": clarity,
                            "technical_accuracy": technical,
                            "confidence": confidence,
                            "relevance": relevance,
                        },
                        "feedback": analysis.get("feedback", ""),
                        "suggestion": analysis.get("suggestion", ""),
                    }
                )

                # Collect scores - LLM returns *_score keys
                score_mapping = {
                    "clarity": "clarity_score",
                    "technical_accuracy": "technical_accuracy_score",
                    "confidence": "confidence_score",
                    "relevance": "relevance_score",
                }
                for key, llm_key in score_mapping.items():
                    if llm_key in analysis:
                        all_scores[key].append(analysis[llm_key])

                # Track skills demonstrated in answers
                if analysis.get("skills_demonstrated"):
                    skills_demonstrated.extend(analysis["skills_demonstrated"])

        logger.debug(f"Analyzed {analyzed_count}/{len(qa_pairs)} Q&A pairs")
        logger.debug(
            f"Collected scores: clarity={len(all_scores['clarity'])} tech={len(all_scores['technical_accuracy'])} conf={len(all_scores['confidence'])} rel={len(all_scores['relevance'])}"
        )
        logger.debug(f"Feedback items collected: {len(feedback_items)}")

        # If no Q&A pairs were actually analyzed (all had empty answers), return empty analysis
        if analyzed_count == 0:
            logger.warning("No Q&A pairs were analyzed - returning empty analysis")
            empty = self._empty_analysis()
            empty["summary"] = (
                "No candidate responses were captured during this session. Please ensure your microphone is working and speak clearly after each question."
            )
            empty["recommendations"] = [
                "Check that your microphone is properly connected and selected in Settings > Testing.",
                "Speak clearly after the interviewer finishes each question.",
                "Wait for the 'listening' indicator before responding.",
            ]
            return empty

        # Calculate average scores
        avg_scores = {}
        for key, values in all_scores.items():
            if values:
                avg_scores[key] = round(sum(values) / len(values))
            else:
                avg_scores[key] = 0  # No data for this category

        # Add JD-specific scoring if analysis available
        if jd_analysis:
            jd_match_score = self._calculate_jd_match_score(
                skills_demonstrated, jd_analysis
            )
            avg_scores["jd_alignment"] = jd_match_score

        # Generate summary and recommendations
        summary = await self._generate_summary(full_transcript, avg_scores, jd_analysis)
        recommendations = await self._generate_recommendations(
            feedback_items, avg_scores, jd_analysis
        )

        # Identify strengths and areas for improvement
        strengths, improvements = self._identify_strengths_and_improvements(
            feedback_items, avg_scores, jd_analysis
        )

        return {
            "scores": avg_scores,
            "feedback": feedback_items,
            "qa_details": qa_details,
            "summary": summary,
            "recommendations": recommendations,
            "strengths": strengths,
            "areas_for_improvement": improvements,
            "skills_demonstrated": list(set(skills_demonstrated)),
        }

    def _calculate_jd_match_score(
        self,
        skills_demonstrated: list[str],
        jd_analysis: JDAnalysisResult,
    ) -> int:
        """Calculate how well responses aligned with JD requirements."""
        required = set(s.lower() for s in jd_analysis.required_skills())
        demonstrated = set(s.lower() for s in skills_demonstrated)

        if not required:
            return 70  # Default if no requirements

        matched = required & demonstrated
        match_ratio = len(matched) / len(required) if required else 0

        # Scale to 0-100
        return min(100, round(match_ratio * 100))

    def _empty_analysis(self) -> dict:
        """Return empty analysis when no data available."""
        return {
            "scores": {
                "clarity": 0,
                "technical_accuracy": 0,
                "confidence": 0,
                "relevance": 0,
            },
            "feedback": [],
            "qa_details": [],
            "summary": "No responses were recorded for this session.",
            "recommendations": [
                "Complete the interview session to receive feedback.",
            ],
            "strengths": [],
            "areas_for_improvement": [],
        }

    def _calculate_overall_score(self, scores: dict[str, int]) -> int:
        """Calculate weighted overall score."""
        weights = {
            "clarity": 0.25,
            "technical_accuracy": 0.35,
            "confidence": 0.20,
            "relevance": 0.20,
        }

        total = 0
        weight_sum = 0

        for key, weight in weights.items():
            if key in scores:
                total += scores[key] * weight
                weight_sum += weight

        if weight_sum == 0:
            return 0

        return round(total / weight_sum)

    async def _generate_summary(
        self,
        transcript: str,
        scores: dict[str, int],
        jd_analysis: Optional[JDAnalysisResult] = None,
    ) -> str:
        """Generate a summary of the interview performance."""
        overall = self._calculate_overall_score(scores)

        if overall >= 85:
            performance = "excellent"
        elif overall >= 70:
            performance = "good"
        elif overall >= 55:
            performance = "satisfactory"
        else:
            performance = "needs improvement"

        base_summary = f"Interview performance was {performance} with an overall score of {overall}%."
        if jd_analysis and jd_analysis.job_title:
            base_summary = (
                f"For the {jd_analysis.job_title} position, {base_summary.lower()}"
            )

        # Generate summary using LLM
        try:
            jd_context = ""
            if jd_analysis:
                jd_context = f"\nPosition: {jd_analysis.job_title}\nKey skills: {', '.join(jd_analysis.key_technologies[:5])}"

            prompt = f"""Summarize this interview performance in 2-3 sentences.

Interview Transcript:
{transcript[:2000]}

Scores:
- Clarity: {scores.get('clarity', 0)}%
- Technical Accuracy: {scores.get('technical_accuracy', 0)}%
- Confidence: {scores.get('confidence', 0)}%
- Relevance: {scores.get('relevance', 0)}%
- Overall: {overall}% ({performance}){jd_context}

Write a brief, constructive summary focusing on key strengths and areas for improvement."""

            response = await self.llm.generate(
                prompt=prompt,
                system_prompt="You are an interview coach providing concise performance summaries.",
            )

            if response and response.text:
                return response.text.strip()
        except Exception as e:
            logger.warning(f"Failed to generate LLM summary: {e}")

        return base_summary

    async def _generate_recommendations(
        self,
        feedback_items: list[dict],
        scores: dict[str, int],
        jd_analysis: Optional[JDAnalysisResult] = None,
    ) -> list[str]:
        """Generate actionable recommendations based on feedback."""
        recommendations = []

        # Add recommendations based on low scores
        if scores.get("clarity", 100) < 70:
            recommendations.append(
                "Practice structuring your responses using the STAR method "
                "(Situation, Task, Action, Result) for clearer answers."
            )

        if scores.get("technical_accuracy", 100) < 70:
            recommendations.append(
                "Review fundamental concepts and practice explaining technical "
                "topics in simple terms."
            )

        if scores.get("confidence", 100) < 70:
            recommendations.append(
                "Practice answering questions out loud to build confidence. "
                "Record yourself and review your responses."
            )

        if scores.get("relevance", 100) < 70:
            recommendations.append(
                "Listen carefully to questions and take a moment to ensure "
                "your answer directly addresses what was asked."
            )

        # Add JD-specific recommendations
        if jd_analysis and scores.get("jd_alignment", 100) < 70:
            missing_skills = jd_analysis.required_skills()[:3]
            if missing_skills:
                recommendations.append(
                    f"Focus on demonstrating experience with key technologies: "
                    f"{', '.join(missing_skills)}. Prepare specific examples."
                )

        # Generate additional recommendations from LLM
        llm_recommendations = await self.llm.generate_recommendations(
            feedback_items=feedback_items,
            scores=scores,
            jd_context=(
                {
                    "job_title": jd_analysis.job_title if jd_analysis else None,
                    "key_skills": (
                        jd_analysis.key_technologies[:5] if jd_analysis else []
                    ),
                }
                if jd_analysis
                else None
            ),
        )

        if llm_recommendations:
            recommendations.extend(llm_recommendations[:3])

        return recommendations[:5]  # Limit to 5 recommendations

    def _identify_strengths_and_improvements(
        self,
        feedback_items: list[dict],
        scores: dict[str, int],
        jd_analysis: Optional[JDAnalysisResult] = None,
    ) -> tuple[list[str], list[str]]:
        """Identify key strengths and areas for improvement."""
        strengths = []
        improvements = []

        # Analyze scores
        score_labels = {
            "clarity": "Clear and structured communication",
            "technical_accuracy": "Technical accuracy and depth",
            "confidence": "Confident delivery",
            "relevance": "Relevant and focused responses",
        }

        for key, label in score_labels.items():
            score = scores.get(key, 70)
            if score >= 80:
                strengths.append(label)
            elif score < 60:
                improvements.append(label)

        # Add JD alignment assessment
        if jd_analysis:
            jd_score = scores.get("jd_alignment", 70)
            if jd_score >= 80:
                strengths.append(
                    f"Strong alignment with {jd_analysis.job_title or 'job'} requirements"
                )
            elif jd_score < 60:
                improvements.append(
                    f"Better demonstrate skills required for {jd_analysis.job_title or 'the role'}"
                )

        # Analyze feedback patterns
        high_scoring = [f for f in feedback_items if f.get("score", 0) >= 80]
        low_scoring = [f for f in feedback_items if f.get("score", 0) < 60]

        # Add specific strengths from high-scoring responses
        for item in high_scoring[:2]:
            if item.get("feedback"):
                strengths.append(item["feedback"][:100])

        # Add specific improvements from low-scoring responses
        for item in low_scoring[:2]:
            if item.get("suggestion"):
                improvements.append(item["suggestion"][:100])

        return strengths[:5], improvements[:5]

    async def _has_snapshots(self, session_id: str) -> bool:
        """Check if session has any video snapshots."""
        result = await self.db.execute(
            select(VideoSnapshot).where(VideoSnapshot.session_id == session_id).limit(1)
        )
        return result.scalar_one_or_none() is not None

    async def _get_snapshot_count(self, session_id: str) -> int:
        """Get the count of video snapshots for a session."""
        from sqlalchemy import func

        result = await self.db.execute(
            select(func.count(VideoSnapshot.id)).where(
                VideoSnapshot.session_id == session_id
            )
        )
        return result.scalar() or 0

    async def _analyze_nonverbal(self, session_id: str) -> Optional[dict]:
        """Analyze nonverbal communication from video snapshots.

        Args:
            session_id: Session ID

        Returns:
            Dictionary with nonverbal feedback data, or None if analysis unavailable
        """
        try:
            # Get snapshot file paths
            result = await self.db.execute(
                select(VideoSnapshot)
                .where(VideoSnapshot.session_id == session_id)
                .order_by(VideoSnapshot.frame_number)
            )
            snapshots = list(result.scalars().all())

            if not snapshots:
                logger.info(f"No snapshots found for session {session_id}")
                return None

            snapshot_paths = [s.file_path for s in snapshots]

            # Run body language analysis
            body_language: Optional[SessionBodyLanguageSummary] = None
            if self.body_language_analyzer.is_available:
                body_language = await self.body_language_analyzer.analyze_session(
                    snapshot_paths
                )

            # Run eye contact analysis
            eye_contact: Optional[EyeContactSummary] = None
            if self.eye_contact_tracker.is_available:
                # Update tracker settings from user profile
                try:
                    stmt = (
                        select(UserProfile)
                        .join(
                            InterviewSession,
                            InterviewSession.profile_id == UserProfile.id,
                        )
                        .where(InterviewSession.id == session_id)
                    )
                    profile_result = await self.db.execute(stmt)
                    profile = profile_result.scalar_one_or_none()

                    if profile:
                        self.eye_contact_tracker.update_settings(
                            camera_threshold=profile.eye_contact_threshold,
                            min_confidence=profile.face_detection_confidence,
                        )
                except Exception as e:
                    logger.warning(
                        f"Failed to load profile settings for eye tracker: {e}"
                    )

                eye_contact = await self.eye_contact_tracker.analyze_session(
                    snapshot_paths
                )

            # Combine results
            observations = []
            recommendations = []

            if body_language and body_language.successful_analyses > 0:
                observations.append(
                    {
                        "type": "posture",
                        "rating": body_language.overall_rating.value,
                        "score": round(body_language.average_posture_score * 100),
                        "detail": f"Posture was rated {body_language.overall_rating.value} with "
                        f"{body_language.slouching_percentage:.0f}% slouching detected.",
                    }
                )

                # Add gesture observations
                for gesture, count in body_language.common_gestures[:3]:
                    if count > 1:
                        observations.append(
                            {
                                "type": "gesture",
                                "gesture": gesture.value,
                                "count": count,
                                "detail": f"Detected '{gesture.value}' gesture {count} times.",
                            }
                        )

                recommendations.extend(body_language.recommendations[:2])

            if eye_contact and eye_contact.total_frames > 0:
                observations.append(
                    {
                        "type": "eye_contact",
                        "percentage": eye_contact.eye_contact_percentage,
                        "consistency": round(eye_contact.consistency_score * 100),
                        "detail": f"Maintained eye contact {eye_contact.eye_contact_percentage:.0f}% of the time.",
                    }
                )

                # Add expression observations
                observations.append(
                    {
                        "type": "expression",
                        "metric": "warmth",
                        "value": round(eye_contact.smile_percentage),
                        "detail": f"Smiling detected in {eye_contact.smile_percentage:.0f}% of frames (Warmth Score).",
                    }
                )

                if eye_contact.nervous_habits_score > 2.0:
                    observations.append(
                        {
                            "type": "expression",
                            "metric": "nervousness",
                            "value": round(eye_contact.nervous_habits_score * 10),
                            "detail": f"Potential nervous habits detected (Score: {eye_contact.nervous_habits_score:.1f}/10).",
                        }
                    )

                recommendations.extend(eye_contact.recommendations[:2])

            if not observations:
                return None

            return {
                "eye_contact_percentage": (
                    eye_contact.eye_contact_percentage if eye_contact else 0.0
                ),
                "observations": observations,
                "posture_notes": (
                    f"Overall posture: {body_language.overall_rating.value}"
                    if body_language
                    else None
                ),
                "recommendations": recommendations,
            }

        except Exception as e:
            logger.error(f"Nonverbal analysis failed: {e}")
            return None

    async def regenerate(self, session_id: str) -> Optional[PerformanceReport]:
        """Regenerate a report for a session."""
        # Delete existing report
        existing = await self.get_by_session(session_id)
        if existing:
            await self.db.delete(existing)
            await self.db.commit()

        # Get session
        result = await self.db.execute(
            select(InterviewSession).where(InterviewSession.id == session_id)
        )
        session = result.scalar_one_or_none()
        if not session:
            return None

        # Generate new report
        return await self.generate(session)

    async def generate_with_progress(
        self,
        session: InterviewSession,
        job_description: Optional[str] = None,
    ):
        """
        Generate a performance report with progress updates.

        This is an async generator that yields progress events during analysis.
        Each yield is a dict: {"step": str, "progress": int, "message": str, ...}
        The final yield includes the completed report.

        Args:
            session: The interview session to analyze
            job_description: Optional JD text

        Yields:
            Progress events as dicts
        """
        logger.info(
            f"Starting report generation with progress for session {session.id}"
        )

        # Check for existing report
        existing = await self.get_by_session(session.id)
        if existing:
            yield {
                "step": "complete",
                "progress": 100,
                "message": "Report already generated",
                "report": existing,
            }
            return

        # Phase 1: Load transcript
        yield {
            "step": "loading_transcript",
            "progress": 5,
            "message": "Loading interview transcript...",
        }

        if not self.transcript_service:
            self.transcript_service = TranscriptService(self.db)

        qa_pairs = await self.transcript_service.get_qa_pairs(session.id)
        full_transcript = await self.transcript_service.get_full_transcript_text(
            session.id
        )
        word_counts = await self.transcript_service.calculate_word_count(session.id)

        yield {
            "step": "transcript_loaded",
            "progress": 10,
            "message": f"Found {len(qa_pairs)} questions and answers",
            "qa_count": len(qa_pairs),
        }

        # Phase 2: Analyze job description
        jd_analysis: Optional[JDAnalysisResult] = None
        if session.job_description_id or job_description:
            yield {
                "step": "analyzing_jd",
                "progress": 12,
                "message": "Analyzing job requirements...",
            }

            if session.job_description_id and not job_description:
                jd_result = await self.db.execute(
                    select(JobDescription).where(
                        JobDescription.id == session.job_description_id
                    )
                )
                jd_record = jd_result.scalar_one_or_none()
                if jd_record:
                    job_description = jd_record.raw_text

            if job_description:
                try:
                    jd_analysis = await self.jd_analyzer.analyze(job_description)
                    yield {
                        "step": "jd_analyzed",
                        "progress": 15,
                        "message": f"Matched against {jd_analysis.job_title or 'role'} requirements",
                    }
                except Exception as e:
                    logger.warning(f"JD analysis failed: {e}")
                    yield {
                        "step": "jd_skipped",
                        "progress": 15,
                        "message": "Skipped job description analysis",
                    }
        else:
            yield {
                "step": "jd_skipped",
                "progress": 15,
                "message": "No job description to analyze",
            }

        # Phase 3: Analyze each Q&A pair
        yield {
            "step": "evaluating_responses",
            "progress": 18,
            "message": "Starting response evaluation...",
        }

        feedback_items = []
        qa_details = []
        all_scores = {
            "clarity": [],
            "technical_accuracy": [],
            "confidence": [],
            "relevance": [],
        }
        skills_demonstrated = []
        analyzed_count = 0

        # Calculate progress range for Q&A analysis (18% to 55%)
        qa_progress_start = 18
        qa_progress_end = 55
        qa_progress_range = qa_progress_end - qa_progress_start

        for i, pair in enumerate(qa_pairs):
            progress = qa_progress_start + int(
                (i / max(len(qa_pairs), 1)) * qa_progress_range
            )
            question = pair.get("question", "")
            answer = pair.get("answer", "")
            phase = pair.get("phase", "qa")
            q_id = pair.get("question_id")
            a_id = pair.get("answer_id")

            if not answer or answer == "[skipped]":
                qa_details.append(
                    {
                        "question_number": i + 1,
                        "question": question,
                        "question_id": q_id,
                        "answer": "",
                        "answer_id": None,
                        "phase": phase,
                        "skipped": True,
                        "scores": None,
                        "feedback": "No response captured for this question.",
                    }
                )
                continue

            yield {
                "step": "analyzing_response",
                "progress": progress,
                "message": f"Evaluating response {i + 1} of {len(qa_pairs)}...",
                "current_question": i + 1,
                "total_questions": len(qa_pairs),
            }

            analysis = await self.llm.analyze_response(
                question=question,
                response=answer,
                job_description=job_description,
            )
            analyzed_count += 1

            if analysis:
                clarity = analysis.get("clarity_score", 70)
                technical = analysis.get("technical_accuracy_score", 70)
                confidence = analysis.get("confidence_score", 70)
                relevance = analysis.get("relevance_score", 70)
                overall = (clarity + technical + confidence + relevance) // 4

                feedback_items.append(
                    {
                        "category": analysis.get("category", "general"),
                        "score": overall,
                        "feedback": analysis.get("feedback", ""),
                        "suggestion": analysis.get("suggestion", ""),
                        "phase": phase,
                        "related_entry_ids": (
                            [q_id, a_id] if q_id and a_id else ([q_id] if q_id else [])
                        ),
                    }
                )

                qa_details.append(
                    {
                        "question_number": i + 1,
                        "question": question,
                        "question_id": q_id,
                        "answer": answer,
                        "answer_id": a_id,
                        "phase": phase,
                        "skipped": False,
                        "scores": {
                            "overall": overall,
                            "clarity": clarity,
                            "technical_accuracy": technical,
                            "confidence": confidence,
                            "relevance": relevance,
                        },
                        "feedback": analysis.get("feedback", ""),
                        "suggestion": analysis.get("suggestion", ""),
                    }
                )

                score_mapping = {
                    "clarity": "clarity_score",
                    "technical_accuracy": "technical_accuracy_score",
                    "confidence": "confidence_score",
                    "relevance": "relevance_score",
                }
                for key, llm_key in score_mapping.items():
                    if llm_key in analysis:
                        all_scores[key].append(analysis[llm_key])

                if analysis.get("skills_demonstrated"):
                    skills_demonstrated.extend(analysis["skills_demonstrated"])

        yield {
            "step": "responses_evaluated",
            "progress": 55,
            "message": f"Evaluated {analyzed_count} responses",
        }

        # Handle case where no responses were analyzed
        if analyzed_count == 0:
            empty = self._empty_analysis()
            empty["summary"] = (
                "No candidate responses were captured during this session."
            )
            empty["qa_details"] = qa_details

            report = PerformanceReport(
                id=str(uuid4()),
                session_id=session.id,
                overall_score=0,
                clarity_score=0,
                technical_accuracy_score=0,
                confidence_score=0,
                relevance_score=0,
                feedback_items=[],
                recommendations=empty["recommendations"],
                strengths=[],
                areas_for_improvement=["Ensure microphone is working properly"],
                qa_details=qa_details,
                transcript_summary=empty["summary"],
                generated_at=datetime.now(UTC),
            )
            self.db.add(report)
            await self.db.commit()
            await self.db.refresh(report)

            yield {
                "step": "complete",
                "progress": 100,
                "message": "Analysis complete (no responses)",
                "report": report,
            }
            return

        # Phase 4: Calculate scores
        yield {
            "step": "calculating_scores",
            "progress": 58,
            "message": "Calculating overall scores...",
        }

        avg_scores = {}
        for key, values in all_scores.items():
            avg_scores[key] = round(sum(values) / len(values)) if values else 0

        if jd_analysis:
            jd_match_score = self._calculate_jd_match_score(
                skills_demonstrated, jd_analysis
            )
            avg_scores["jd_alignment"] = jd_match_score

        overall_score = self._calculate_overall_score(avg_scores)

        # Phase 5-8: Enhanced Analysis (Unified)
        yield {
            "step": "star_analysis",
            "progress": 60,
            "message": "Performing enhanced capabilities analysis...",
        }

        star_questions = []
        communication_scores = []
        problem_solving_scores = []
        leadership_scores = []
        answer_structures = []

        total_qs = len(qa_pairs)
        for i, pair in enumerate(qa_pairs):
            question = pair.get("question", "")
            answer = pair.get("answer", "")
            if not answer or answer == "[skipped]":
                continue

            # Update progress
            current_progress = 60 + int(25 * ((i + 1) / total_qs))
            yield {
                "step": "star_analysis",
                "progress": current_progress,
                "message": f"Analyzing Question {i+1}/{total_qs} (STAR, Comm, Leadership)...",
            }

            word_count = len(answer.split())

            try:
                # Unified analysis call
                analysis = await self.llm.analyze_enhanced_metrics(
                    question, answer, word_count
                )

                # Extract STAR
                star = analysis.get("star_analysis", {})
                star_questions.append(
                    {
                        "question_number": i + 1,
                        "question": question[:100],
                        "is_behavioral": self._is_behavioral_question(question),
                        **star,
                    }
                )

                # Extract Communication
                comm = analysis.get("communication", {})
                communication_scores.append(comm.get("overall_communication_score", 50))
                answer_structures.append(
                    {
                        "question_number": i + 1,
                        "word_count": word_count,
                        "structure_quality": comm.get("structure_quality", "fair"),
                        "uses_metrics": comm.get("uses_metrics", False),
                        "has_specific_examples": comm.get(
                            "has_specific_examples", False
                        ),
                        "specificity_score": comm.get("specificity_score", 50),
                    }
                )

                # Extract Problem Solving
                ps = analysis.get("problem_solving", {})
                problem_solving_scores.append(ps.get("problem_solving_score", 50))

                # Extract Leadership
                lead = analysis.get("leadership", {})
                leadership_scores.append(lead.get("leadership_score", 40))

            except Exception as e:
                logger.warning(f"Enhanced analysis failed for Q{i+1}: {e}")

        # Calculate aggregated enhanced scores
        avg_comm = (
            round(sum(communication_scores) / len(communication_scores))
            if communication_scores
            else None
        )
        avg_ps = (
            round(sum(problem_solving_scores) / len(problem_solving_scores))
            if problem_solving_scores
            else None
        )
        avg_lead = (
            round(sum(leadership_scores) / len(leadership_scores))
            if leadership_scores
            else None
        )

        # Build STAR analysis summary
        star_analysis = None
        if star_questions:
            overall_star_scores = [
                q.get("overall_star_score", 0)
                for q in star_questions
                if q.get("overall_star_score")
            ]
            star_analysis = {
                "overall_star_score": (
                    round(sum(overall_star_scores) / len(overall_star_scores))
                    if overall_star_scores
                    else 0
                ),
                "questions": star_questions,
                "behavioral_questions_count": sum(
                    1 for q in star_questions if q.get("is_behavioral")
                ),
                "recommendations": list(
                    set(
                        q.get("improvement_suggestion", "")
                        for q in star_questions
                        if q.get("improvement_suggestion")
                    )
                )[:3],
            }

        # Build answer structure summary
        answer_structure_analysis = None
        if answer_structures:
            specificity_scores = [
                a.get("specificity_score", 50) for a in answer_structures
            ]
            examples_count = sum(
                1 for a in answer_structures if a.get("has_specific_examples")
            )
            answer_structure_analysis = {
                "average_word_count": round(
                    sum(a["word_count"] for a in answer_structures)
                    / len(answer_structures)
                ),
                "specificity_score": round(
                    sum(specificity_scores) / len(specificity_scores)
                ),
                "examples_usage_score": round(
                    (examples_count / len(answer_structures)) * 100
                ),
                "questions": answer_structures,
            }

        # Phase 9: Industry benchmarks
        yield {
            "step": "generating_benchmarks",
            "progress": 85,
            "message": "Comparing to industry benchmarks...",
        }

        job_title = jd_analysis.job_title if jd_analysis else None
        benchmark_data = get_benchmarks_for_role(job_title)

        benchmark_data["benchmarks"] = {
            metric: {
                **bench,
                "candidate": (
                    avg_scores.get(metric.replace("_score", ""), 0)
                    if metric != "overall"
                    else overall_score
                ),
            }
            for metric, bench in benchmark_data["benchmarks"].items()
        }
        if avg_comm:
            benchmark_data["benchmarks"]["communication"]["candidate"] = avg_comm
        if avg_ps:
            benchmark_data["benchmarks"]["problem_solving"]["candidate"] = avg_ps
        if avg_lead:
            benchmark_data["benchmarks"]["leadership"]["candidate"] = avg_lead

        # Calculate phase scores
        phase_scores = self._aggregate_scores_by_phase(qa_details, len(qa_pairs))

        # Phase 10: Generate summary and recommendations
        yield {
            "step": "generating_summary",
            "progress": 88,
            "message": "Generating executive summary...",
        }

        summary = await self._generate_summary(full_transcript, avg_scores, jd_analysis)
        recommendations = await self._generate_recommendations(
            feedback_items, avg_scores, jd_analysis
        )
        strengths, improvements = self._identify_strengths_and_improvements(
            feedback_items, avg_scores, jd_analysis
        )

        # Generate executive summary
        benchmark_comparison = self._calculate_benchmark_comparison(
            overall_score, benchmark_data
        )
        top_strength = strengths[0] if strengths else "Consistent responses"
        top_improvement = improvements[0] if improvements else "More specific examples"

        executive_summary = None
        try:
            subscores = {
                "clarity": avg_scores.get("clarity", 70),
                "technical_accuracy": avg_scores.get("technical_accuracy", 70),
                "confidence": avg_scores.get("confidence", 70),
                "relevance": avg_scores.get("relevance", 70),
                "communication": avg_comm or 70,
                "problem_solving": avg_ps or 70,
            }
            executive_summary = await self.llm.generate_executive_summary(
                overall_score=overall_score,
                subscores=subscores,
                top_strength=top_strength,
                top_improvement=top_improvement,
                benchmark_comparison=benchmark_comparison,
                job_title=job_title,
            )
        except Exception as e:
            logger.warning(f"Failed to generate executive summary: {e}")

        # Phase 11: Analyze video/body language (this is where analysis can take time)
        nonverbal_feedback = None
        has_video = getattr(session, "video_enabled", None)
        if has_video is None:
            has_video = await self._has_snapshots(session.id)

        if has_video:
            yield {
                "step": "analyzing_video",
                "progress": 89,
                "message": "Starting body language analysis...",
            }

            # Get snapshot count for progress updates
            snapshot_count = await self._get_snapshot_count(session.id)
            if snapshot_count > 0:
                yield {
                    "step": "analyzing_video",
                    "progress": 90,
                    "message": f"Analyzing {snapshot_count} video frames...",
                }

            nonverbal_feedback = await self._analyze_nonverbal(session.id)

            if nonverbal_feedback:
                yield {
                    "step": "video_complete",
                    "progress": 94,
                    "message": "Body language analysis complete",
                }
                recommendations.extend(
                    nonverbal_feedback.get("recommendations", [])[:2]
                )
            else:
                yield {
                    "step": "video_incomplete",
                    "progress": 94,
                    "message": "Video analysis: no body detected",
                }
        else:
            yield {
                "step": "video_skipped",
                "progress": 94,
                "message": "No video analysis (camera disabled)",
            }

        # Phase 12: Save report
        yield {
            "step": "saving_report",
            "progress": 95,
            "message": "Saving your performance report...",
        }

        report = PerformanceReport(
            id=str(uuid4()),
            session_id=session.id,
            overall_score=overall_score,
            clarity_score=avg_scores.get("clarity", 70),
            technical_accuracy_score=avg_scores.get("technical_accuracy", 70),
            confidence_score=avg_scores.get("confidence", 70),
            relevance_score=avg_scores.get("relevance", 70),
            feedback_items=[
                {
                    "category": item.get("category", "general"),
                    "score": item.get("score", 0),
                    "feedback": item.get("feedback", ""),
                    "suggestion": item.get("suggestion", ""),
                }
                for item in feedback_items
            ],
            nonverbal_feedback=nonverbal_feedback,
            recommendations=recommendations[:5],
            strengths=strengths[:5],
            areas_for_improvement=improvements[:5],
            qa_details=qa_details,
            transcript_summary=summary,
            # Enhanced metrics
            communication_score=avg_comm,
            problem_solving_score=avg_ps,
            leadership_score=avg_lead,
            star_analysis=star_analysis,
            answer_structure_analysis=answer_structure_analysis,
            phase_scores=phase_scores if phase_scores else None,
            industry_benchmarks=benchmark_data,
            executive_summary=executive_summary,
            generated_at=datetime.now(UTC),
        )

        self.db.add(report)
        await self.db.commit()
        await self.db.refresh(report)

        logger.info(
            f"Report saved! ID: {report.id}, Overall score: {report.overall_score}"
        )

        yield {
            "step": "complete",
            "progress": 100,
            "message": "Analysis complete!",
            "report": report,
        }

    # ===== Enhanced Analysis Helper Methods =====

    # Behavioral question patterns for STAR method detection
    BEHAVIORAL_PATTERNS = [
        r"tell me about a time",
        r"describe a situation",
        r"give me an example",
        r"share an experience",
        r"walk me through",
        r"how did you handle",
        r"what did you do when",
        r"have you ever",
        r"can you recall",
        r"think of a time",
    ]

    def _is_behavioral_question(self, question: str) -> bool:
        """Check if a question is behavioral (likely to benefit from STAR method)."""
        question_lower = question.lower()
        return any(
            re.search(pattern, question_lower) for pattern in self.BEHAVIORAL_PATTERNS
        )

    def _detect_question_phase(
        self, question_number: int, total_questions: int, question: str
    ) -> str:
        """Detect the phase of an interview question.

        Args:
            question_number: 1-indexed question number
            total_questions: Total number of questions
            question: The question text

        Returns:
            Phase string: "introduction", "qa", "candidate_questions", or "closing"
        """
        question_lower = question.lower()

        # Introduction phase detection (first questions or greeting patterns)
        if question_number <= 1:
            return "introduction"
        if any(
            p in question_lower
            for p in [
                "tell me about yourself",
                "introduce yourself",
                "walk me through your background",
                "how are you",
            ]
        ):
            return "introduction"

        # Closing phase detection (last questions or closing patterns)
        if question_number >= total_questions:
            return "closing"
        if any(
            p in question_lower
            for p in [
                "any questions for me",
                "questions for us",
                "anything else",
                "before we wrap up",
            ]
        ):
            return "candidate_questions"

        # Main Q&A phase
        return "qa"

    def _aggregate_scores_by_phase(
        self,
        qa_details: list[dict],
        total_questions: int,
    ) -> dict:
        """Aggregate Q&A details into phase-based scores.

        Returns:
            Dictionary with phase -> {score, feedback, qa_count}
        """
        phases = {
            "introduction": {"scores": [], "feedback": [], "qa_count": 0},
            "qa": {"scores": [], "feedback": [], "qa_count": 0},
            "candidate_questions": {"scores": [], "feedback": [], "qa_count": 0},
            "closing": {"scores": [], "feedback": [], "qa_count": 0},
        }

        for qa in qa_details:
            if qa.get("skipped"):
                continue

            q_num = qa.get("question_number", 1)
            question = qa.get("question", "")

            # Use stored phase if available, otherwise detect
            raw_phase = qa.get("phase")
            if raw_phase:
                # Normalize engine states to report phases
                if raw_phase in ["greeting", "interviewer_intro", "introduction"]:
                    phase = "introduction"
                elif raw_phase in ["candidate_questions"]:
                    phase = "candidate_questions"
                elif raw_phase in ["closing"]:
                    phase = "closing"
                else:
                    phase = "qa"
            else:
                phase = self._detect_question_phase(q_num, total_questions, question)

            scores = qa.get("scores", {})
            if scores and scores.get("overall"):
                phases[phase]["scores"].append(scores["overall"])
                phases[phase]["qa_count"] += 1
                if qa.get("feedback"):
                    phases[phase]["feedback"].append(qa["feedback"][:100])

        # Calculate averages
        result = {}
        for phase, data in phases.items():
            if data["scores"]:
                result[phase] = {
                    "score": round(sum(data["scores"]) / len(data["scores"])),
                    "feedback": data["feedback"][:3],  # Top 3 feedback items
                    "qa_count": data["qa_count"],
                }

        return result

    def _calculate_benchmark_comparison(
        self,
        overall_score: int,
        benchmark_data: dict,
    ) -> str:
        """Determine how candidate compares to benchmarks.

        Returns:
            "above", "at", or "below" average
        """
        benchmarks = benchmark_data.get("benchmarks", {})
        overall_bench = benchmarks.get("overall", {})
        avg = overall_bench.get("average", 70)

        if overall_score >= avg + 10:
            return "above"
        elif overall_score >= avg - 5:
            return "at"
        else:
            return "below"

    async def _run_enhanced_analysis(
        self,
        qa_pairs: list[dict],
        qa_details: list[dict],
        grading_scale: str = "normal",
    ) -> dict:
        """Run enhanced analysis on Q&A pairs (Unified)."""
        star_questions = []
        communication_scores = []
        problem_solving_scores = []
        leadership_scores = []
        answer_structures = []

        logger.debug(
            f"Starting unified enhanced analysis for {len(qa_pairs)} questions..."
        )

        for i, pair in enumerate(qa_pairs):
            question = pair.get("question", "")
            answer = pair.get("answer", "")
            if not answer or answer == "[skipped]":
                continue

            word_count = len(answer.split())

            try:
                # Use unified analysis (1 call instead of 4)
                analysis = await self.llm.analyze_enhanced_metrics(
                    question, answer, word_count, grading_scale=grading_scale
                )

                # Extract STAR
                star = analysis.get("star_analysis", {})
                star_questions.append(
                    {
                        "question_number": i + 1,
                        "question": question[:100],
                        "is_behavioral": self._is_behavioral_question(question),
                        **star,
                    }
                )

                # Extract Communication
                comm = analysis.get("communication", {})
                communication_scores.append(comm.get("overall_communication_score", 50))
                answer_structures.append(
                    {
                        "question_number": i + 1,
                        "word_count": word_count,
                        "structure_quality": comm.get("structure_quality", "fair"),
                        "uses_metrics": comm.get("uses_metrics", False),
                        "has_specific_examples": comm.get(
                            "has_specific_examples", False
                        ),
                        "specificity_score": comm.get("specificity_score", 50),
                    }
                )

                # Extract Problem Solving
                ps = analysis.get("problem_solving", {})
                problem_solving_scores.append(ps.get("problem_solving_score", 50))

                # Extract Leadership
                lead = analysis.get("leadership", {})
                leadership_scores.append(lead.get("leadership_score", 40))

                logger.debug(f"Q{i+1} enhanced analysis complete")

            except Exception as e:
                logger.warning(f"Enhanced analysis failed for Q{i+1}: {e}")

        # Aggregate scores
        avg_comm = (
            round(sum(communication_scores) / len(communication_scores))
            if communication_scores
            else None
        )
        avg_ps = (
            round(sum(problem_solving_scores) / len(problem_solving_scores))
            if problem_solving_scores
            else None
        )
        avg_lead = (
            round(sum(leadership_scores) / len(leadership_scores))
            if leadership_scores
            else None
        )

        # STAR summary
        star_analysis = None
        if star_questions:
            overall_star_scores = [
                q.get("overall_star_score", 0)
                for q in star_questions
                if q.get("overall_star_score")
            ]
            star_analysis = {
                "overall_star_score": (
                    round(sum(overall_star_scores) / len(overall_star_scores))
                    if overall_star_scores
                    else 0
                ),
                "questions": star_questions,
                "behavioral_questions_count": sum(
                    1 for q in star_questions if q.get("is_behavioral")
                ),
                "recommendations": list(
                    set(
                        q.get("improvement_suggestion", "")
                        for q in star_questions
                        if q.get("improvement_suggestion")
                    )
                )[:3],
            }

        # Structure summary
        answer_structure_analysis = None
        if answer_structures:
            specificity_scores = [
                a.get("specificity_score", 50) for a in answer_structures
            ]
            examples_count = sum(
                1 for a in answer_structures if a.get("has_specific_examples")
            )
            answer_structure_analysis = {
                "average_word_count": round(
                    sum(a["word_count"] for a in answer_structures)
                    / len(answer_structures)
                ),
                "specificity_score": round(
                    sum(specificity_scores) / len(specificity_scores)
                ),
                "examples_usage_score": round(
                    (examples_count / len(answer_structures)) * 100
                ),
                "questions": answer_structures,
            }

        return {
            "star_analysis": star_analysis,
            "answer_structure_analysis": answer_structure_analysis,
            "communication_score": avg_comm,
            "problem_solving_score": avg_ps,
            "leadership_score": avg_lead,
        }
