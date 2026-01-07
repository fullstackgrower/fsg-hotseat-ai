"""Unit tests for question_generator.py."""

import pytest

from src.services.json_utils import robust_json_parse
from src.services.question_generator import (
    InterviewQuestion,
    QuestionDifficulty,
    QuestionGenerator,
    QuestionType,
)


class TestRobustJsonParse:
    """Tests for robust_json_parse function."""

    def test_valid_json(self):
        """Parse clean JSON."""
        text = '{"question": "What is your experience?", "type": "behavioral"}'
        result = robust_json_parse(text)
        assert result is not None
        assert result["question"] == "What is your experience?"
        assert result["type"] == "behavioral"

    def test_json_with_markdown_block(self):
        """Parse JSON wrapped in ```json blocks."""
        text = '```json\n{"question": "Tell me about yourself."}\n```'
        result = robust_json_parse(text)
        assert result is not None
        assert result["question"] == "Tell me about yourself."

    def test_json_with_plain_markdown(self):
        """Parse JSON wrapped in ``` blocks without json specifier."""
        text = '```\n{"question": "Describe your skills."}\n```'
        result = robust_json_parse(text)
        assert result is not None
        assert result["question"] == "Describe your skills."

    def test_json_with_surrounding_text(self):
        """Parse JSON embedded in explanatory text."""
        text = 'Here is your question:\n{"question": "What motivates you?"}\nThis is a good behavioral question.'
        result = robust_json_parse(text)
        assert result is not None
        assert result["question"] == "What motivates you?"

    def test_json_with_trailing_comma(self):
        """Handle trailing commas in JSON."""
        text = '{"question": "Test question", "type": "technical",}'
        result = robust_json_parse(text)
        assert result is not None
        assert result["question"] == "Test question"

    def test_malformed_json_returns_none(self):
        """Return None for completely unparseable content."""
        text = "This is just plain text with no JSON at all"
        result = robust_json_parse(text)
        assert result is None

    def test_empty_string_returns_none(self):
        """Return None for empty string."""
        result = robust_json_parse("")
        assert result is None

    def test_whitespace_only_returns_none(self):
        """Return None for whitespace-only string."""
        result = robust_json_parse("   \n\t  ")
        assert result is None

    def test_incomplete_json_fixed(self):
        """Handle incomplete JSON with missing closing brace."""
        text = '{"question": "Tell me about Python"'
        result = robust_json_parse(text)
        assert result is not None
        assert "question" in result

    def test_extracts_question_field_from_partial(self):
        """Extract question field from partially valid JSON."""
        text = '{"question": "What are your strengths?", "other_field": "truncated...'
        result = robust_json_parse(text)
        assert result is not None
        assert "strengths" in result.get("question", "")


class TestQuestionGeneratorHelpers:
    """Tests for QuestionGenerator helper methods."""

    @pytest.fixture
    def generator(self):
        """Create QuestionGenerator without LLM."""
        return QuestionGenerator(llm=None)

    def test_clean_question_text_replaces_company_placeholder(self, generator):
        """Replace [Company] placeholder with actual name."""
        text = "Why do you want to work at [Company]?"
        result = generator._clean_question_text(text, "TechCorp")
        assert "[Company]" not in result
        assert "TechCorp" in result

    def test_clean_question_text_replaces_company_name_placeholder(self, generator):
        """Replace [Company Name] placeholder with actual name."""
        text = "What interests you about [Company Name]?"
        result = generator._clean_question_text(text, "Acme Inc")
        assert "[Company Name]" not in result
        assert "Acme Inc" in result

    def test_clean_question_text_handles_none_company(self, generator):
        """Use generic company name when None provided."""
        text = "Why do you want to join [Company]?"
        result = generator._clean_question_text(text, None)
        assert "[Company]" not in result
        assert "our company" in result

    def test_clean_question_text_handles_empty_text(self, generator):
        """Return empty string for empty input."""
        result = generator._clean_question_text("", "TechCorp")
        assert result == ""

    def test_weighted_choice_returns_valid_key(self, generator):
        """Weighted choice returns one of the provided keys."""
        weights = {"technical": 0.5, "behavioral": 0.3, "situational": 0.2}
        result = generator._weighted_choice(weights)
        assert result in weights

    def test_weighted_choice_respects_zero_weights(self, generator):
        """Items with zero weight are never selected."""
        weights = {"only_option": 1.0, "never_selected": 0.0}
        # Run multiple times to be sure
        for _ in range(10):
            result = generator._weighted_choice(weights)
            assert result == "only_option"

    def test_get_type_weights_returns_balanced_default(self, generator):
        """Return balanced weights for unknown persona style."""
        weights = generator._get_type_weights("unknown_style")
        assert isinstance(weights, dict)
        assert len(weights) > 0
        assert sum(weights.values()) == pytest.approx(1.0, rel=0.01)

    def test_get_type_weights_returns_technical_style(self, generator):
        """Technical style weights favor technical questions."""
        weights = generator._get_type_weights("technical")
        assert weights.get("technical", 0) > 0.3  # Should be dominant

    def test_get_type_weights_custom_overrides_default(self, generator):
        """Custom weights override default persona weights."""
        custom = {"behavioral": 100, "technical": 0}
        weights = generator._get_type_weights("technical", custom_weights=custom)
        assert weights["behavioral"] == 1.0
        assert weights["technical"] == 0.0


