"""Resume Versions API routes for managing multiple resume versions."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ...models import ResumeSource, ResumeVersion, UserProfile, generate_uuid
from ...storage.database import get_db
from ...services import ResumeParser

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
        extracted_skills=version.extracted_skills,
        parsed_data=version.parsed_data,
        created_at=version.created_at.isoformat() if version.created_at else "",
        updated_at=version.updated_at.isoformat() if version.updated_at else "",
    )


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

    # Create the version
    version = ResumeVersion(
        id=generate_uuid(),
        profile_id=profile_id,
        name=request.name,
        source=request.source,
        is_default=is_default,
        job_description_id=request.job_description_id,
        raw_text=request.text,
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

            reader = PdfReader(io.BytesIO(content))
            text_parts = []
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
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

    # Create the version
    version = ResumeVersion(
        id=generate_uuid(),
        profile_id=profile_id,
        name=name,
        source=ResumeSource.UPLOADED.value,
        is_default=is_default,
        raw_text=text,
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
    """Download a resume version as a PDF file."""
    from fastapi.responses import Response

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

    # Generate PDF from resume text using fpdf2
    try:
        from fpdf import FPDF
        import io

        def clean_text_for_pdf(text: str) -> str:
            """Replace special characters with ASCII equivalents for PDF."""
            if not text:
                return text
            replacements = {
                '•': '-', '–': '-', '—': '-',
                '"': '"', '"': '"', ''': "'", ''': "'",
                '…': '...', '→': '->', '←': '<-',
                '©': '(c)', '®': '(R)', '™': '(TM)',
            }
            for char, replacement in replacements.items():
                text = text.replace(char, replacement)
            return text.encode('latin-1', errors='replace').decode('latin-1')

        # Parse resume data for structured formatting
        parsed = version.parsed_data or {}
        name = clean_text_for_pdf(parsed.get("name", "Resume"))
        email = clean_text_for_pdf(parsed.get("email", ""))
        phone = clean_text_for_pdf(parsed.get("phone", ""))
        location = clean_text_for_pdf(parsed.get("location", ""))

        # Create PDF
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        # Header - Name
        pdf.set_font("Helvetica", "B", 24)
        pdf.set_text_color(30, 64, 175)  # Blue
        pdf.cell(0, 12, name or "Resume", align="C", new_x="LMARGIN", new_y="NEXT")

        # Contact info
        contact_parts = [p for p in [email, phone, location] if p]
        if contact_parts:
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(100, 100, 100)
            pdf.cell(0, 6, " | ".join(contact_parts), align="C", new_x="LMARGIN", new_y="NEXT")

        # Divider line
        pdf.ln(3)
        pdf.set_draw_color(37, 99, 235)
        pdf.set_line_width(0.5)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(8)

        # Source badge
        pdf.set_font("Helvetica", "I", 9)
        pdf.set_text_color(30, 64, 175)
        source_label = version.source.replace('_', ' ').title() + " Version"
        pdf.cell(0, 5, source_label, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)

        # Skills section
        skills = version.extracted_skills or []
        if skills:
            pdf.set_font("Helvetica", "B", 12)
            pdf.set_text_color(30, 64, 175)
            pdf.cell(0, 8, "SKILLS", new_x="LMARGIN", new_y="NEXT")

            pdf.set_draw_color(200, 200, 200)
            pdf.set_line_width(0.2)
            pdf.line(10, pdf.get_y(), 200, pdf.get_y())
            pdf.ln(4)

            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(55, 48, 163)
            skills_text = " | ".join([clean_text_for_pdf(s) for s in skills[:20]])
            pdf.multi_cell(0, 5, skills_text)
            pdf.ln(6)

        # Resume content section
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(30, 64, 175)
        pdf.cell(0, 8, "RESUME CONTENT", new_x="LMARGIN", new_y="NEXT")

        pdf.set_draw_color(200, 200, 200)
        pdf.set_line_width(0.2)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(4)

        # Resume text content
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(51, 51, 51)

        raw_text = version.raw_text or ""
        raw_text = raw_text.replace('\r\n', '\n').replace('\r', '\n')
        raw_text = clean_text_for_pdf(raw_text)

        pdf.multi_cell(0, 5, raw_text)

        # Output PDF to bytes
        pdf_output = io.BytesIO()
        pdf.output(pdf_output)
        pdf_bytes = pdf_output.getvalue()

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
