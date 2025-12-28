#!/bin/bash
# Build the frontend for production

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

echo "=== Building Hotseat AI Frontend ==="
echo "Frontend directory: $FRONTEND_DIR"

cd "$FRONTEND_DIR"

# Check for Node.js
if ! command -v node &> /dev/null; then
    echo "Error: Node.js is not installed"
    exit 1
fi

# Check for npm
if ! command -v npm &> /dev/null; then
    echo "Error: npm is not installed"
    exit 1
fi

echo "Node.js version: $(node --version)"
echo "npm version: $(npm --version)"

# Install dependencies
echo "Installing dependencies..."
npm ci

# Type check
echo "Running type check..."
npm run typecheck || echo "Warning: Type check had issues, continuing..."

# Lint
echo "Running linter..."
npm run lint || echo "Warning: Linting had issues, continuing..."

# Build for production
echo "Building for production..."
npm run build

# Check build output
if [ -d "dist" ]; then
    echo "=== Frontend build complete ==="
    echo "Output: $FRONTEND_DIR/dist"
    echo "Size: $(du -sh dist | cut -f1)"
    echo "Files:"
    find dist -type f | head -20
else
    echo "Error: Build output directory not found"
    exit 1
fi
