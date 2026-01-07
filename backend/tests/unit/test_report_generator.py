"""Unit tests for report_generator.py."""

from dataclasses import dataclass
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.services.report_generator import ReportGenerator

# =============================================================================
# Mock JD Analysis for Testing
# =============================================================================


@dataclass
class MockJDAnalysis:
    """Mock JDAnalysisResult for testing."""

    job_title: str | None = "Software Engineer"
    key_technologies: list[str] | None = None

    def __post_init__(self):
        if self.key_technologies is None:
            self.key_technologies = ["Python", "JavaScript", "React"]

    def required_skills(self) -> list[str]:
        """Return required skills list."""
        return self.key_technologies or []


# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def mock_db():
    """Create a mock database session."""
    db = AsyncMock()
    return db


@pytest.fixture
def generator(mock_db, mock_llm):
    """Create ReportGenerator with mock dependencies."""
    return ReportGenerator(db=mock_db, llm=mock_llm)


# =============================================================================
# Task 1: Test Scoring Calculations
# =============================================================================


class TestScoringCalculations:
    """Tests for scoring calculation methods."""

    def test_calculate_overall_score_weighted_average(self, generator):
        """Calculate weighted average of component scores."""
        scores = {
            "clarity": 80,
            "technical_accuracy": 90,
            "confidence": 70,
            "relevance": 60,
        }
        # Weights: clarity=0.25, tech=0.35, conf=0.20, rel=0.20
        # Expected: (80*0.25 + 90*0.35 + 70*0.20 + 60*0.20) / 1.0 = 77.5 -> 78
        result = generator._calculate_overall_score(scores)
        assert result == 78

    def test_calculate_overall_score_handles_missing_clarity(self, generator):
        """Handle missing clarity score gracefully."""
        scores = {
            "technical_accuracy": 80,
            "confidence": 70,
            "relevance": 60,
        }
        # Only 3 weights sum to 0.75
        # Expected: (80*0.35 + 70*0.20 + 60*0.20) / 0.75 = 54 / 0.75 = 72
        result = generator._calculate_overall_score(scores)
        assert result == 72

    def test_calculate_overall_score_handles_empty(self, generator):
        """Return 0 when no scores provided."""
        result = generator._calculate_overall_score({})
        assert result == 0

    def test_calculate_overall_score_single_score(self, generator):
        """Handle single score component."""
        scores = {"clarity": 100}
        # Weight for clarity is 0.25, total = 100
        result = generator._calculate_overall_score(scores)
        assert result == 100  # 100 * 0.25 / 0.25 = 100

    def test_calculate_jd_match_score_exact_matches(self, generator):
        """Score skills that exactly match JD requirements."""
        skills_demonstrated = ["Python", "JavaScript", "React"]
        jd_analysis = MockJDAnalysis(key_technologies=["Python", "JavaScript", "React"])
        result = generator._calculate_jd_match_score(skills_demonstrated, jd_analysis)
        assert result == 100

    def test_calculate_jd_match_score_partial_matches(self, generator):
        """Score partially matching skills."""
        skills_demonstrated = ["Python"]
        jd_analysis = MockJDAnalysis(key_technologies=["Python", "JavaScript", "React"])
        # 1 out of 3 = 33%
        result = generator._calculate_jd_match_score(skills_demonstrated, jd_analysis)
        assert result == 33

    def test_calculate_jd_match_score_no_matches(self, generator):
        """Return 0 when no skills match."""
        skills_demonstrated = ["Go", "Rust"]
        jd_analysis = MockJDAnalysis(key_technologies=["Python", "JavaScript", "React"])
        result = generator._calculate_jd_match_score(skills_demonstrated, jd_analysis)
        assert result == 0

    def test_calculate_jd_match_score_empty_required(self, generator):
        """Return 70 (default) when no requirements."""
        skills_demonstrated = ["Python"]
        jd_analysis = MockJDAnalysis(key_technologies=[])
        result = generator._calculate_jd_match_score(skills_demonstrated, jd_analysis)
        assert result == 70

    def test_calculate_jd_match_score_case_insensitive(self, generator):
        """Match skills case-insensitively."""
        skills_demonstrated = ["PYTHON", "javascript"]
        jd_analysis = MockJDAnalysis(key_technologies=["python", "JavaScript"])
        result = generator._calculate_jd_match_score(skills_demonstrated, jd_analysis)
        assert result == 100


