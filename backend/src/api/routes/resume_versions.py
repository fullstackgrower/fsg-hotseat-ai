"""Resume Versions API routes for managing multiple resume versions."""

from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import ResumeSource, ResumeVersion, UserProfile, generate_uuid
from ...storage.database import get_db
from ...storage.filesystem import FilesystemStorage
from ...services import ResumeParser
from ..utils import to_utc_isoformat

router = APIRouter()


# ===========================
# Request/Response Models
# ===========================


class ResumeVersionResponse(BaseModel):
    """Response for a resume version."""

    id: str
    profile_id: str
    name: str
    source: str
    is_default: bool
    job_description_id: Optional[str] = None
    raw_text: str
    file_path: Optional[str] = None
    original_filename: Optional[str] = None
    extracted_skills: Optional[list[str]] = None
    parsed_data: Optional[dict] = None
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class CreateResumeVersionRequest(BaseModel):
    """Request to create a resume version from text."""

    name: str = Field(..., min_length=1, max_length=100)
    text: str = Field(..., min_length=50)
    source: str = Field(default=ResumeSource.PASTED.value)
    set_as_default: bool = False
    job_description_id: Optional[str] = None


class UpdateResumeVersionRequest(BaseModel):
    """Request to update a resume version."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    is_default: Optional[bool] = None


# ===========================
# Helper Functions
# ===========================


def version_to_response(version: ResumeVersion) -> ResumeVersionResponse:
    """Convert a ResumeVersion model to response."""
    return ResumeVersionResponse(
        id=version.id,
        profile_id=version.profile_id,
        name=version.name,
        source=version.source,
        is_default=version.is_default,
        job_description_id=version.job_description_id,
        raw_text=version.raw_text,
        file_path=version.file_path,
        original_filename=version.original_filename,
        extracted_skills=version.extracted_skills,
        parsed_data=version.parsed_data,
        created_at=to_utc_isoformat(version.created_at) if version.created_at else "",
        updated_at=to_utc_isoformat(version.updated_at) if version.updated_at else "",
    )


def save_resume_file(
    profile_name: str,
    source: str,
    content: bytes,
    original_filename: Optional[str] = None,
    extension: str = ".txt",
) -> str:
    """Save a resume file to disk and return the relative file path.

    File naming convention:
    - Uploaded: original-YYYY-MM-DD-HHMMSS.ext
    - Pasted: pasted-YYYY-MM-DD-HHMMSS.txt
    - ATS Optimized: ats-optimized-YYYY-MM-DD-HHMMSS.txt
    - Tailored: tailored-YYYY-MM-DD-HHMMSS.txt
    """
    storage = FilesystemStorage()
    profile_dir = storage.get_profile_dir(profile_name)
    resumes_dir = profile_dir / "resumes"
    resumes_dir.mkdir(parents=True, exist_ok=True)

    # Generate timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")

    # Determine filename based on source
    source_prefixes = {
        ResumeSource.UPLOADED.value: "original",
        ResumeSource.PASTED.value: "pasted",
        ResumeSource.ATS_OPTIMIZED.value: "ats-optimized",
        ResumeSource.TAILORED.value: "tailored",
    }
    prefix = source_prefixes.get(source, "resume")

    # For uploaded files, try to preserve original extension
    if source == ResumeSource.UPLOADED.value and original_filename:
        ext = Path(original_filename).suffix or extension
    else:
        ext = extension

    filename = f"{prefix}-{timestamp}{ext}"
    file_path = resumes_dir / filename

    # Write the file
    file_path.write_bytes(content)

    # Return relative path from profile directory
    return f"resumes/{filename}"


async def unset_default_versions(
    db: AsyncSession, profile_id: str, exclude_id: Optional[str] = None
) -> None:
    """Unset is_default for all versions of a profile except the excluded one."""
    stmt = (
        update(ResumeVersion)
        .where(ResumeVersion.profile_id == profile_id)
        .where(ResumeVersion.is_default == True)
    )
    if exclude_id:
        stmt = stmt.where(ResumeVersion.id != exclude_id)
    stmt = stmt.values(is_default=False)
    await db.execute(stmt)


async def sync_default_to_profile(db: AsyncSession, profile: UserProfile, version: ResumeVersion) -> None:
    """Sync the default version data to the profile's legacy resume fields."""
    profile.resume_text = version.raw_text
    profile.resume_skills = version.extracted_skills
    profile.resume_data_cache = version.parsed_data


