"""Filesystem operations for session data storage."""

import os
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from .database import get_data_dir


class FilesystemStorage:
    """
    Manages filesystem storage for session data.

    Directory structure:
        {data_dir}/
        ├── hotseat.db
        ├── models/
        └── profiles/
            └── {profile-name}/
                ├── avatars/
                ├── resumes/
                └── sessions/
                    └── {YYYY-MM-DD_HHMMSS}/
                        ├── audio.webm
                        ├── transcript.json
                        ├── report.md
                        ├── report.pdf
                        └── snapshots/
    """

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir or get_data_dir()
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """Create required directory structure."""
        (self.data_dir / "models").mkdir(parents=True, exist_ok=True)
        (self.data_dir / "profiles").mkdir(parents=True, exist_ok=True)

    @property
    def models_dir(self) -> Path:
        """Get models directory path."""
        return self.data_dir / "models"

    @property
    def profiles_dir(self) -> Path:
        """Get profiles directory path."""
        return self.data_dir / "profiles"

    def get_profile_dir(self, profile_name: str) -> Path:
        """Get directory for a specific profile."""
        # Sanitize profile name for filesystem
        safe_name = self._sanitize_name(profile_name)
        profile_dir = self.profiles_dir / safe_name
        return profile_dir

    def create_profile_directories(self, profile_name: str) -> Path:
        """Create directory structure for a new profile."""
        profile_dir = self.get_profile_dir(profile_name)
        (profile_dir / "avatars").mkdir(parents=True, exist_ok=True)
        (profile_dir / "resumes").mkdir(parents=True, exist_ok=True)
        (profile_dir / "sessions").mkdir(parents=True, exist_ok=True)
        return profile_dir

    def create_session_directory(self, profile_name: str) -> tuple[Path, str]:
        """
        Create a new session directory with timestamp.

        Returns:
            Tuple of (session_path, folder_name)
        """
        profile_dir = self.get_profile_dir(profile_name)
        sessions_dir = profile_dir / "sessions"
        sessions_dir.mkdir(parents=True, exist_ok=True)

        # Create timestamp-based folder name
        folder_name = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        session_path = sessions_dir / folder_name

        # Handle rare case of duplicate timestamps
        if session_path.exists():
            counter = 1
            while session_path.exists():
                folder_name = f"{datetime.now().strftime('%Y-%m-%d_%H%M%S')}_{counter}"
                session_path = sessions_dir / folder_name
                counter += 1

        # Create session directories
        session_path.mkdir(parents=True, exist_ok=True)
        (session_path / "snapshots").mkdir(exist_ok=True)

        return session_path, folder_name

    def get_session_path(self, profile_name: str, session_folder: str) -> Path:
        """Get path to a specific session directory."""
        return self.get_profile_dir(profile_name) / "sessions" / session_folder

    def get_audio_path(self, profile_name: str, session_folder: str) -> Path:
        """Get path for session audio recording."""
        return self.get_session_path(profile_name, session_folder) / "audio.webm"

    def get_transcript_path(self, profile_name: str, session_folder: str) -> Path:
        """Get path for session transcript JSON."""
        return self.get_session_path(profile_name, session_folder) / "transcript.json"

    def get_report_path(self, profile_name: str, session_folder: str, format: str = "md") -> Path:
        """Get path for session report."""
        return self.get_session_path(profile_name, session_folder) / f"report.{format}"

    def get_snapshot_path(self, profile_name: str, session_folder: str, timestamp_ms: int) -> Path:
        """Get path for a video snapshot."""
        session_path = self.get_session_path(profile_name, session_folder)
        return session_path / "snapshots" / f"{timestamp_ms:09d}.jpg"

    def save_avatar(self, profile_name: str, filename: str, data: bytes) -> Path:
        """Save a custom avatar image."""
        profile_dir = self.get_profile_dir(profile_name)
        avatars_dir = profile_dir / "avatars"
        avatars_dir.mkdir(parents=True, exist_ok=True)

        avatar_path = avatars_dir / self._sanitize_name(filename)
        avatar_path.write_bytes(data)
        return avatar_path

    def save_resume(self, profile_name: str, filename: str, data: bytes) -> Path:
        """Save an uploaded resume file."""
        profile_dir = self.get_profile_dir(profile_name)
        resumes_dir = profile_dir / "resumes"
        resumes_dir.mkdir(parents=True, exist_ok=True)

        resume_path = resumes_dir / self._sanitize_name(filename)
        resume_path.write_bytes(data)
        return resume_path

    def delete_session(self, profile_name: str, session_folder: str) -> bool:
        """Delete a session directory and all its contents."""
        session_path = self.get_session_path(profile_name, session_folder)
        if session_path.exists():
            shutil.rmtree(session_path)
            return True
        return False

    def delete_profile(self, profile_name: str) -> bool:
        """Delete a profile directory and all its contents."""
        profile_dir = self.get_profile_dir(profile_name)
        if profile_dir.exists():
            shutil.rmtree(profile_dir)
            return True
        return False

    def get_storage_stats(self) -> dict:
        """Get storage statistics."""
        total, used, free = shutil.disk_usage(self.data_dir)

        db_path = self.data_dir / "hotseat.db"
        db_size = db_path.stat().st_size if db_path.exists() else 0

        return {
            "path": str(self.data_dir),
            "total_bytes": total,
            "used_bytes": used,
            "available_bytes": free,
            "database_size_bytes": db_size,
        }

    def get_base_path(self) -> str:
        """Get the base data directory path."""
        return str(self.data_dir)

    # Session folder management by session ID (for SessionService)

    def create_session_folder(self, session_id: str) -> Path:
        """Create session folder using session ID directly."""
        session_dir = self.data_dir / "sessions" / session_id
        session_dir.mkdir(parents=True, exist_ok=True)
        (session_dir / "snapshots").mkdir(exist_ok=True)
        return session_dir

    def get_session_folder(self, session_id: str) -> str:
        """Get session folder path by session ID."""
        return str(self.data_dir / "sessions" / session_id)

    def delete_session_folder(self, session_id: str) -> bool:
        """Delete session folder by session ID."""
        session_dir = self.data_dir / "sessions" / session_id
        if session_dir.exists():
            shutil.rmtree(session_dir)
            return True
        return False

    def get_audio_path(self, session_id: str) -> str:
        """Get audio file path for a session."""
        return str(self.data_dir / "sessions" / session_id / "audio.webm")

    def get_session_recovery_path(self, session_id: str) -> str:
        """Get recovery state file path for a session (T147)."""
        return str(self.data_dir / "sessions" / session_id / "recovery.json")

    def save_snapshot(self, session_id: str, snapshot_id: str, data: bytes) -> str:
        """Save a video snapshot for a session."""
        snapshot_dir = self.data_dir / "sessions" / session_id / "snapshots"
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        snapshot_path = snapshot_dir / f"{snapshot_id}.jpg"
        snapshot_path.write_bytes(data)
        return str(snapshot_path)

    def delete_file(self, file_path: str) -> bool:
        """Delete a file by path."""
        path = Path(file_path)
        if path.exists():
            path.unlink()
            return True
        return False

    def list_sessions(self, profile_name: str) -> list[str]:
        """List all session folders for a profile."""
        sessions_dir = self.get_profile_dir(profile_name) / "sessions"
        if not sessions_dir.exists():
            return []
        return sorted([d.name for d in sessions_dir.iterdir() if d.is_dir()], reverse=True)

    def _sanitize_name(self, name: str) -> str:
        """Sanitize a name for use as a directory/file name."""
        # Replace problematic characters
        sanitized = name.replace("/", "_").replace("\\", "_").replace("..", "_")
        # Remove leading/trailing whitespace and dots
        sanitized = sanitized.strip().strip(".")
        # Ensure not empty
        return sanitized or "unnamed"


# Global filesystem storage instance
storage = FilesystemStorage()


def get_storage_path() -> Path:
    """Get the base data directory path."""
    return storage.data_dir