class TestTemplateGeneration:
    """Tests for template-based question generation."""

    @pytest.fixture
    def generator(self):
        """Create QuestionGenerator without LLM."""
        return QuestionGenerator(llm=None)

    def test_template_generate_behavioral(self, generator):
        """Generate behavioral question from templates."""
        question = generator._template_generate_question(
            QuestionType.BEHAVIORAL, QuestionDifficulty.MEDIUM, "leadership"
        )
        assert isinstance(question, InterviewQuestion)
        assert question.question_type == QuestionType.BEHAVIORAL
        assert question.difficulty == QuestionDifficulty.MEDIUM
        assert len(question.question) > 10

    def test_template_generate_technical(self, generator):
        """Generate technical question from templates."""
        question = generator._template_generate_question(
            QuestionType.TECHNICAL, QuestionDifficulty.HARD, "Python"
        )
        assert isinstance(question, InterviewQuestion)
        assert question.question_type == QuestionType.TECHNICAL
        assert "Python" in question.question or "Python" in question.topic

    def test_template_generate_situational(self, generator):
        """Generate situational question from templates."""
        question = generator._template_generate_question(
            QuestionType.SITUATIONAL, QuestionDifficulty.EASY, "teamwork"
        )
        assert isinstance(question, InterviewQuestion)
        assert question.question_type == QuestionType.SITUATIONAL

    def test_template_generate_includes_follow_ups(self, generator):
        """Generated questions include follow-up prompts."""
        question = generator._template_generate_question(
            QuestionType.BEHAVIORAL, QuestionDifficulty.MEDIUM, "problem_solving"
        )
        assert len(question.follow_ups) > 0

    def test_template_generate_includes_evaluation_criteria(self, generator):
        """Generated questions include evaluation criteria."""
        question = generator._template_generate_question(
            QuestionType.TECHNICAL, QuestionDifficulty.MEDIUM, "databases"
        )
        assert len(question.evaluation_criteria) > 0

    def test_template_generate_default_fallback(self, generator):
        """Unknown question types fall back to experience question."""
        question = generator._template_generate_question(
            QuestionType.EXPERIENCE, QuestionDifficulty.MEDIUM, "general"
        )
        assert isinstance(question, InterviewQuestion)
        assert (
            "experience" in question.question.lower()
            or "general" in question.question.lower()
        )


class TestQuestionGeneration:
    """Tests for full question generation with mocked LLM."""

    @pytest.fixture
    def mock_generator(self, mock_llm):
        """Create QuestionGenerator with mock LLM."""
        return QuestionGenerator(llm=mock_llm)

    @pytest.mark.asyncio
    async def test_generate_questions_returns_list(self, mock_generator):
        """Generate returns list of InterviewQuestion objects."""
        questions = await mock_generator.generate_questions(num_questions=3)
        assert isinstance(questions, list)
        # May fallback to templates if LLM mock not configured
        assert all(isinstance(q, InterviewQuestion) for q in questions)

    @pytest.mark.asyncio
    async def test_generate_questions_respects_count(self, mock_generator):
        """Requested count matches returned count."""
        num = 5
        questions = await mock_generator.generate_questions(num_questions=num)
        assert len(questions) == num

    @pytest.mark.asyncio
    async def test_generate_questions_with_no_llm(self):
        """Falls back to templates when no LLM available."""
        generator = QuestionGenerator(llm=None)
        questions = await generator.generate_questions(num_questions=3)
        assert len(questions) == 3
        assert all(isinstance(q, InterviewQuestion) for q in questions)

    @pytest.mark.asyncio
    async def test_generate_single_question_fallback(self, mock_generator):
        """Single question generation falls back to template."""
        question = await mock_generator._generate_single_question(
            question_type="behavioral",
            difficulty=QuestionDifficulty.MEDIUM,
            topic="communication",
            jd_analysis=None,
            resume_data=None,
        )
        assert isinstance(question, InterviewQuestion)
        assert question.question_type == QuestionType.BEHAVIORAL

    @pytest.mark.asyncio
    async def test_generate_follow_up_fallback(self, mock_generator):
        """Follow-up generation falls back when LLM fails."""
        follow_up = await mock_generator.generate_follow_up(
            original_question="Tell me about your experience with Python.",
            candidate_answer="I have used Python for 3 years, mainly for web development.",
        )
        assert isinstance(follow_up, str)
        assert len(follow_up) > 0