# ===========================
# API Endpoints
# ===========================


@router.get(
    "/profiles/{profile_id}/resume-versions",
    response_model=list[ResumeVersionResponse],
)
async def list_resume_versions(
    profile_id: str,
    db: AsyncSession = Depends(get_db),
):
    """List all resume versions for a profile, ordered by creation date (newest first)."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Get all versions
    result = await db.execute(
        select(ResumeVersion)
        .where(ResumeVersion.profile_id == profile_id)
        .order_by(ResumeVersion.created_at.desc())
    )
    versions = result.scalars().all()

    return [version_to_response(v) for v in versions]


@router.get(
    "/profiles/{profile_id}/resume-versions/{version_id}",
    response_model=ResumeVersionResponse,
)
async def get_resume_version(
    profile_id: str,
    version_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific resume version."""
    result = await db.execute(
        select(ResumeVersion)
        .where(ResumeVersion.id == version_id)
        .where(ResumeVersion.profile_id == profile_id)
    )
    version = result.scalar_one_or_none()

    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume version not found: {version_id}",
        )

    return version_to_response(version)


@router.post(
    "/profiles/{profile_id}/resume-versions",
    response_model=ResumeVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_resume_version(
    profile_id: str,
    request: CreateResumeVersionRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create a new resume version from text."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Parse the resume text
    parser = ResumeParser()
    resume_data = await parser.parse(request.text)

    # If setting as default, unset others first
    if request.set_as_default:
        await unset_default_versions(db, profile_id)

    # Check if this is the first version - make it default automatically
    existing_count_result = await db.execute(
        select(ResumeVersion).where(ResumeVersion.profile_id == profile_id)
    )
    is_first_version = len(existing_count_result.scalars().all()) == 0
    is_default = request.set_as_default or is_first_version

    # Save the resume text to disk
    file_path = save_resume_file(
        profile_name=profile.name,
        source=request.source,
        content=request.text.encode("utf-8"),
        extension=".txt",
    )

    # Create the version
    version = ResumeVersion(
        id=generate_uuid(),
        profile_id=profile_id,
        name=request.name,
        source=request.source,
        is_default=is_default,
        job_description_id=request.job_description_id,
        raw_text=request.text,
        file_path=file_path,
        parsed_data=resume_data.to_dict(),
        extracted_skills=resume_data.technical_skills,
    )

    db.add(version)

    # Sync to profile if this is the default
    if is_default:
        await sync_default_to_profile(db, profile, version)

    await db.commit()
    await db.refresh(version)

    return version_to_response(version)


@router.post(
    "/profiles/{profile_id}/resume-versions/upload",
    response_model=ResumeVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_resume_version(
    profile_id: str,
    file: UploadFile = File(...),
    name: str = Form(default="Uploaded Resume"),
    set_as_default: bool = Form(default=False),
    db: AsyncSession = Depends(get_db),
):
    """Upload a new resume version from a file."""
    # Verify profile exists
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile not found: {profile_id}",
        )

    # Read file content
    content = await file.read()

    # Handle different file types
    text = None
    content_type = file.content_type or ""

    if "text" in content_type or (file.filename and file.filename.endswith(".txt")):
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not decode text file. Please use UTF-8 encoding.",
            )
    elif "pdf" in content_type or (file.filename and file.filename.endswith(".pdf")):
        try:
            import io
            from pypdf import PdfReader

            def fix_pdf_ligatures(text: str) -> str:
                """Fix common PDF ligature extraction issues.

                Many PDFs use ligature characters that get incorrectly decoded.
                Common issues include 'ti' -> 'N', 'fi' -> garbled chars, etc.
                """
                if not text:
                    return text

                # Common ligature replacements
                replacements = {
                    # Standard ligatures (Unicode)
                    '\ufb01': 'fi',  # fi ligature
                    '\ufb02': 'fl',  # fl ligature
                    '\ufb00': 'ff',  # ff ligature
                    '\ufb03': 'ffi', # ffi ligature
                    '\ufb04': 'ffl', # ffl ligature
                    '\ufb05': 'st',  # st ligature (long s + t)
                    '\ufb06': 'st',  # st ligature variant
                    # Common misreadings from certain fonts
                    'Ɵ': 'ti',       # ti ligature misread
                    'ơ': 'ti',       # another ti variant
                    'Ɵon': 'tion',   # common suffix
                    'Ɵve': 'tive',   # common suffix
                    'Ɵng': 'ting',   # common suffix
                    'Ɵme': 'time',   # common word
                    'Ɵal': 'tial',   # common suffix
                    'ﬁ': 'fi',       # fi ligature alternate
                    'ﬂ': 'fl',       # fl ligature alternate
                    'ﬀ': 'ff',       # ff ligature alternate
                    'ﬃ': 'ffi',      # ffi ligature alternate
                    'ﬄ': 'ffl',      # ffl ligature alternate
                }

                for ligature, replacement in replacements.items():
                    text = text.replace(ligature, replacement)

                # Fix "N" commonly misread as "ti" in certain fonts
                # Pattern: word with "N" where "ti" makes more sense
                import re
                # automaNon -> automation, pracNces -> practices, etc.
                # Look for N followed by common suffixes where ti makes sense
                ti_patterns = [
                    (r'(\w)N(on\b)', r'\1ti\2'),      # -tion
                    (r'(\w)N(ons\b)', r'\1ti\2'),     # -tions
                    (r'(\w)N(onal\b)', r'\1ti\2'),    # -tional
                    (r'(\w)N(ve\b)', r'\1ti\2'),      # -tive
                    (r'(\w)N(ves\b)', r'\1ti\2'),     # -tives
                    (r'(\w)N(ng\b)', r'\1ti\2'),      # -ting
                    (r'(\w)N(me\b)', r'\1ti\2'),      # -time
                    (r'(\w)N(mes\b)', r'\1ti\2'),     # -times
                    (r'(\w)N(al\b)', r'\1ti\2'),      # -tial
                    (r'(\w)N(ally\b)', r'\1ti\2'),    # -tially
                    (r'(\w)N(es\b)', r'\1ti\2'),      # -ties
                    (r'(\w)N(fy\b)', r'\1ti\2'),      # -tify
                    (r'(\w)N(fied\b)', r'\1ti\2'),    # -tified
                    (r'(\w)N(c\b)', r'\1ti\2'),       # -tic
                    (r'(\w)N(cs\b)', r'\1ti\2'),      # -tics
                    (r'(\w)N(cal\b)', r'\1ti\2'),     # -tical
                    (r'(\w)N(cally\b)', r'\1ti\2'),   # -tically
                    (r'pracN', r'practi'),            # practice, practices, practicing
                    (r'acN', r'acti'),                # action, active, activities
                    (r'secN', r'secti'),              # section
                    (r'opN', r'opti'),                # option, optimize
                    (r'esN', r'esti'),                # estimate, estimation
                    (r'enN', r'enti'),                # entity, entities, entire
                    (r'parN', r'parti'),              # partial, participate
                    (r'iniN', r'initi'),              # initial, initiative
                    (r'conN', r'conti'),              # continue, continuous
                    (r'idenN', r'identi'),            # identify, identity
                    (r'quanN', r'quanti'),            # quantity, quantify
                    (r'potenN', r'potenti'),          # potential
                    (r'essenN', r'essenti'),          # essential
                    (r'differenN', r'differenti'),    # differential
                    (r'confidenN', r'confidenti'),    # confidential
                    (r'authenN', r'authenti'),        # authentication
                    (r'automaNo', r'automatio'),      # automation (special case)
                    (r'cerNfi', r'certifi'),          # certification, certified
                    (r'replicaN', r'replicati'),      # replication
                    (r'fricN', r'fricti'),            # friction, frictionless
                    (r'ReacN', r'Reacti'),            # Reactive
                    (r'mulN', r'multi'),              # multiple
                    (r'vulnerabilN', r'vulnerabiliti'),  # vulnerability
                    # Also handle "C" as misread "ti" in certain fonts
                    (r'ReacC', r'Reacti'),            # Reactive
                    (r'fricC', r'fricti'),            # friction, frictionless (C variant)
                    (r'(\w)C(on\b)', r'\1ti\2'),      # -tion (C variant)
                    (r'(\w)C(ve\b)', r'\1ti\2'),      # -tive (C variant)
                    (r'acC', r'acti'),                # action, active (C variant)
                    (r'pracC', r'practi'),            # practice (C variant)
                    (r'opC', r'opti'),                # option (C variant)
                    (r'iniC', r'initi'),              # initial (C variant)
                    (r'authenC', r'authenti'),        # authentication (C variant)
                    (r'potenC', r'potenti'),          # potential (C variant)
                ]

                for pattern, replacement in ti_patterns:
                    text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

                # Fix common word fragments that got cut off due to encoding issues
                # These often happen at word boundaries in certain PDF fonts
                word_fixes = [
                    (r'\bassessme\b', 'assessment'),
                    (r'\bimplementa\b', 'implementation'),
                    (r'\borganiza\b', 'organization'),
                    (r'\bcommunica\b', 'communication'),
                    (r'\bdocumenta\b', 'documentation'),
                    (r'\bpresenta\b', 'presentation'),
                    (r'\boptimiza\b', 'optimization'),
                    (r'\bauthoriza\b', 'authorization'),
                    (r'\bconfigura\b', 'configuration'),
                    (r'\badministra\b', 'administration'),
                    (r'\binfrastruc\b', 'infrastructure'),
                    (r'\barchitec\b', 'architecture'),
                ]

                for pattern, replacement in word_fixes:
                    text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)

                return text

            reader = PdfReader(io.BytesIO(content))
            text_parts = []
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    # Apply ligature fixes to each page
                    page_text = fix_pdf_ligatures(page_text)
                    text_parts.append(page_text)
            text = "\n".join(text_parts)
            if not text.strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Could not extract text from PDF. The PDF may be image-based.",
                )
        except ImportError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="PDF parsing is not available. Please upload a text file.",
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to parse PDF: {str(e)}",
            )
    else:
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file format. Please upload a text file or PDF.",
            )

    # Parse the resume
    parser = ResumeParser()
    resume_data = await parser.parse(text)

    # If setting as default, unset others first
    if set_as_default:
        await unset_default_versions(db, profile_id)

    # Check if this is the first version
    existing_count_result = await db.execute(
        select(ResumeVersion).where(ResumeVersion.profile_id == profile_id)
    )
    is_first_version = len(existing_count_result.scalars().all()) == 0
    is_default = set_as_default or is_first_version

    # Save the uploaded file to disk
    file_path = save_resume_file(
        profile_name=profile.name,
        source=ResumeSource.UPLOADED.value,
        content=content,  # Original file bytes
        original_filename=file.filename,
    )

    # Create the version
    version = ResumeVersion(
        id=generate_uuid(),
        profile_id=profile_id,
        name=name,
        source=ResumeSource.UPLOADED.value,
        is_default=is_default,
        raw_text=text,
        file_path=file_path,
        original_filename=file.filename,
        parsed_data=resume_data.to_dict(),
        extracted_skills=resume_data.technical_skills,
    )

    db.add(version)

    # Sync to profile if this is the default
    if is_default:
        await sync_default_to_profile(db, profile, version)

    await db.commit()
    await db.refresh(version)

    return version_to_response(version)


