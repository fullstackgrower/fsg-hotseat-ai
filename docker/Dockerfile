# syntax=docker/dockerfile:1

# =============================================================================
# Hotseat-AI: Multi-stage Docker Build
# =============================================================================
# Stage 1: Frontend build
# Stage 2: Backend runtime with AI models
# =============================================================================

# -----------------------------------------------------------------------------
# Stage 1: Build Frontend
# -----------------------------------------------------------------------------
FROM node:20-slim AS frontend-builder

WORKDIR /app/frontend

# Install dependencies first (better caching)
COPY frontend/package*.json ./
RUN npm ci --prefer-offline

# Copy source and build
COPY frontend/ ./
RUN npm run build

# -----------------------------------------------------------------------------
# Stage 2: Python Runtime with AI Dependencies
# -----------------------------------------------------------------------------
FROM python:3.11-slim AS runtime

# Prevent Python from writing pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # App configuration
    HOTSEAT_DATA_DIR=/data \
    HOTSEAT_MODEL_DIR=/data/models \
    HOTSEAT_HOST=0.0.0.0 \
    HOTSEAT_PORT=8000

# Install system dependencies for AI libraries (updated for Debian Trixie/Bookworm)
RUN apt-get update && apt-get install -y --no-install-recommends \
    # For OpenCV/MediaPipe
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    # For audio processing
    libsndfile1 \
    ffmpeg \
    # For WeasyPrint PDF generation
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libffi-dev \
    # Cleanup
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source
COPY backend/src ./src
COPY backend/alembic ./alembic
COPY backend/alembic.ini ./

# Copy built frontend from stage 1
COPY --from=frontend-builder /app/frontend/dist ./static

# Create data directory for SQLite and models
RUN mkdir -p /data/models /data/profiles

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/api/v1/system/health')" || exit 1

# Run the application
CMD ["python", "-m", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
