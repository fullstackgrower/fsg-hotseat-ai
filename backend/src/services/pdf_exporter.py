"""PDF exporter for generating performance reports."""

import io
import logging
from datetime import datetime
from typing import Optional

from src.models.report import PerformanceReport
from src.models.session import InterviewSession

logger = logging.getLogger(__name__)


class PDFExporter:
    """
    Service for exporting performance reports as PDF.

    Note: This is a basic implementation that generates HTML and can be
    enhanced with proper PDF libraries like reportlab or weasyprint.
    """

    def __init__(self):
        self._has_pdf_library = self._check_pdf_library()

    def _check_pdf_library(self) -> bool:
        """Check if a PDF library is available."""
        try:
            import weasyprint  # noqa

            return True
        except ImportError:
            logger.debug("weasyprint not available for PDF generation")

        try:
            from reportlab.pdfgen import canvas  # noqa

            return True
        except ImportError:
            logger.debug("reportlab not available for PDF generation")

        return False

    async def export_report(
        self,
        report: PerformanceReport,
        session: InterviewSession,
        persona_name: Optional[str] = None,
        job_title: Optional[str] = None,
    ) -> bytes:
        """Export a performance report as PDF."""
        html = self._generate_html(report, session, persona_name, job_title)

        if self._has_pdf_library:
            return self._html_to_pdf(html)
        else:
            # Return HTML as fallback
            return html.encode("utf-8")

    def _generate_html(
        self,
        report: PerformanceReport,
        session: InterviewSession,
        persona_name: Optional[str] = None,
        job_title: Optional[str] = None,
    ) -> str:
        """Generate HTML content for the report."""
        # Format dates
        session_date = (
            session.started_at.strftime("%B %d, %Y at %I:%M %p")
            if session.started_at
            else "Unknown"
        )
        duration = (
            f"{session.actual_duration_seconds // 60} minutes"
            if session.actual_duration_seconds
            else f"{session.duration_minutes} minutes (planned)"
        )

        # Build score bars
        score_bars = self._generate_score_bars(report)

        # Build feedback sections
        feedback_html = self._generate_feedback_html(report)

        # Build recommendations
        recommendations_html = self._generate_list_html(
            report.recommendations, "Recommendations"
        )

        # Build strengths and improvements
        strengths_html = self._generate_list_html(
            report.strengths, "Strengths", "green"
        )
        improvements_html = self._generate_list_html(
            report.areas_for_improvement, "Areas for Improvement", "orange"
        )

        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Interview Performance Report</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            line-height: 1.6;
            color: #1a1a1a;
            max-width: 800px;
            margin: 0 auto;
            padding: 40px 20px;
            background: #fff;
        }}
        .header {{
            text-align: center;
            margin-bottom: 40px;
            padding-bottom: 20px;
            border-bottom: 2px solid #e5e5e5;
        }}
        .header h1 {{
            margin: 0 0 10px 0;
            color: #2563eb;
            font-size: 28px;
        }}
        .header .subtitle {{
            color: #666;
            font-size: 14px;
        }}
        .meta {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 30px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 8px;
        }}
        .meta-item {{
            text-align: center;
        }}
        .meta-label {{
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .meta-value {{
            font-size: 16px;
            font-weight: 600;
            color: #1a1a1a;
        }}
        .overall-score {{
            text-align: center;
            padding: 30px;
            margin: 30px 0;
            background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
            border-radius: 12px;
            color: white;
        }}
        .overall-score .label {{
            font-size: 14px;
            text-transform: uppercase;
            letter-spacing: 1px;
            opacity: 0.9;
        }}
        .overall-score .score {{
            font-size: 64px;
            font-weight: 700;
            line-height: 1;
            margin: 10px 0;
        }}
        .overall-score .suffix {{
            font-size: 24px;
            opacity: 0.8;
        }}
        .section {{
            margin: 30px 0;
        }}
        .section h2 {{
            font-size: 18px;
            color: #1a1a1a;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid #e5e5e5;
        }}
        .score-bar {{
            margin: 15px 0;
        }}
        .score-bar .label {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 5px;
        }}
        .score-bar .bar {{
            height: 8px;
            background: #e5e5e5;
            border-radius: 4px;
            overflow: hidden;
        }}
        .score-bar .fill {{
            height: 100%;
            border-radius: 4px;
            transition: width 0.3s;
        }}
        .score-bar.excellent .fill {{ background: #22c55e; }}
        .score-bar.good .fill {{ background: #3b82f6; }}
        .score-bar.fair .fill {{ background: #f59e0b; }}
        .score-bar.poor .fill {{ background: #ef4444; }}
        .feedback-item {{
            padding: 15px;
            margin: 10px 0;
            background: #f8f9fa;
            border-left: 4px solid #2563eb;
            border-radius: 0 8px 8px 0;
        }}
        .feedback-item .category {{
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
            margin-bottom: 5px;
        }}
        .list-section ul {{
            padding-left: 20px;
        }}
        .list-section li {{
            margin: 8px 0;
        }}
        .list-section.green li::marker {{
            color: #22c55e;
        }}
        .list-section.orange li::marker {{
            color: #f59e0b;
        }}
        .summary {{
            padding: 20px;
            background: #f0f9ff;
            border-radius: 8px;
            font-style: italic;
            color: #0369a1;
        }}
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #e5e5e5;
            text-align: center;
            font-size: 12px;
            color: #999;
        }}
        @media print {{
            body {{
                padding: 0;
            }}
            .overall-score {{
                -webkit-print-color-adjust: exact;
                print-color-adjust: exact;
            }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Interview Performance Report</h1>
        <div class="subtitle">HotSeatAI - Interview Practice Platform</div>
    </div>

    <div class="meta">
        <div class="meta-item">
            <div class="meta-label">Date</div>
            <div class="meta-value">{session_date}</div>
        </div>
        <div class="meta-item">
            <div class="meta-label">Duration</div>
            <div class="meta-value">{duration}</div>
        </div>
        {f'<div class="meta-item"><div class="meta-label">Interviewer</div><div class="meta-value">{persona_name}</div></div>' if persona_name else ''}
        {f'<div class="meta-item"><div class="meta-label">Position</div><div class="meta-value">{job_title}</div></div>' if job_title else ''}
    </div>

    <div class="overall-score">
        <div class="label">Overall Score</div>
        <div class="score">{report.overall_score}<span class="suffix">%</span></div>
    </div>

    <div class="section">
        <h2>Score Breakdown</h2>
        {score_bars}
    </div>

    {f'<div class="section"><h2>Summary</h2><div class="summary">{report.transcript_summary}</div></div>' if report.transcript_summary else ''}

    {strengths_html}
    {improvements_html}
    {recommendations_html}

    {feedback_html}

    <div class="footer">
        <p>Generated by HotSeatAI on {datetime.now().strftime("%B %d, %Y")}</p>
        <p>Practice makes perfect. Keep interviewing!</p>
    </div>
</body>
</html>
"""
        return html

    def _generate_score_bars(self, report: PerformanceReport) -> str:
        """Generate HTML for score bars."""
        scores = [
            ("Clarity", report.clarity_score),
            ("Technical Accuracy", report.technical_accuracy_score),
            ("Confidence", report.confidence_score),
            ("Relevance", report.relevance_score),
        ]

        bars_html = ""
        for label, score in scores:
            if score is None:
                continue

            if score >= 80:
                level = "excellent"
            elif score >= 65:
                level = "good"
            elif score >= 50:
                level = "fair"
            else:
                level = "poor"

            bars_html += f"""
            <div class="score-bar {level}">
                <div class="label">
                    <span>{label}</span>
                    <span>{score}%</span>
                </div>
                <div class="bar">
                    <div class="fill" style="width: {score}%"></div>
                </div>
            </div>
            """

        return bars_html

    def _generate_feedback_html(self, report: PerformanceReport) -> str:
        """Generate HTML for feedback items."""
        if not report.feedback_items:
            return ""

        items_html = ""
        for item in report.feedback_items[:5]:  # Limit to 5 items
            category = item.get("category", "General")
            feedback = item.get("feedback", "")
            suggestion = item.get("suggestion", "")

            if not feedback:
                continue

            items_html += f"""
            <div class="feedback-item">
                <div class="category">{category}</div>
                <div class="feedback">{feedback}</div>
                {f'<div class="suggestion" style="margin-top: 8px; font-size: 14px; color: #666;"><strong>Suggestion:</strong> {suggestion}</div>' if suggestion else ''}
            </div>
            """

        if not items_html:
            return ""

        return f"""
        <div class="section">
            <h2>Detailed Feedback</h2>
            {items_html}
        </div>
        """

    def _generate_list_html(
        self,
        items: list[str],
        title: str,
        color: str = "blue",
    ) -> str:
        """Generate HTML for a list section."""
        if not items:
            return ""

        list_items = "".join(f"<li>{item}</li>" for item in items)

        return f"""
        <div class="section list-section {color}">
            <h2>{title}</h2>
            <ul>{list_items}</ul>
        </div>
        """

    def _html_to_pdf(self, html: str) -> bytes:
        """Convert HTML to PDF."""
        try:
            import weasyprint

            pdf = weasyprint.HTML(string=html).write_pdf()
            return pdf
        except ImportError:
            logger.debug("weasyprint not available, trying reportlab")

        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas

            buffer = io.BytesIO()
            c = canvas.Canvas(buffer, pagesize=letter)

            # Basic text rendering (very simplified)
            c.drawString(100, 750, "Interview Performance Report")
            c.drawString(100, 700, "Full PDF generation requires weasyprint library")
            c.save()

            buffer.seek(0)
            return buffer.read()
        except ImportError:
            logger.debug("reportlab not available, returning raw HTML")

        # Fallback: return HTML
        return html.encode("utf-8")

    def get_content_type(self) -> str:
        """Get the appropriate content type for the output."""
        if self._has_pdf_library:
            return "application/pdf"
        return "text/html"

    def get_filename(self, session: InterviewSession) -> str:
        """Generate a filename for the export."""
        date_str = (
            session.started_at.strftime("%Y%m%d") if session.started_at else "unknown"
        )
        ext = "pdf" if self._has_pdf_library else "html"
        return f"interview_report_{date_str}_{session.id[:8]}.{ext}"