# =============================================================================
# Task 2: Test Question Classification
# =============================================================================


class TestQuestionClassification:
    """Tests for question classification methods."""

    def test_is_behavioral_question_tell_me_about(self, generator):
        """Detect 'tell me about a time' patterns."""
        question = (
            "Tell me about a time when you had to deal with a difficult colleague."
        )
        assert generator._is_behavioral_question(question) is True

    def test_is_behavioral_question_describe_situation(self, generator):
        """Detect 'describe a situation' patterns."""
        question = "Describe a situation where you had to make a tough decision."
        assert generator._is_behavioral_question(question) is True

    def test_is_behavioral_question_give_example(self, generator):
        """Detect 'give me an example' patterns."""
        question = "Give me an example of when you showed leadership."
        assert generator._is_behavioral_question(question) is True

    def test_is_behavioral_question_how_did_you_handle(self, generator):
        """Detect 'how did you handle' patterns."""
        question = "How did you handle the pressure during the deadline?"
        assert generator._is_behavioral_question(question) is True

    def test_is_behavioral_question_technical(self, generator):
        """Return False for technical questions."""
        question = "What is the difference between a list and a tuple in Python?"
        assert generator._is_behavioral_question(question) is False

    def test_is_behavioral_question_simple(self, generator):
        """Return False for simple questions."""
        question = "What is your expected salary?"
        assert generator._is_behavioral_question(question) is False

    def test_detect_question_phase_opening(self, generator):
        """Detect opening/intro phase questions."""
        question = "Tell me about yourself."
        phase = generator._detect_question_phase(1, 10, question)
        assert phase == "introduction"

    def test_detect_question_phase_first_question(self, generator):
        """First question is always introduction."""
        question = "What are your technical skills?"
        phase = generator._detect_question_phase(1, 10, question)
        assert phase == "introduction"

    def test_detect_question_phase_technical(self, generator):
        """Detect technical/qa phase questions."""
        question = "Explain how you would design a distributed cache."
        phase = generator._detect_question_phase(5, 10, question)
        assert phase == "qa"

    def test_detect_question_phase_closing(self, generator):
        """Detect closing phase - last question."""
        question = "Thank you for your time."
        phase = generator._detect_question_phase(10, 10, question)
        assert phase == "closing"

    def test_detect_question_phase_candidate_questions(self, generator):
        """Detect candidate questions phase."""
        question = "Do you have any questions for me?"
        phase = generator._detect_question_phase(8, 10, question)
        assert phase == "candidate_questions"


# =============================================================================
# Task 3: Test Aggregation Logic
# =============================================================================


