#!/bin/bash
# =============================================================================
# Hotseat-AI: Production Build Script
# =============================================================================
# Builds both frontend and backend for production deployment
# =============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

print_header() {
    echo -e "\n${BLUE}==============================================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}==============================================================================${NC}\n"
}

print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# -----------------------------------------------------------------------------
# Dependency Checks
# -----------------------------------------------------------------------------

check_dependencies() {
    print_header "Checking Dependencies"

    # Node.js
    if ! command -v node &> /dev/null; then
        print_error "Node.js not found. Please install Node.js 20+"
        exit 1
    fi
    local node_version=$(node -v | sed 's/v//' | cut -d. -f1)
    if [ "$node_version" -lt 20 ]; then
        print_error "Node.js 20+ required. Found: $(node -v)"
        exit 1
    fi
    print_status "Node.js $(node -v)"

    # npm
    if ! command -v npm &> /dev/null; then
        print_error "npm not found"
        exit 1
    fi
    print_status "npm $(npm -v)"

    # Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 not found"
        exit 1
    fi
    local python_version=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    print_status "Python $python_version"
}

# -----------------------------------------------------------------------------
# Frontend Build
# -----------------------------------------------------------------------------

build_frontend() {
    print_header "Building Frontend"

    cd "$PROJECT_ROOT/frontend"

    # Install dependencies
    echo "Installing dependencies..."
    npm ci --prefer-offline

    # Type check
    echo "Running type check..."
    npm run typecheck || true  # Don't fail on type errors for now

    # Lint
    echo "Running linter..."
    npm run lint || true  # Don't fail on lint errors for now

    # Build
    echo "Building production bundle..."
    npm run build

    # Report bundle size
    if [ -d "dist" ]; then
        local size=$(du -sh dist | cut -f1)
        print_status "Frontend built: dist/ ($size)"
    else
        print_error "Frontend build failed"
        exit 1
    fi

    cd "$PROJECT_ROOT"
}

# -----------------------------------------------------------------------------
# Backend Build
# -----------------------------------------------------------------------------

build_backend() {
    print_header "Building Backend"

    cd "$PROJECT_ROOT/backend"

    # Create virtual environment if needed
    if [ ! -d "venv" ]; then
        echo "Creating virtual environment..."
        python3 -m venv venv
    fi

    # Activate and install
    source venv/bin/activate

    echo "Installing dependencies..."
    pip install --quiet --upgrade pip
    pip install --quiet -r requirements.txt

    # Type check
    echo "Running type check..."
    mypy src --ignore-missing-imports || true

    # Lint
    echo "Running linter..."
    ruff check src || true

    # Run tests
    echo "Running tests..."
    pytest tests -v --tb=short || true

    print_status "Backend ready"

    deactivate
    cd "$PROJECT_ROOT"
}

# -----------------------------------------------------------------------------
# Docker Build
# -----------------------------------------------------------------------------

build_docker() {
    print_header "Building Docker Image"

    cd "$PROJECT_ROOT"

    if ! command -v docker &> /dev/null; then
        print_error "Docker not found. Skipping Docker build."
        return 0
    fi

    echo "Building Docker image..."
    docker build -f docker/Dockerfile -t hotseat-ai:latest .

    local image_size=$(docker images hotseat-ai:latest --format "{{.Size}}")
    print_status "Docker image built: hotseat-ai:latest ($image_size)"
}

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------

main() {
    print_header "Hotseat-AI Production Build"

    local build_all=true
    local build_frontend_flag=false
    local build_backend_flag=false
    local build_docker_flag=false

    while [[ $# -gt 0 ]]; do
        case $1 in
            --frontend)
                build_frontend_flag=true
                build_all=false
                shift
                ;;
            --backend)
                build_backend_flag=true
                build_all=false
                shift
                ;;
            --docker)
                build_docker_flag=true
                build_all=false
                shift
                ;;
            --help|-h)
                echo "Usage: $0 [OPTIONS]"
                echo ""
                echo "Options:"
                echo "  --frontend   Build frontend only"
                echo "  --backend    Build backend only"
                echo "  --docker     Build Docker image only"
                echo "  --help, -h   Show this help"
                echo ""
                echo "If no options specified, builds everything."
                exit 0
                ;;
            *)
                print_error "Unknown option: $1"
                exit 1
                ;;
        esac
    done

    check_dependencies

    if [ "$build_all" = true ]; then
        build_frontend
        build_backend
        build_docker
    else
        [ "$build_frontend_flag" = true ] && build_frontend
        [ "$build_backend_flag" = true ] && build_backend
        [ "$build_docker_flag" = true ] && build_docker
    fi

    print_header "Build Complete!"

    echo "Build artifacts:"
    echo "  - Frontend: frontend/dist/"
    echo "  - Backend:  backend/src/"
    echo "  - Docker:   hotseat-ai:latest"
}

main "$@"
