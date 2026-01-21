#!/bin/bash
# Bump version across all project components
# Usage: ./scripts/bump-version.sh 0.1.2

set -e

VERSION=$1

if [ -z "$VERSION" ]; then
    echo "Usage: $0 <version>"
    echo "Example: $0 0.1.2"
    exit 1
fi

# Validate version format (semver)
if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[a-zA-Z0-9.]+)?$ ]]; then
    echo "Error: Version must be in semver format (e.g., 0.1.2 or 0.1.2-beta.1)"
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "Bumping version to $VERSION..."

# 1. src-tauri/tauri.conf.json
echo "  Updating src-tauri/tauri.conf.json..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    sed -i '' "s/\"version\": \"[^\"]*\"/\"version\": \"$VERSION\"/" "$PROJECT_ROOT/src-tauri/tauri.conf.json"
else
    sed -i "s/\"version\": \"[^\"]*\"/\"version\": \"$VERSION\"/" "$PROJECT_ROOT/src-tauri/tauri.conf.json"
fi

# 2. src-tauri/Cargo.toml (only the package version, not dependencies)
echo "  Updating src-tauri/Cargo.toml..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    sed -i '' "s/^version = \"[^\"]*\"/version = \"$VERSION\"/" "$PROJECT_ROOT/src-tauri/Cargo.toml"
else
    sed -i "s/^version = \"[^\"]*\"/version = \"$VERSION\"/" "$PROJECT_ROOT/src-tauri/Cargo.toml"
fi

# 3. frontend/package.json
echo "  Updating frontend/package.json..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    sed -i '' "s/\"version\": \"[^\"]*\"/\"version\": \"$VERSION\"/" "$PROJECT_ROOT/frontend/package.json"
else
    sed -i "s/\"version\": \"[^\"]*\"/\"version\": \"$VERSION\"/" "$PROJECT_ROOT/frontend/package.json"
fi

# 4. backend/pyproject.toml
echo "  Updating backend/pyproject.toml..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    sed -i '' "s/^version = \"[^\"]*\"/version = \"$VERSION\"/" "$PROJECT_ROOT/backend/pyproject.toml"
else
    sed -i "s/^version = \"[^\"]*\"/version = \"$VERSION\"/" "$PROJECT_ROOT/backend/pyproject.toml"
fi

# 5. backend/src/main.py (FastAPI version and health check)
echo "  Updating backend/src/main.py..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    # Update FastAPI app version parameter
    sed -i '' "s/version=\"[0-9]*\.[0-9]*\.[0-9]*\"/version=\"$VERSION\"/" "$PROJECT_ROOT/backend/src/main.py"
    # Update health check version
    sed -i '' "s/\"version\": \"[0-9]*\.[0-9]*\.[0-9]*\"/\"version\": \"$VERSION\"/" "$PROJECT_ROOT/backend/src/main.py"
else
    sed -i "s/version=\"[0-9]*\.[0-9]*\.[0-9]*\"/version=\"$VERSION\"/" "$PROJECT_ROOT/backend/src/main.py"
    sed -i "s/\"version\": \"[0-9]*\.[0-9]*\.[0-9]*\"/\"version\": \"$VERSION\"/" "$PROJECT_ROOT/backend/src/main.py"
fi

# 6. Update Cargo.lock (by running cargo check)
echo "  Updating Cargo.lock..."
cd "$PROJECT_ROOT/src-tauri" && cargo check --quiet 2>/dev/null || true

echo ""
echo "Version bumped to $VERSION in:"
echo "  - src-tauri/tauri.conf.json"
echo "  - src-tauri/Cargo.toml"
echo "  - frontend/package.json"
echo "  - backend/pyproject.toml"
echo "  - backend/src/main.py"
echo ""
echo "Next steps:"
echo "  1. Review changes: git diff"
echo "  2. Commit: git add -A && git commit -m \"chore: bump version to $VERSION\""
echo "  3. Tag: git tag v$VERSION"
echo "  4. Push: git push origin main && git push origin v$VERSION"