class TestScoreAggregation:
    """Tests for score aggregation logic."""

    def test_aggregate_scores_by_phase_single(self, generator):
        """Aggregate scores for single phase."""
        qa_details = [
            {
                "question_number": 2,
                "question": "Explain your experience with Python.",
                "phase": "qa",
                "skipped": False,
                "scores": {"overall": 80, "clarity": 85, "technical_accuracy": 75},
                "feedback": "Good explanation.",
            }
        ]
        result = generator._aggregate_scores_by_phase(qa_details, 5)
        assert "qa" in result
        assert result["qa"]["score"] == 80
        assert result["qa"]["qa_count"] == 1

    def test_aggregate_scores_by_phase_multiple(self, generator):
        """Aggregate scores across multiple phases."""
        qa_details = [
            {
                "question_number": 1,
                "question": "Tell me about yourself.",
                "phase": "introduction",
                "skipped": False,
                "scores": {"overall": 90},
                "feedback": "Great intro!",
            },
            {
                "question_number": 2,
                "question": "Explain Python decorators.",
                "phase": "qa",
                "skipped": False,
                "scores": {"overall": 70},
                "feedback": "Needs more detail.",
            },
            {
                "question_number": 3,
                "question": "What is your approach to testing?",
                "phase": "qa",
                "skipped": False,
                "scores": {"overall": 80},
                "feedback": "Good structure.",
            },
        ]
        result = generator._aggregate_scores_by_phase(qa_details, 10)
        assert "introduction" in result
        assert result["introduction"]["score"] == 90
        assert "qa" in result
        assert result["qa"]["score"] == 75  # Average of 70 and 80
        assert result["qa"]["qa_count"] == 2

    def test_aggregate_scores_by_phase_skipped_ignored(self, generator):
        """Skipped questions should be ignored in aggregation."""
        qa_details = [
            {
                "question_number": 2,
                "question": "Technical question",
                "phase": "qa",
                "skipped": True,
                "scores": None,
                "feedback": "Skipped",
            },
            {
                "question_number": 3,
                "question": "Another question",
                "phase": "qa",
                "skipped": False,
                "scores": {"overall": 85},
                "feedback": "Good!",
            },
        ]
        result = generator._aggregate_scores_by_phase(qa_details, 5)
        assert "qa" in result
        assert result["qa"]["score"] == 85
        assert result["qa"]["qa_count"] == 1

    def test_aggregate_scores_by_phase_empty(self, generator):
        """Handle empty qa_details."""
        result = generator._aggregate_scores_by_phase([], 0)
        assert result == {}

    def test_empty_analysis_structure(self, generator):
        """Verify empty analysis has correct structure."""
        result = generator._empty_analysis()
        assert "scores" in result
        assert result["scores"]["clarity"] == 0
        assert result["scores"]["technical_accuracy"] == 0
        assert result["scores"]["confidence"] == 0
        assert result["scores"]["relevance"] == 0
        assert "feedback" in result
        assert result["feedback"] == []
        assert "qa_details" in result
        assert "summary" in result
        assert "recommendations" in result
        assert len(result["recommendations"]) > 0
        assert "strengths" in result
        assert "areas_for_improvement" in result

    def test_identify_strengths_and_improvements_high_scores(self, generator):
        """Identify strengths from high scores."""
        feedback_items = []
        scores = {
            "clarity": 85,
            "technical_accuracy": 90,
            "confidence": 75,
            "relevance": 82,
        }
        strengths, improvements = generator._identify_strengths_and_improvements(
            feedback_items, scores, None
        )
        assert "Clear and structured communication" in strengths
        assert "Technical accuracy and depth" in strengths
        assert "Relevant and focused responses" in strengths
        assert len(improvements) == 0  # No scores below 60

    def test_identify_strengths_and_improvements_low_scores(self, generator):
        """Identify improvements from low scores."""
        feedback_items = []
        scores = {
            "clarity": 55,
            "technical_accuracy": 50,
            "confidence": 85,
            "relevance": 45,
        }
        strengths, improvements = generator._identify_strengths_and_improvements(
            feedback_items, scores, None
        )
        assert "Confident delivery" in strengths
        assert "Clear and structured communication" in improvements
        assert "Technical accuracy and depth" in improvements
        assert "Relevant and focused responses" in improvements

    def test_calculate_benchmark_comparison_above(self, generator):
        """Return 'above' when score is significantly above average."""
        benchmark_data = {"benchmarks": {"overall": {"average": 70}}}
        result = generator._calculate_benchmark_comparison(85, benchmark_data)
        assert result == "above"

    def test_calculate_benchmark_comparison_at(self, generator):
        """Return 'at' when score is around average."""
        benchmark_data = {"benchmarks": {"overall": {"average": 70}}}
        result = generator._calculate_benchmark_comparison(72, benchmark_data)
        assert result == "at"

    def test_calculate_benchmark_comparison_below(self, generator):
        """Return 'below' when score is below average."""
        benchmark_data = {"benchmarks": {"overall": {"average": 70}}}
        result = generator._calculate_benchmark_comparison(55, benchmark_data)
        assert result == "below"