@router.patch(
    "/profiles/{profile_id}/resume-versions/{version_id}",
    response_model=ResumeVersionResponse,
)
async def update_resume_version(
    profile_id: str,
    version_id: str,
    request: UpdateResumeVersionRequest,
    db: AsyncSession = Depends(get_db),
):
    """Update a resume version (name, is_default)."""
    # Get the version
    result = await db.execute(
        select(ResumeVersion)
        .where(ResumeVersion.id == version_id)
        .where(ResumeVersion.profile_id == profile_id)
    )
    version = result.scalar_one_or_none()

    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume version not found: {version_id}",
        )

    # Update name if provided
    if request.name is not None:
        version.name = request.name

    # Handle is_default change
    if request.is_default is not None:
        if request.is_default:
            # Unset other defaults
            await unset_default_versions(db, profile_id, exclude_id=version_id)
            version.is_default = True

            # Sync to profile
            profile_result = await db.execute(
                select(UserProfile).where(UserProfile.id == profile_id)
            )
            profile = profile_result.scalar_one()
            await sync_default_to_profile(db, profile, version)
        else:
            # Check if this is the only version - can't unset default
            count_result = await db.execute(
                select(ResumeVersion).where(ResumeVersion.profile_id == profile_id)
            )
            versions = count_result.scalars().all()
            if len(versions) == 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot unset default on the only resume version.",
                )
            version.is_default = False

    await db.commit()
    await db.refresh(version)

    return version_to_response(version)


