"""Report generator for performance analysis."""

import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.report import PerformanceReport, FeedbackItem
from src.models.session import InterviewSession
from src.models.job_description import JobDescription
from src.models.snapshot import VideoSnapshot
from src.ai.llm import LLMService
from src.services.transcript_service import TranscriptService
from src.services.jd_analyzer import JDAnalyzer, JDAnalysisResult
from src.services.body_language_analyzer import BodyLanguageAnalyzer, SessionBodyLanguageSummary
from src.services.eye_contact_tracker import EyeContactTracker, EyeContactSummary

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
        print(f"[ReportGenerator] Starting report generation for session {session.id}")

        # Check if report already exists (with fresh query to avoid race conditions)
        existing = await self.get_by_session(session.id)
        if existing:
            print(f"[ReportGenerator] Report already exists for session {session.id}")
            return existing

        # Double-check with a direct query to handle race conditions
        from sqlalchemy import select
        result = await self.db.execute(
            select(PerformanceReport).where(PerformanceReport.session_id == session.id)
        )
        if result.scalar_one_or_none():
            print(f"[ReportGenerator] Report already exists (race condition check) for session {session.id}")
            return await self.get_by_session(session.id)

        # Get transcript service
        if not self.transcript_service:
            self.transcript_service = TranscriptService(self.db)

        # Get transcript data
        print(f"[ReportGenerator] Getting transcript data...")
        qa_pairs = await self.transcript_service.get_qa_pairs(session.id)
        full_transcript = await self.transcript_service.get_full_transcript_text(session.id)
        word_counts = await self.transcript_service.calculate_word_count(session.id)
        print(f"[ReportGenerator] Found {len(qa_pairs)} Q&A pairs, transcript length: {len(full_transcript)}")
        print(f"[ReportGenerator] Word counts by speaker: {word_counts}")

        # Debug: show first few Q&A pairs
        for i, (q, a) in enumerate(qa_pairs[:3]):
            q_preview = q[:60] if q else "(empty)"
            a_preview = a[:60] if a else "(empty)"
            print(f"[ReportGenerator] Q&A {i+1}: Q='{q_preview}...' A='{a_preview}'")

        # Debug: show raw transcript snippet
        if full_transcript:
            print(f"[ReportGenerator] Transcript preview:\n{full_transcript[:500]}...")

        # Get JD analysis if job_description_id is set on session
        jd_analysis: Optional[JDAnalysisResult] = None
        print(f"[ReportGenerator] Checking for job description (id: {session.job_description_id})...")
        if session.job_description_id and not job_description:
            jd_result = await self.db.execute(
                select(JobDescription).where(JobDescription.id == session.job_description_id)
            )
            jd_record = jd_result.scalar_one_or_none()
            if jd_record:
                job_description = jd_record.raw_text
                print(f"[ReportGenerator] Analyzing JD ({len(job_description)} chars)...")
                try:
                    jd_analysis = await self.jd_analyzer.analyze(job_description)
                    print(f"[ReportGenerator] JD analysis complete")
                except Exception as e:
                    print(f"[ReportGenerator] JD analysis failed: {e}")
        elif job_description:
            jd_analysis = await self.jd_analyzer.analyze(job_description)

        # Generate analysis using LLM
        print(f"[ReportGenerator] Starting interview analysis...")
        try:
            analysis = await self._analyze_interview(
                qa_pairs=qa_pairs,
                full_transcript=full_transcript,
                job_description=job_description,
                jd_analysis=jd_analysis,
            )
            print(f"[ReportGenerator] Interview analysis complete: {list(analysis.keys())}")
        except Exception as e:
            print(f"[ReportGenerator] Interview analysis failed: {e}")
            import traceback
            traceback.print_exc()
            raise

        # Calculate scores
        scores = analysis.get("scores", {})
        overall_score = self._calculate_overall_score(scores)

        # Create feedback items
        feedback_items = []
        for item_data in analysis.get("feedback", []):
            feedback_items.append(FeedbackItem(
                category=item_data.get("category", "general"),
                score=item_data.get("score", 70),
                feedback=item_data.get("feedback", ""),
                suggestion=item_data.get("suggestion", ""),
                timestamp=item_data.get("timestamp"),
            ))

        # Analyze nonverbal communication if video snapshots exist
        nonverbal_feedback = None
        # Check if session has snapshots (video was enabled)
        has_video = getattr(session, 'video_enabled', None)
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
            generated_at=datetime.now(timezone.utc),
        )

        self.db.add(report)
        await self.db.commit()
        await self.db.refresh(report)
        print(f"[ReportGenerator] Report saved! ID: {report.id}, Overall score: {report.overall_score}")
        return report

    async def _analyze_interview(
        self,
        qa_pairs: list[tuple[str, str]],
        full_transcript: str,
        job_description: Optional[str] = None,
        jd_analysis: Optional[JDAnalysisResult] = None,
    ) -> dict:
        """Use LLM to analyze the interview and generate feedback."""
        if not qa_pairs:
            return self._empty_analysis()

        # Analyze each Q&A pair
        feedback_items = []
        qa_details = []  # Per-question details for review
        all_scores = {"clarity": [], "technical_accuracy": [], "confidence": [], "relevance": []}
        skills_demonstrated = []

        analyzed_count = 0
        for i, (question, answer) in enumerate(qa_pairs):
            if not answer or answer == "[skipped]":
                print(f"[ReportGenerator] Skipping Q&A {i+1} (empty or skipped)")
                # Still add to qa_details with empty answer indicator
                qa_details.append({
                    "question_number": i + 1,
                    "question": question,
                    "answer": "",
                    "skipped": True,
                    "scores": None,
                    "feedback": "No response captured for this question.",
                })
                continue

            print(f"[ReportGenerator] Analyzing Q&A {i+1}/{len(qa_pairs)}: Q='{question[:50]}...' A='{answer[:50]}...'")
            analysis = await self.llm.analyze_response(
                question=question,
                response=answer,
                job_description=job_description,
            )
            analyzed_count += 1
            print(f"[ReportGenerator] Q&A {i+1} analysis: scores={analysis.get('clarity_score', 'N/A')}/{analysis.get('technical_accuracy_score', 'N/A')}/{analysis.get('confidence_score', 'N/A')}/{analysis.get('relevance_score', 'N/A')}")

            if analysis:
                # Calculate overall score from individual scores
                clarity = analysis.get("clarity_score", 70)
                technical = analysis.get("technical_accuracy_score", 70)
                confidence = analysis.get("confidence_score", 70)
                relevance = analysis.get("relevance_score", 70)
                overall = (clarity + technical + confidence + relevance) // 4

                feedback_items.append({
                    "category": analysis.get("category", "general"),
                    "score": overall,
                    "feedback": analysis.get("feedback", ""),
                    "suggestion": analysis.get("suggestion", ""),
                })

                # Add to qa_details for per-question review
                qa_details.append({
                    "question_number": i + 1,
                    "question": question,
                    "answer": answer,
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
                })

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

        print(f"[ReportGenerator] Analyzed {analyzed_count}/{len(qa_pairs)} Q&A pairs")
        print(f"[ReportGenerator] Collected scores: clarity={len(all_scores['clarity'])} tech={len(all_scores['technical_accuracy'])} conf={len(all_scores['confidence'])} rel={len(all_scores['relevance'])}")
        print(f"[ReportGenerator] Feedback items collected: {len(feedback_items)}")

        # If no Q&A pairs were actually analyzed (all had empty answers), return empty analysis
        if analyzed_count == 0:
            print("[ReportGenerator] No Q&A pairs were analyzed - returning empty analysis")
            empty = self._empty_analysis()
            empty["summary"] = "No candidate responses were captured during this session. Please ensure your microphone is working and speak clearly after each question."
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
            base_summary = f"For the {jd_analysis.job_title} position, {base_summary.lower()}"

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
            jd_context={
                "job_title": jd_analysis.job_title if jd_analysis else None,
                "key_skills": jd_analysis.key_technologies[:5] if jd_analysis else [],
            } if jd_analysis else None,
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
                strengths.append(f"Strong alignment with {jd_analysis.job_title or 'job'} requirements")
            elif jd_score < 60:
                improvements.append(f"Better demonstrate skills required for {jd_analysis.job_title or 'the role'}")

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
                eye_contact = await self.eye_contact_tracker.analyze_session(
                    snapshot_paths
                )

            # Combine results
            observations = []
            recommendations = []

            if body_language and body_language.successful_analyses > 0:
                observations.append({
                    "type": "posture",
                    "rating": body_language.overall_rating.value,
                    "score": round(body_language.average_posture_score * 100),
                    "detail": f"Posture was rated {body_language.overall_rating.value} with "
                              f"{body_language.slouching_percentage:.0f}% slouching detected.",
                })

                # Add gesture observations
                for gesture, count in body_language.common_gestures[:3]:
                    if count > 1:
                        observations.append({
                            "type": "gesture",
                            "gesture": gesture.value,
                            "count": count,
                            "detail": f"Detected '{gesture.value}' gesture {count} times.",
                        })

                recommendations.extend(body_language.recommendations[:2])

            if eye_contact and eye_contact.total_frames > 0:
                observations.append({
                    "type": "eye_contact",
                    "percentage": eye_contact.eye_contact_percentage,
                    "consistency": round(eye_contact.consistency_score * 100),
                    "detail": f"Maintained eye contact {eye_contact.eye_contact_percentage:.0f}% of the time.",
                })

                recommendations.extend(eye_contact.recommendations[:2])

            if not observations:
                return None

            return {
                "eye_contact_percentage": eye_contact.eye_contact_percentage if eye_contact else 0.0,
                "observations": observations,
                "posture_notes": (
                    f"Overall posture: {body_language.overall_rating.value}"
                    if body_language else None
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