# =============================================================================
# Task 4: Test Report Generation with Mock LLM
# =============================================================================


class TestReportGeneration:
    """Tests for full report generation with mocked LLM."""

    @pytest.fixture
    def sample_session(self):
        """Create a sample session for testing."""
        session = MagicMock()
        session.id = "test-session-123"
        session.job_description_id = None
        session.grading_scale = "normal"
        session.video_enabled = False
        return session

    @pytest.mark.asyncio
    async def test_get_by_session_returns_none_when_not_found(self, generator, mock_db):
        """get_by_session returns None when no report exists."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        result = await generator.get_by_session("nonexistent-session")
        assert result is None

    @pytest.mark.asyncio
    async def test_analyze_interview_empty_qa_pairs(self, generator):
        """Return empty analysis when no Q&A pairs provided."""
        result = await generator._analyze_interview(
            qa_pairs=[],
            full_transcript="",
            job_description=None,
            jd_analysis=None,
        )
        assert result["scores"]["clarity"] == 0
        assert result["feedback"] == []
        assert "Complete the interview" in result["recommendations"][0]

    @pytest.mark.asyncio
    async def test_analyze_interview_with_skipped_answers(self, generator, mock_llm):
        """Handle Q&A pairs with skipped answers."""
        qa_pairs = [
            {
                "question": "Tell me about yourself.",
                "answer": "[skipped]",
                "phase": "introduction",
                "question_id": "q1",
                "answer_id": None,
            }
        ]
        result = await generator._analyze_interview(
            qa_pairs=qa_pairs,
            full_transcript="",
            job_description=None,
            jd_analysis=None,
        )
        # When all answers are skipped, returns empty analysis with modified summary
        # qa_details is empty because skipped items aren't preserved in empty analysis path
        assert result["qa_details"] == []
        assert "No candidate responses" in result["summary"]
        assert len(result["recommendations"]) > 0  # Has microphone tips

    @pytest.mark.asyncio
    async def test_generate_recommendations_low_clarity(self, generator):
        """Generate STAR method recommendation for low clarity."""
        feedback_items = []
        scores = {"clarity": 60, "technical_accuracy": 80}
        recommendations = await generator._generate_recommendations(
            feedback_items, scores, None
        )
        assert any("STAR" in rec for rec in recommendations)

    @pytest.mark.asyncio
    async def test_generate_recommendations_low_confidence(self, generator):
        """Generate practice recommendation for low confidence."""
        feedback_items = []
        scores = {"confidence": 60, "technical_accuracy": 80}
        recommendations = await generator._generate_recommendations(
            feedback_items, scores, None
        )
        assert any("Practice" in rec or "practice" in rec for rec in recommendations)

    @pytest.mark.asyncio
    async def test_generate_summary_excellent_performance(self, generator, mock_llm):
        """Generate summary for excellent performance."""
        mock_llm.set_response(
            "Outstanding interview performance with strong technical skills."
        )
        scores = {
            "clarity": 90,
            "technical_accuracy": 90,
            "confidence": 85,
            "relevance": 85,
        }
        result = await generator._generate_summary("Sample transcript", scores, None)
        assert "Outstanding" in result or len(result) > 10  # Got a response

    @pytest.mark.asyncio
    async def test_generate_summary_with_jd_analysis(self, generator, mock_llm):
        """Generate summary including JD context."""
        jd_analysis = MockJDAnalysis(job_title="Senior Python Developer")
        mock_llm.set_response(
            "For the Senior Python Developer role, performance was excellent."
        )
        scores = {"clarity": 85, "technical_accuracy": 85}
        result = await generator._generate_summary(
            "Sample transcript", scores, jd_analysis
        )
        # Either got a mocked response or fell back to base summary
        assert len(result) > 20  # Got some response