@router.delete(
    "/profiles/{profile_id}/resume-versions/{version_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_resume_version(
    profile_id: str,
    version_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a resume version."""
    # Get the version
    result = await db.execute(
        select(ResumeVersion)
        .where(ResumeVersion.id == version_id)
        .where(ResumeVersion.profile_id == profile_id)
    )
    version = result.scalar_one_or_none()

    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume version not found: {version_id}",
        )

    was_default = version.is_default

    # Delete the version
    await db.delete(version)
    await db.commit()

    # If this was the default, set another version as default
    if was_default:
        remaining_result = await db.execute(
            select(ResumeVersion)
            .where(ResumeVersion.profile_id == profile_id)
            .order_by(ResumeVersion.created_at.desc())
            .limit(1)
        )
        new_default = remaining_result.scalar_one_or_none()

        if new_default:
            new_default.is_default = True

            # Sync to profile
            profile_result = await db.execute(
                select(UserProfile).where(UserProfile.id == profile_id)
            )
            profile = profile_result.scalar_one()
            await sync_default_to_profile(db, profile, new_default)

            await db.commit()


@router.post(
    "/profiles/{profile_id}/resume-versions/{version_id}/set-default",
    response_model=ResumeVersionResponse,
)
async def set_default_resume_version(
    profile_id: str,
    version_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Set a resume version as the default."""
    # Get the version
    result = await db.execute(
        select(ResumeVersion)
        .where(ResumeVersion.id == version_id)
        .where(ResumeVersion.profile_id == profile_id)
    )
    version = result.scalar_one_or_none()

    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume version not found: {version_id}",
        )

    # Unset other defaults
    await unset_default_versions(db, profile_id, exclude_id=version_id)

    # Set this version as default
    version.is_default = True

    # Sync to profile
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one()
    await sync_default_to_profile(db, profile, version)

    await db.commit()
    await db.refresh(version)

    return version_to_response(version)


