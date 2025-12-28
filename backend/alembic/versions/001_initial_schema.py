"""Initial database schema.

Revision ID: 001
Revises:
Create Date: 2025-12-26

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # User Profiles
    op.create_table(
        "user_profiles",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("resume_text", sa.Text(), nullable=True),
        sa.Column("resume_skills", sa.JSON(), nullable=True),
        sa.Column("preferences", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("storage_path", sa.String(500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index("idx_profiles_name", "user_profiles", ["name"], unique=True)

    # Interviewer Personas
    op.create_table(
        "interviewer_personas",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("gender", sa.String(20), nullable=False, server_default="neutral"),
        sa.Column("role", sa.String(200), nullable=False),
        sa.Column("avatar_path", sa.String(500), nullable=True),
        sa.Column("voice_model", sa.String(100), nullable=False),
        sa.Column("profile_id", sa.String(36), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # Job Descriptions
    op.create_table(
        "job_descriptions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("profile_id", sa.String(36), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("title", sa.String(200), nullable=True),
        sa.Column("company", sa.String(200), nullable=True),
        sa.Column("seniority_level", sa.String(20), nullable=True),
        sa.Column("extracted_requirements", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("key_skills", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("question_themes", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index("idx_job_descriptions_profile", "job_descriptions", ["profile_id"])

    # Interview Sessions
    op.create_table(
        "interview_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("profile_id", sa.String(36), sa.ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("persona_id", sa.String(36), sa.ForeignKey("interviewer_personas.id", ondelete="SET NULL"), nullable=False),
        sa.Column("job_description_id", sa.String(36), sa.ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("session_folder", sa.String(500), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("actual_duration_seconds", sa.Integer(), nullable=True),
        sa.Column("phase", sa.String(20), nullable=False, server_default="greeting"),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("audio_path", sa.String(500), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index("idx_sessions_profile", "interview_sessions", ["profile_id"])
    op.create_index("idx_sessions_status", "interview_sessions", ["status"])

    # Performance Reports
    op.create_table(
        "performance_reports",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("overall_score", sa.Integer(), nullable=False),
        sa.Column("clarity_score", sa.Integer(), nullable=False),
        sa.Column("technical_accuracy_score", sa.Integer(), nullable=False),
        sa.Column("confidence_score", sa.Integer(), nullable=False),
        sa.Column("relevance_score", sa.Integer(), nullable=False),
        sa.Column("feedback_items", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("nonverbal_feedback", sa.JSON(), nullable=True),
        sa.Column("recommendations", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_reports_session", "performance_reports", ["session_id"], unique=True)

    # Session Transcripts
    op.create_table(
        "session_transcripts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("entries", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index("idx_transcripts_session", "session_transcripts", ["session_id"], unique=True)

    # Video Snapshots
    op.create_table(
        "video_snapshots",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("timestamp_ms", sa.Integer(), nullable=False),
        sa.Column("file_path", sa.String(500), nullable=False),
        sa.Column("analysis_result", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index("idx_snapshots_session", "video_snapshots", ["session_id"])


def downgrade() -> None:
    op.drop_table("video_snapshots")
    op.drop_table("session_transcripts")
    op.drop_table("performance_reports")
    op.drop_table("interview_sessions")
    op.drop_table("job_descriptions")
    op.drop_table("interviewer_personas")
    op.drop_table("user_profiles")
