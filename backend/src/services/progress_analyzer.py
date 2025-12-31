"""Progress analyzer for trend calculation and insights."""

from datetime import datetime, timedelta
from typing import Optional
from dataclasses import dataclass
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.session import InterviewSession, SessionStatus
from src.models.report import PerformanceReport


@dataclass
class ProgressTrend:
    """A trend data point."""
    date: str
    score: float
    sessions_count: int


@dataclass
class CategoryProgress:
    """Progress in a specific category."""
    category: str
    current_score: float
    previous_score: float
    change: float
    trend: str  # 'up', 'down', 'stable'


@dataclass
class ProgressSummary:
    """Complete progress summary for a profile."""
    total_sessions: int
    completed_sessions: int
    average_score: Optional[float]
    score_trend: list[ProgressTrend]
    category_averages: dict[str, float]
    category_progress: list[CategoryProgress]
    improvement_areas: list[str]
    strengths: list[str]
    streak_days: int
    best_score: Optional[float]
    worst_score: Optional[float]


class ProgressAnalyzer:
    """Service for analyzing user progress over time."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_progress_summary(
        self,
        profile_id: str,
        days: int = 30,
    ) -> ProgressSummary:
        """Get comprehensive progress summary for a profile."""
        # Get all reports for the profile
        reports = await self._get_reports_for_period(profile_id, days)

        # Calculate basic stats
        total_sessions = await self._get_total_sessions(profile_id)
        completed_sessions = len(reports)

        if not reports:
            return ProgressSummary(
                total_sessions=total_sessions,
                completed_sessions=0,
                average_score=None,
                score_trend=[],
                category_averages={},
                category_progress=[],
                improvement_areas=[],
                strengths=[],
                streak_days=0,
                best_score=None,
                worst_score=None,
            )

        # Calculate score trend by day
        score_trend = await self._calculate_score_trend(reports)

        # Calculate category averages
        category_averages = self._calculate_category_averages(reports)

        # Calculate category progress (comparing recent vs older)
        category_progress = self._calculate_category_progress(reports)

        # Identify strengths and improvement areas
        strengths, improvement_areas = self._identify_strengths_and_weaknesses(
            category_averages
        )

        # Calculate streak
        streak_days = await self._calculate_streak(profile_id)

        # Get best/worst scores
        scores = [r.overall_score for r in reports if r.overall_score]
        best_score = max(scores) if scores else None
        worst_score = min(scores) if scores else None
        average_score = sum(scores) / len(scores) if scores else None

        return ProgressSummary(
            total_sessions=total_sessions,
            completed_sessions=completed_sessions,
            average_score=round(average_score, 1) if average_score else None,
            score_trend=score_trend,
            category_averages=category_averages,
            category_progress=category_progress,
            improvement_areas=improvement_areas,
            strengths=strengths,
            streak_days=streak_days,
            best_score=best_score,
            worst_score=worst_score,
        )

    async def _get_reports_for_period(
        self,
        profile_id: str,
        days: int,
    ) -> list[PerformanceReport]:
        """Get all reports for a profile within a time period."""
        start_date = datetime.utcnow() - timedelta(days=days)

        # Join through InterviewSession since PerformanceReport doesn't have profile_id
        result = await self.db.execute(
            select(PerformanceReport)
            .join(InterviewSession, PerformanceReport.session_id == InterviewSession.id)
            .where(
                InterviewSession.profile_id == profile_id,
                PerformanceReport.generated_at >= start_date,
            )
            .order_by(PerformanceReport.generated_at)
        )
        return list(result.scalars().all())

    async def _get_total_sessions(self, profile_id: str) -> int:
        """Get total session count."""
        result = await self.db.execute(
            select(func.count()).select_from(InterviewSession).where(
                InterviewSession.profile_id == profile_id
            )
        )
        return result.scalar() or 0

    async def _calculate_score_trend(
        self,
        reports: list[PerformanceReport],
    ) -> list[ProgressTrend]:
        """Calculate daily score trend."""
        if not reports:
            return []

        # Group by date
        daily_scores: dict[str, list[float]] = {}

        for report in reports:
            if report.overall_score and report.generated_at:
                date_key = report.generated_at.strftime("%Y-%m-%d")
                if date_key not in daily_scores:
                    daily_scores[date_key] = []
                daily_scores[date_key].append(report.overall_score)

        # Calculate daily averages
        trends = []
        for date_key in sorted(daily_scores.keys()):
            scores = daily_scores[date_key]
            trends.append(ProgressTrend(
                date=date_key,
                score=round(sum(scores) / len(scores), 1),
                sessions_count=len(scores),
            ))

        return trends

    def _calculate_category_averages(
        self,
        reports: list[PerformanceReport],
    ) -> dict[str, float]:
        """Calculate average scores by category including enhanced metrics."""
        categories = {
            # Core categories
            "clarity": [],
            "technical_accuracy": [],
            "confidence": [],
            "relevance": [],
            # Enhanced behavioral categories
            "communication": [],
            "problem_solving": [],
            "leadership": [],
            "star_method": [],
            "specificity": [],
            "examples_usage": [],
        }

        for report in reports:
            # Core scores
            if report.clarity_score:
                categories["clarity"].append(report.clarity_score)
            if report.technical_accuracy_score:
                categories["technical_accuracy"].append(report.technical_accuracy_score)
            if report.confidence_score:
                categories["confidence"].append(report.confidence_score)
            if report.relevance_score:
                categories["relevance"].append(report.relevance_score)

            # Enhanced scores
            if report.communication_score:
                categories["communication"].append(report.communication_score)
            if report.problem_solving_score:
                categories["problem_solving"].append(report.problem_solving_score)
            if report.leadership_score:
                categories["leadership"].append(report.leadership_score)

            # STAR method score from JSON
            if report.star_analysis:
                star_score = report.star_analysis.get("overall_star_score")
                if star_score:
                    categories["star_method"].append(star_score)

            # Answer structure scores from JSON
            if report.answer_structure_analysis:
                specificity = report.answer_structure_analysis.get("specificity_score")
                examples = report.answer_structure_analysis.get("examples_usage_score")
                if specificity:
                    categories["specificity"].append(specificity)
                if examples:
                    categories["examples_usage"].append(examples)

        averages = {}
        for category, scores in categories.items():
            if scores:
                averages[category] = round(sum(scores) / len(scores), 1)

        return averages

    def _calculate_category_progress(
        self,
        reports: list[PerformanceReport],
    ) -> list[CategoryProgress]:
        """Calculate progress in each category comparing recent vs older."""
        if len(reports) < 2:
            return []

        # Split into recent and older halves
        mid = len(reports) // 2
        older = reports[:mid]
        recent = reports[mid:]

        older_avgs = self._calculate_category_averages(older)
        recent_avgs = self._calculate_category_averages(recent)

        progress = []
        category_labels = {
            # Core categories
            "clarity": "Clear Communication",
            "technical_accuracy": "Technical Accuracy",
            "confidence": "Confidence",
            "relevance": "Answer Relevance",
            # Enhanced behavioral categories
            "communication": "Communication Skills",
            "problem_solving": "Problem Solving",
            "leadership": "Leadership & Initiative",
            "star_method": "STAR Method Usage",
            "specificity": "Answer Specificity",
            "examples_usage": "Use of Examples",
        }

        for category, label in category_labels.items():
            old_score = older_avgs.get(category, 0)
            new_score = recent_avgs.get(category, 0)

            # Skip if no data for this category
            if old_score == 0 and new_score == 0:
                continue

            change = new_score - old_score

            if abs(change) < 3:
                trend = "stable"
            elif change > 0:
                trend = "up"
            else:
                trend = "down"

            progress.append(CategoryProgress(
                category=label,
                current_score=new_score,
                previous_score=old_score,
                change=round(change, 1),
                trend=trend,
            ))

        return progress

    def _identify_strengths_and_weaknesses(
        self,
        category_averages: dict[str, float],
    ) -> tuple[list[str], list[str]]:
        """Identify top strengths and areas for improvement with actionable feedback."""
        if not category_averages:
            return [], []

        # Map categories to display labels and improvement suggestions
        category_config = {
            # Core categories
            "clarity": {
                "label": "Clear and structured responses",
                "improvement": "Structure answers with clear beginning, middle, and end",
            },
            "technical_accuracy": {
                "label": "Technical knowledge and accuracy",
                "improvement": "Review core concepts and explain your reasoning step-by-step",
            },
            "confidence": {
                "label": "Confident delivery",
                "improvement": "Practice answers aloud and use assertive language",
            },
            "relevance": {
                "label": "Relevant and focused answers",
                "improvement": "Listen carefully and tie answers back to what was asked",
            },
            # Enhanced behavioral categories
            "communication": {
                "label": "Strong communication skills",
                "improvement": "Slow down, pause between points, and check understanding",
            },
            "problem_solving": {
                "label": "Analytical problem-solving approach",
                "improvement": "Walk through your reasoning process step-by-step",
            },
            "leadership": {
                "label": "Leadership and initiative",
                "improvement": "Highlight times you took ownership or influenced outcomes",
            },
            "star_method": {
                "label": "Effective use of STAR method",
                "improvement": "Use Situation-Task-Action-Result format for behavioral questions",
            },
            "specificity": {
                "label": "Specific and detailed examples",
                "improvement": "Include concrete numbers, metrics, and specific outcomes",
            },
            "examples_usage": {
                "label": "Rich use of real examples",
                "improvement": "Prepare 3-5 diverse examples from your experience",
            },
        }

        # Sort by score
        sorted_cats = sorted(
            category_averages.items(),
            key=lambda x: x[1],
            reverse=True,
        )

        strengths = []
        improvement_areas = []

        for category, score in sorted_cats:
            config = category_config.get(category)
            if not config:
                continue

            if score >= 75:
                strengths.append(config["label"])
            elif score < 60:
                # Use the improvement suggestion for areas needing work
                improvement_areas.append(config["improvement"])

        return strengths[:5], improvement_areas[:5]

    async def _calculate_streak(self, profile_id: str) -> int:
        """Calculate consecutive days with completed sessions."""
        # Get sessions ordered by date
        result = await self.db.execute(
            select(InterviewSession)
            .where(
                InterviewSession.profile_id == profile_id,
                InterviewSession.status == SessionStatus.COMPLETED.value,
            )
            .order_by(InterviewSession.created_at.desc())
        )
        sessions = list(result.scalars().all())

        if not sessions:
            return 0

        streak = 0
        current_date = datetime.utcnow().date()

        # Get unique dates with sessions
        session_dates = set()
        for session in sessions:
            if session.created_at:
                session_dates.add(session.created_at.date())

        # Count consecutive days from today
        while current_date in session_dates or (
            current_date == datetime.utcnow().date() and
            (current_date - timedelta(days=1)) in session_dates
        ):
            if current_date in session_dates:
                streak += 1
            current_date -= timedelta(days=1)

            # Prevent infinite loop
            if streak > 365:
                break

        return streak

    async def get_comparison_with_previous_period(
        self,
        profile_id: str,
        days: int = 30,
    ) -> dict:
        """Compare current period with previous period."""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        prev_start_date = start_date - timedelta(days=days)

        # Current period reports (join through InterviewSession for profile_id)
        current_result = await self.db.execute(
            select(PerformanceReport)
            .join(InterviewSession, PerformanceReport.session_id == InterviewSession.id)
            .where(
                InterviewSession.profile_id == profile_id,
                PerformanceReport.generated_at >= start_date,
                PerformanceReport.generated_at < end_date,
            )
        )
        current_reports = list(current_result.scalars().all())

        # Previous period reports (join through InterviewSession for profile_id)
        prev_result = await self.db.execute(
            select(PerformanceReport)
            .join(InterviewSession, PerformanceReport.session_id == InterviewSession.id)
            .where(
                InterviewSession.profile_id == profile_id,
                PerformanceReport.generated_at >= prev_start_date,
                PerformanceReport.generated_at < start_date,
            )
        )
        prev_reports = list(prev_result.scalars().all())

        def avg_score(reports: list[PerformanceReport]) -> Optional[float]:
            scores = [r.overall_score for r in reports if r.overall_score]
            return round(sum(scores) / len(scores), 1) if scores else None

        current_avg = avg_score(current_reports)
        prev_avg = avg_score(prev_reports)

        change = None
        if current_avg and prev_avg:
            change = round(current_avg - prev_avg, 1)

        return {
            "current_period": {
                "sessions": len(current_reports),
                "average_score": current_avg,
            },
            "previous_period": {
                "sessions": len(prev_reports),
                "average_score": prev_avg,
            },
            "change": change,
            "trend": "up" if change and change > 0 else "down" if change and change < 0 else "stable",
        }
