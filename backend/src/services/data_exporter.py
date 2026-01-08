"""Data export/import service for profile portability."""

import json
import logging
import os
import shutil
import tempfile
import zipfile
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.job_description import JobDescription
from src.models.persona import InterviewerPersona
from src.models.report import PerformanceReport
from src.models.session import InterviewSession
from src.models.snapshot import VideoSnapshot
from src.models.transcript import SessionTranscript
from src.models.user_profile import UserProfile
from src.storage.filesystem import FilesystemStorage

logger = logging.getLogger(__name__)


@dataclass
class ExportResult:
    """Result of an export operation."""

    success: bool
    file_path: Optional[str]
    file_size_bytes: int
    sessions_exported: int
    error: Optional[str] = None


@dataclass
class ImportResult:
    """Result of an import operation."""

    success: bool
    profile_id: Optional[str]
    sessions_imported: int
    errors: list[str]


@dataclass
class ExportMetadata:
    """Metadata stored in export archive."""

    version: str
    exported_at: str
    profile_name: str
    session_count: int
    app_version: str


class DataExporter:
    """Service for exporting and importing profile data."""

    EXPORT_VERSION = "1.0"
    APP_VERSION = "1.0.0"

    def __init__(self, db: AsyncSession, storage: Optional[FilesystemStorage] = None):
        self.db = db
        self.storage = storage or FilesystemStorage()

    async def export_profile(
        self,
        profile_id: str,
        output_path: Optional[str] = None,
        include_audio: bool = True,
        include_snapshots: bool = False,
    ) -> ExportResult:
        """Export a profile and all its data to a ZIP archive.

        Args:
            profile_id: Profile ID to export
            output_path: Optional path for the export file
            include_audio: Include audio recordings
            include_snapshots: Include video snapshots

        Returns:
            ExportResult with file path and statistics
        """
        try:
            # Get profile
            profile_result = await self.db.execute(
                select(UserProfile).where(UserProfile.id == profile_id)
            )
            profile = profile_result.scalar_one_or_none()
            if not profile:
                return ExportResult(
                    success=False,
                    file_path=None,
                    file_size_bytes=0,
                    sessions_exported=0,
                    error="Profile not found",
                )

            # Get all sessions
            sessions_result = await self.db.execute(
                select(InterviewSession).where(
                    InterviewSession.profile_id == profile_id
                )
            )
            sessions = sessions_result.scalars().all()

            # Create temporary directory for export
            with tempfile.TemporaryDirectory() as temp_dir:
                export_dir = Path(temp_dir) / "export"
                export_dir.mkdir()

                # Export profile data
                profile_data = {
                    "id": profile.id,
                    "name": profile.name,
                    "target_role": profile.preferences.get("target_role"),
                    "experience_level": profile.preferences.get("experience_level"),
                    "preferences": profile.preferences,
                    "resume_text": profile.resume_text,
                    "resume_skills": profile.resume_skills,
                    "created_at": (
                        profile.created_at.isoformat() if profile.created_at else None
                    ),
                }

                # Export job descriptions
                jobs_result = await self.db.execute(
                    select(JobDescription).where(
                        JobDescription.profile_id == profile_id
                    )
                )
                jobs = jobs_result.scalars().all()
                jobs_data = []
                for job in jobs:
                    jobs_data.append(
                        {
                            "id": job.id,
                            "raw_text": job.raw_text,
                            "title": job.title,
                            "company": job.company,
                            "seniority_level": job.seniority_level,
                            "extracted_requirements": job.extracted_requirements,
                            "key_skills": job.key_skills,
                            "question_themes": job.question_themes,
                            "skill_match_cache": job.skill_match_cache,
                            "created_at": (
                                job.created_at.isoformat() if job.created_at else None
                            ),
                        }
                    )

                # Export personas
                personas_result = await self.db.execute(
                    select(InterviewerPersona).where(
                        InterviewerPersona.profile_id == profile_id
                    )
                )
                personas = personas_result.scalars().all()
                personas_data = []
                for persona in personas:
                    personas_data.append(
                        {
                            "id": persona.id,
                            "name": persona.name,
                            "gender": persona.gender,
                            "role": persona.role,
                            "voice_model": persona.voice_model,
                            "company": persona.company,
                            "style_notes": persona.style_notes,
                            "is_template": persona.is_template,
                            "created_at": (
                                persona.created_at.isoformat()
                                if persona.created_at
                                else None
                            ),
                        }
                    )

                # Export sessions
                sessions_data = []
                sessions_dir = export_dir / "sessions"
                sessions_dir.mkdir()

                for session in sessions:
                    session_data = await self._export_session(
                        session,
                        sessions_dir / session.id,
                        profile_name=profile.name,
                        include_audio=include_audio,
                        include_snapshots=include_snapshots,
                    )
                    sessions_data.append(session_data)

                # Create metadata
                metadata = ExportMetadata(
                    version=self.EXPORT_VERSION,
                    exported_at=datetime.now(UTC).isoformat(),
                    profile_name=profile.name,
                    session_count=len(sessions),
                    app_version=self.APP_VERSION,
                )

                # Write manifest
                manifest = {
                    "metadata": asdict(metadata),
                    "profile": profile_data,
                    "jobs": jobs_data,
                    "personas": personas_data,
                    "sessions": sessions_data,
                }

                manifest_path = export_dir / "manifest.json"
                with open(manifest_path, "w") as f:
                    json.dump(manifest, f, indent=2, default=str)

                # Create ZIP archive
                if output_path is None:
                    safe_name = profile.name.replace(" ", "_").replace("/", "_")
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    output_path = str(
                        Path(self.storage.get_base_path())
                        / f"export_{safe_name}_{timestamp}.zip"
                    )

                with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zipf:
                    for file_path in export_dir.rglob("*"):
                        if file_path.is_file():
                            arcname = file_path.relative_to(export_dir)
                            zipf.write(file_path, arcname)

                file_size = os.path.getsize(output_path)

                return ExportResult(
                    success=True,
                    file_path=output_path,
                    file_size_bytes=file_size,
                    sessions_exported=len(sessions),
                )

        except Exception as e:
            logger.error(f"Export failed: {e}")
            return ExportResult(
                success=False,
                file_path=None,
                file_size_bytes=0,
                sessions_exported=0,
                error=str(e),
            )

    async def _export_session(
        self,
        session: InterviewSession,
        output_dir: Path,
        profile_name: str,
        include_audio: bool,
        include_snapshots: bool,
    ) -> dict:
        """Export a single session's data.

        Args:
            session: Session to export
            output_dir: Directory to export to
            profile_name: Name of the profile (for storage paths)
            include_audio: Include audio files
            include_snapshots: Include snapshot images

        Returns:
            Session data dictionary
        """
        output_dir.mkdir(parents=True, exist_ok=True)

        session_data = {
            "id": session.id,
            "persona_id": session.persona_id,
            "job_description_id": session.job_description_id,
            "phase": session.phase,
            "status": session.status,
            "question_count": session.question_count,
            "duration_minutes": session.duration_minutes,
            "started_at": (
                session.started_at.isoformat() if session.started_at else None
            ),
            "ended_at": session.ended_at.isoformat() if session.ended_at else None,
        }

        # Export transcript
        transcript_result = await self.db.execute(
            select(SessionTranscript).where(SessionTranscript.session_id == session.id)
        )
        transcript = transcript_result.scalar_one_or_none()
        if transcript:
            session_data["transcript"] = transcript.entries or []
            with open(output_dir / "transcript.json", "w") as f:
                json.dump(transcript.entries or [], f, indent=2)

        # Export report
        report_result = await self.db.execute(
            select(PerformanceReport).where(PerformanceReport.session_id == session.id)
        )
        report = report_result.scalar_one_or_none()
        if report:
            session_data["report"] = {
                "overall_score": report.overall_score,
                "clarity_score": report.clarity_score,
                "technical_accuracy_score": report.technical_accuracy_score,
                "confidence_score": report.confidence_score,
                "relevance_score": report.relevance_score,
                "strengths": report.strengths,
                "areas_for_improvement": report.areas_for_improvement,
                "recommendations": report.recommendations,
                "feedback_items": report.feedback_items,
                "qa_details": report.qa_details,
                "generated_at": (
                    report.generated_at.isoformat() if report.generated_at else None
                ),
            }

        # Copy audio file
        if include_audio:
            audio_path = self.storage.get_session_audio_path(profile_name, session.id)
            if audio_path.exists():
                shutil.copy2(audio_path, output_dir / "audio.webm")
                session_data["has_audio"] = True

        # Copy snapshots
        if include_snapshots:
            snapshots_result = await self.db.execute(
                select(VideoSnapshot).where(VideoSnapshot.session_id == session.id)
            )
            snapshots = snapshots_result.scalars().all()

            if snapshots:
                snapshots_dir = output_dir / "snapshots"
                snapshots_dir.mkdir(exist_ok=True)

                for snapshot in snapshots:
                    if os.path.exists(snapshot.file_path):
                        dest_name = f"{snapshot.frame_number:06d}.jpg"
                        shutil.copy2(snapshot.file_path, snapshots_dir / dest_name)

                session_data["snapshot_count"] = len(snapshots)

        return session_data

    async def import_profile(
        self,
        archive_path: str,
        new_profile_name: Optional[str] = None,
        merge_with_existing: bool = False,
    ) -> ImportResult:
        """Import a profile from a ZIP archive.

        Args:
            archive_path: Path to the export archive
            new_profile_name: Optional new name for the profile
            merge_with_existing: If True, add sessions to existing profile

        Returns:
            ImportResult with status and counts
        """
        errors = []

        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                extract_dir = Path(temp_dir) / "import"

                # Extract archive
                with zipfile.ZipFile(archive_path, "r") as zipf:
                    zipf.extractall(extract_dir)

                # Read manifest
                manifest_path = extract_dir / "manifest.json"
                if not manifest_path.exists():
                    return ImportResult(
                        success=False,
                        profile_id=None,
                        sessions_imported=0,
                        errors=["Invalid export archive: missing manifest.json"],
                    )

                with open(manifest_path) as f:
                    manifest = json.load(f)

                # Check version compatibility
                export_version = manifest.get("metadata", {}).get("version", "0.0")
                if export_version != self.EXPORT_VERSION:
                    errors.append(
                        f"Warning: Export version {export_version} may not be fully compatible"
                    )

                # Import or find profile
                profile_data = manifest.get("profile", {})
                profile_name = new_profile_name or profile_data.get(
                    "name", "Imported Profile"
                )

                if merge_with_existing:
                    # Find existing profile by name
                    profile_result = await self.db.execute(
                        select(UserProfile).where(UserProfile.name == profile_name)
                    )
                    profile = profile_result.scalar_one_or_none()
                else:
                    profile = None

                if not profile:
                    # Create new profile
                    from uuid import uuid4

                    # Build preferences from exported data
                    preferences = profile_data.get("preferences", {})
                    if profile_data.get("target_role"):
                        preferences["target_role"] = profile_data["target_role"]
                    if profile_data.get("experience_level"):
                        preferences["experience_level"] = profile_data[
                            "experience_level"
                        ]

                    # Create profile directory
                    profile_dir = self.storage.create_profile_directories(profile_name)

                    profile = UserProfile(
                        id=str(uuid4()),
                        name=profile_name,
                        preferences=preferences,
                        storage_path=str(profile_dir),
                        resume_text=profile_data.get("resume_text"),
                        resume_skills=profile_data.get("resume_skills"),
                    )
                    self.db.add(profile)
                    await self.db.flush()

                # Import personas (with ID mapping)
                persona_id_map = {}  # old_id -> new_id
                personas_data = manifest.get("personas", [])
                for persona_data in personas_data:
                    from uuid import uuid4

                    old_id = persona_data.get("id")
                    new_id = str(uuid4())
                    persona_id_map[old_id] = new_id

                    persona = InterviewerPersona(
                        id=new_id,
                        profile_id=profile.id,
                        name=persona_data.get("name", "Imported Persona"),
                        gender=persona_data.get("gender", "neutral"),
                        role=persona_data.get("role", "Interviewer"),
                        voice_model=persona_data.get("voice_model", "en_US-amy-medium"),
                        company=persona_data.get("company"),
                        style_notes=persona_data.get("style_notes"),
                        is_template=persona_data.get("is_template", False),
                    )
                    self.db.add(persona)

                # Import job descriptions (with ID mapping)
                job_id_map = {}  # old_id -> new_id
                jobs_data = manifest.get("jobs", [])
                for job_data in jobs_data:
                    from uuid import uuid4

                    old_id = job_data.get("id")
                    new_id = str(uuid4())
                    job_id_map[old_id] = new_id

                    job = JobDescription(
                        id=new_id,
                        profile_id=profile.id,
                        raw_text=job_data.get("raw_text", ""),
                        title=job_data.get("title"),
                        company=job_data.get("company"),
                        seniority_level=job_data.get("seniority_level"),
                        extracted_requirements=job_data.get(
                            "extracted_requirements", {}
                        ),
                        key_skills=job_data.get("key_skills", []),
                        question_themes=job_data.get("question_themes", []),
                        skill_match_cache=job_data.get("skill_match_cache"),
                    )
                    self.db.add(job)

                await self.db.flush()

                # Import sessions
                sessions_data = manifest.get("sessions", [])
                sessions_dir = extract_dir / "sessions"
                imported_count = 0

                for session_data in sessions_data:
                    try:
                        await self._import_session(
                            session_data,
                            profile.id,
                            profile.name,
                            sessions_dir / session_data["id"],
                            persona_id_map=persona_id_map,
                            job_id_map=job_id_map,
                        )
                        imported_count += 1
                    except Exception as e:
                        errors.append(
                            f"Failed to import session {session_data.get('id')}: {e}"
                        )

                await self.db.commit()

                return ImportResult(
                    success=True,
                    profile_id=profile.id,
                    sessions_imported=imported_count,
                    errors=errors,
                )

        except Exception as e:
            logger.error(f"Import failed: {e}")
            return ImportResult(
                success=False,
                profile_id=None,
                sessions_imported=0,
                errors=[str(e)],
            )

    async def _import_session(
        self,
        session_data: dict,
        profile_id: str,
        profile_name: str,
        session_dir: Path,
        persona_id_map: dict = None,
        job_id_map: dict = None,
    ) -> str:
        """Import a single session.

        Args:
            session_data: Session data from manifest
            profile_id: Target profile ID
            profile_name: Target profile name (for storage paths)
            session_dir: Directory containing session files
            persona_id_map: Mapping of old persona IDs to new IDs
            job_id_map: Mapping of old job IDs to new IDs

        Returns:
            New session ID
        """
        from uuid import uuid4

        persona_id_map = persona_id_map or {}
        job_id_map = job_id_map or {}

        # Create new session with new ID
        new_session_id = str(uuid4())

        # Map old IDs to new IDs
        old_persona_id = session_data.get("persona_id")
        old_job_id = session_data.get("job_description_id")
        new_persona_id = persona_id_map.get(old_persona_id, old_persona_id)
        new_job_id = job_id_map.get(old_job_id) if old_job_id else None

        # Use session_id as folder name (consistent with new storage structure)
        session = InterviewSession(
            id=new_session_id,
            profile_id=profile_id,
            persona_id=new_persona_id,
            job_description_id=new_job_id,
            session_folder=new_session_id,
            question_count=session_data.get("question_count", 0),
            duration_minutes=session_data.get("duration_minutes", 30),
            phase=session_data.get("phase", "completed"),
            status=session_data.get("status", "completed"),
        )

        # Parse dates
        if session_data.get("started_at"):
            session.started_at = datetime.fromisoformat(session_data["started_at"])
        else:
            session.started_at = datetime.now(UTC)
        if session_data.get("ended_at"):
            session.ended_at = datetime.fromisoformat(session_data["ended_at"])

        self.db.add(session)

        # Create session directory using profile-based storage
        self.storage.create_session_directory(profile_name, new_session_id)

        # Import transcript
        transcript_path = session_dir / "transcript.json"
        if transcript_path.exists():
            with open(transcript_path) as f:
                entries = json.load(f)

            transcript = SessionTranscript(
                id=str(uuid4()),
                session_id=new_session_id,
                entries=entries,
            )
            self.db.add(transcript)

        # Import report from session_data
        report_data = session_data.get("report")
        if report_data:
            report = PerformanceReport(
                id=str(uuid4()),
                session_id=new_session_id,
                overall_score=report_data.get("overall_score", 0),
                clarity_score=report_data.get("clarity_score", 0),
                technical_accuracy_score=report_data.get("technical_accuracy_score", 0),
                confidence_score=report_data.get("confidence_score", 0),
                relevance_score=report_data.get("relevance_score", 0),
                strengths=report_data.get("strengths", []),
                areas_for_improvement=report_data.get("areas_for_improvement", []),
                recommendations=report_data.get("recommendations", []),
                feedback_items=report_data.get("feedback_items", []),
                qa_details=report_data.get("qa_details", []),
                generated_at=(
                    datetime.fromisoformat(report_data["generated_at"])
                    if report_data.get("generated_at")
                    else datetime.now(UTC)
                ),
            )
            self.db.add(report)

        # Copy audio file
        audio_path = session_dir / "audio.webm"
        if audio_path.exists():
            dest_path = self.storage.get_session_audio_path(
                profile_name, new_session_id
            )
            shutil.copy2(audio_path, dest_path)

        # Copy snapshots
        snapshots_dir = session_dir / "snapshots"
        if snapshots_dir.exists():
            for snapshot_file in snapshots_dir.iterdir():
                if snapshot_file.is_file():
                    snapshot_id = str(uuid4())
                    frame_number = int(snapshot_file.stem)

                    # Copy file using profile-based storage
                    snapshot_name = f"frame_{frame_number:04d}"
                    dest_path = self.storage.save_session_snapshot(
                        profile_name,
                        new_session_id,
                        snapshot_name,
                        snapshot_file.read_bytes(),
                    )

                    # Create record
                    snapshot = VideoSnapshot(
                        id=snapshot_id,
                        session_id=new_session_id,
                        file_path=str(dest_path),
                        frame_number=frame_number,
                    )
                    self.db.add(snapshot)

        return new_session_id