@router.get(
    "/profiles/{profile_id}/resume-versions/{version_id}/download-pdf",
)
async def download_resume_version_pdf(
    profile_id: str,
    version_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Download a resume version as a professionally formatted PDF file."""
    from fastapi.responses import Response
    import re

    # Get the version and profile (for settings)
    result = await db.execute(
        select(ResumeVersion)
        .where(ResumeVersion.id == version_id)
        .where(ResumeVersion.profile_id == profile_id)
    )
    version = result.scalar_one_or_none()

    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resume version not found: {version_id}",
        )

    # Get profile for settings
    profile_result = await db.execute(
        select(UserProfile).where(UserProfile.id == profile_id)
    )
    profile = profile_result.scalar_one_or_none()

    # Generate PDF from resume text using fpdf2
    try:
        from fpdf import FPDF
        import io

        # Month names for date formatting
        MONTH_NAMES = {
            '01': 'January', '1': 'January',
            '02': 'February', '2': 'February',
            '03': 'March', '3': 'March',
            '04': 'April', '4': 'April',
            '05': 'May', '5': 'May',
            '06': 'June', '6': 'June',
            '07': 'July', '7': 'July',
            '08': 'August', '8': 'August',
            '09': 'September', '9': 'September',
            '10': 'October',
            '11': 'November',
            '12': 'December',
        }

        def format_date_range(text: str) -> str:
            """Convert MM/YYYY date formats to Month YYYY."""
            # Pattern: MM/YYYY or M/YYYY
            def replace_date(match):
                month = match.group(1)
                year = match.group(2)
                month_name = MONTH_NAMES.get(month, month)
                return f"{month_name} {year}"

            # Replace date patterns like 11/2011, 9/2017, etc.
            text = re.sub(r'\b(\d{1,2})/(\d{4})\b', replace_date, text)
            return text

        def clean_text_for_pdf(text: str) -> str:
            """Replace special characters with ASCII equivalents for PDF."""
            if not text:
                return text
            replacements = {
                '•': '-', '–': '-', '—': '-',
                '"': '"', '"': '"',  # Curly double quotes to straight
                ''': "'", ''': "'",  # Curly single quotes to straight
                '„': '"', '‟': '"',  # Other quote variants
                '…': '...', '→': '->', '←': '<-',
                '©': '(c)', '®': '(R)', '™': '(TM)',
            }
            for char, replacement in replacements.items():
                text = text.replace(char, replacement)
            # Format dates
            text = format_date_range(text)
            return text.encode('latin-1', errors='replace').decode('latin-1')

        def is_section_header(line: str) -> bool:
            """Check if a line is a section header."""
            stripped = line.strip()
            # Remove markdown bold markers for checking
            check_text = stripped.replace('**', '').strip()
            # Section headers are typically all caps or specific keywords
            section_keywords = [
                'PROFESSIONAL SUMMARY', 'SUMMARY', 'EXPERIENCE', 'WORK EXPERIENCE',
                'EDUCATION', 'CERTIFICATIONS', 'SKILLS', 'TECHNICAL SKILLS',
                'PROJECTS', 'ACHIEVEMENTS', 'AWARDS', 'PUBLICATIONS',
                'LANGUAGES', 'INTERESTS', 'REFERENCES', 'OBJECTIVE',
                'PROFESSIONAL EXPERIENCE', 'CAREER HISTORY', 'QUALIFICATIONS',
            ]
            return check_text.upper() in section_keywords or (check_text.isupper() and len(check_text) < 40)

        def is_company_line(line: str) -> bool:
            """Check if a line is likely a company/position line (should be bold)."""
            # Lines that contain location patterns like "City, ST" or end with dates
            stripped = line.strip().replace('**', '')
            # Check for common company line patterns
            has_location = bool(re.search(r',\s*[A-Z]{2}\b', stripped))  # City, ST pattern
            has_date_range = bool(re.search(r'\d{4}\s*[-–]\s*(\d{4}|Present)', stripped, re.IGNORECASE))
            return has_location or has_date_range

        def is_header_content_line(line: str) -> bool:
            """Check if line is part of the header (name, contact info, etc.) to skip."""
            stripped = line.strip().lower()
            # Skip lines that look like contact info
            if '@' in stripped and '.' in stripped:  # Email
                return True
            if re.search(r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}', stripped):  # Phone
                return True
            if 'linkedin.com' in stripped:
                return True
            if re.search(r'^\s*[a-z\s]+,\s*[a-z]{2}\s*$', stripped, re.IGNORECASE):  # Just location
                return True
            return False

        # Parse resume data for structured formatting
        parsed = version.parsed_data or {}
        name = clean_text_for_pdf(parsed.get("name", ""))
        email = clean_text_for_pdf(parsed.get("email", ""))
        phone = clean_text_for_pdf(parsed.get("phone", ""))
        location = clean_text_for_pdf(parsed.get("location", ""))
        linkedin = clean_text_for_pdf(parsed.get("linkedin", ""))

        # Fallback: try to extract name and location from raw_text if not in parsed_data
        if version.raw_text:
            lines = version.raw_text.strip().split('\n')
            for line in lines[:10]:
                line = line.strip()
                if not line:
                    continue

                # Extract name if not found
                if not name:
                    # Skip contact info lines for name extraction
                    if '@' in line or 'http' in line.lower() or 'linkedin' in line.lower():
                        pass
                    elif '|' in line and ('@' in line or re.search(r'\d{3}[-.\s]?\d{3}', line)):
                        pass
                    elif re.match(r'^[A-Z][a-z]+(\s+[A-Z][a-z]+){1,3}$', line) and len(line) < 50:
                        name = clean_text_for_pdf(line)
                    elif re.match(r'^[A-Z]+(\s+[A-Z]+){1,3}$', line) and len(line) < 50:
                        name = clean_text_for_pdf(line.title())

                # Extract location if not found (from pipe-delimited contact line)
                if not location and '|' in line:
                    parts = [p.strip() for p in line.split('|')]
                    for part in parts:
                        # Skip parts that look like phone, email, or URL
                        if '@' in part or re.search(r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}', part):
                            continue
                        if 'linkedin.com' in part.lower() or 'github.com' in part.lower():
                            continue
                        if 'http' in part.lower() or 'www.' in part.lower():
                            continue
                        # This might be location
                        if len(part) < 50 and re.search(r'[A-Za-z]', part):
                            location = clean_text_for_pdf(part)
                            break

        # Get settings from profile
        title_tag = profile.resume_title_tag if profile else None
        max_pages = profile.resume_max_pages if profile else 2

        # Get raw text
        raw_text = version.raw_text or ""
        raw_text = raw_text.replace('\r\n', '\n').replace('\r', '\n')

        # Prepare contact parts once
        contact_parts = []
        if location:
            contact_parts.append(location)
        if phone:
            contact_parts.append(phone)
        if email:
            contact_parts.append(email)
        if linkedin:
            linkedin_display = linkedin.replace('https://www.', '').replace('http://www.', '').replace('https://', '').replace('http://', '')
            contact_parts.append(linkedin_display)

        def generate_pdf_with_settings(
            margin: float,
            name_font: float,
            body_font: float,
            header_font: float,
            line_height: float,
            section_spacing: float,
            contact_font: float,
        ) -> tuple[bytes, int]:
            """Generate PDF with specific settings and return (bytes, page_count)."""

            class ResumePDF(FPDF):
                def footer(self):
                    pass  # No footer for clean look

            pdf = ResumePDF()
            pdf.set_auto_page_break(auto=True, margin=margin)
            pdf.add_page()
            pdf.set_margins(margin, margin, margin)

            # Header - Name (bold, not capitalized, centered)
            if name:
                pdf.set_font("Helvetica", "B", name_font)
                pdf.set_text_color(0, 0, 0)
                pdf.cell(0, name_font * 0.55, name, align="C", new_x="LMARGIN", new_y="NEXT")

            # Contact info line (centered)
            if contact_parts:
                pdf.set_font("Helvetica", "", contact_font)
                pdf.set_text_color(100, 100, 100)
                pdf.cell(0, contact_font * 0.55, " | ".join(contact_parts), align="C", new_x="LMARGIN", new_y="NEXT")

            # Professional title tag (centered, capitalized, below contact info)
            if title_tag:
                pdf.ln(2)
                pdf.set_font("Helvetica", "B", header_font)
                pdf.set_text_color(80, 80, 80)
                pdf.cell(0, header_font * 0.55, clean_text_for_pdf(title_tag.upper()), align="C", new_x="LMARGIN", new_y="NEXT")

            pdf.ln(section_spacing)

            # Write resume content with these settings
            def write_content_with_settings(pdf_obj, text: str):
                """Write resume content with configurable font sizes."""
                paragraphs = text.split('\n')
                skip_until_content = True

                for para in paragraphs:
                    stripped = para.strip()

                    if not stripped:
                        if not skip_until_content:
                            pdf_obj.ln(line_height / 2)
                        continue

                    # Skip header lines (name, contact info) at the top
                    if skip_until_content:
                        if is_section_header(stripped):
                            skip_until_content = False
                        elif is_header_content_line(stripped):
                            continue
                        elif len(stripped) < 100 and not any(c in stripped for c in ['-', '•', '·']):
                            continue

                    if skip_until_content:
                        continue

                    # Check for section headers
                    if is_section_header(stripped):
                        header_text = stripped.replace('**', '').strip().upper()

                        # Section header
                        pdf_obj.ln(section_spacing)
                        pdf_obj.set_font("Helvetica", "", header_font)
                        pdf_obj.set_text_color(30, 64, 175)
                        pdf_obj.cell(0, line_height + 0.5, clean_text_for_pdf(header_text), new_x="LMARGIN", new_y="NEXT")
                        # Underline
                        pdf_obj.set_draw_color(30, 64, 175)
                        pdf_obj.set_line_width(0.2)
                        line_end = 210 - margin
                        pdf_obj.line(margin, pdf_obj.get_y(), line_end, pdf_obj.get_y())
                        pdf_obj.ln(section_spacing / 2)
                        pdf_obj.set_font("Helvetica", "", body_font)
                        pdf_obj.set_text_color(51, 51, 51)
                        continue

                    # Company/position lines (bold)
                    clean_para = stripped.replace('**', '')
                    if is_company_line(clean_para):
                        pdf_obj.set_font("Helvetica", "B", body_font)
                        pdf_obj.write(line_height, clean_text_for_pdf(clean_para))
                        pdf_obj.set_font("Helvetica", "", body_font)
                        pdf_obj.ln(line_height)
                        continue

                    # Regular content with bold handling
                    parts = re.split(r'(\*\*[^*]+\*\*)', stripped)
                    for part in parts:
                        if part.startswith('**') and part.endswith('**'):
                            bold_text = clean_text_for_pdf(part[2:-2])
                            pdf_obj.set_font("Helvetica", "B", body_font)
                            pdf_obj.write(line_height, bold_text)
                            pdf_obj.set_font("Helvetica", "", body_font)
                        else:
                            pdf_obj.write(line_height, clean_text_for_pdf(part))
                    pdf_obj.ln(line_height)

            write_content_with_settings(pdf, raw_text)

            pdf_output = io.BytesIO()
            pdf.output(pdf_output)
            pdf_bytes = pdf_output.getvalue()

            return pdf_bytes, pdf.page_no()

        # Progressive settings: (margin, name_font, body_font, header_font, line_height, section_spacing, contact_font)
        # Start comfortable, progressively tighten to fit content
        settings_progression = [
            # Comfortable defaults
            (15, 18, 10, 11, 5.0, 4.0, 9),
            # Slightly tighter
            (13, 17, 9.5, 10.5, 4.7, 3.5, 8.5),
            # Tighter margins and fonts
            (11, 16, 9, 10, 4.4, 3.0, 8),
            # More compact
            (10, 15, 8.5, 9.5, 4.2, 2.5, 7.5),
            # Very compact
            (9, 14, 8, 9, 4.0, 2.0, 7),
            # Maximum compression
            (8, 13, 7.5, 8.5, 3.8, 1.5, 7),
        ]

        # Try each setting until we fit within page limit
        pdf_bytes = None
        for i, (margin, name_font, body_font, header_font, line_height, section_spacing, contact_font) in enumerate(settings_progression):
            pdf_bytes, page_count = generate_pdf_with_settings(
                margin, name_font, body_font, header_font, line_height, section_spacing, contact_font
            )

            if page_count <= max_pages:
                break

            # If we've tried all settings and still over, use the last (most compressed) result
            if i == len(settings_progression) - 1:
                # Already have the most compressed version
                pass

        # Create filename
        safe_name = "".join(c if c.isalnum() or c in " -_" else "_" for c in version.name)
        filename = f"{safe_name}.pdf"

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )

    except ImportError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="PDF generation is not available. Please install fpdf2.",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate PDF: {str(e)}",
        )
