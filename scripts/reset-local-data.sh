#!/bin/bash
# Reset local Hotseat AI data
# This script removes profile data while optionally preserving downloaded models

set -e

DATA_DIR="$HOME/.hotseat-ai"

echo "================================================"
echo "  Hotseat AI - Local Data Reset"
echo "================================================"
echo ""
echo "Data directory: $DATA_DIR"
echo ""

# Check if directory exists
if [ ! -d "$DATA_DIR" ]; then
    echo "No data found at $DATA_DIR"
    exit 0
fi

# Show current usage
echo "Current disk usage:"
du -sh "$DATA_DIR"/* 2>/dev/null || echo "(empty)"
echo ""

# Parse arguments
KEEP_MODELS=false
KEEP_LOGS=false
FORCE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --keep-models)
            KEEP_MODELS=true
            shift
            ;;
        --keep-logs)
            KEEP_LOGS=true
            shift
            ;;
        --force|-f)
            FORCE=true
            shift
            ;;
        --all)
            KEEP_MODELS=false
            KEEP_LOGS=false
            shift
            ;;
        --help|-h)
            echo "Usage: $0 [options]"
            echo ""
            echo "Options:"
            echo "  --keep-models   Preserve downloaded AI models (~3.5GB)"
            echo "  --keep-logs     Preserve log files"
            echo "  --all           Delete everything including models"
            echo "  --force, -f     Skip confirmation prompt"
            echo "  --help, -h      Show this help"
            echo ""
            echo "Default: Deletes profiles/sessions but keeps models"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Default to keeping models if not explicitly set
if [ "$KEEP_MODELS" = false ] && [ "$1" != "--all" ]; then
    KEEP_MODELS=true
fi

echo "Will delete:"
echo "  - Database (hotseat.db) - profiles, sessions, personas"
echo "  - Profile directories (recordings, snapshots)"
if [ "$KEEP_LOGS" = false ]; then
    echo "  - Log files"
fi
echo ""

echo "Will keep:"
if [ "$KEEP_MODELS" = true ]; then
    echo "  - AI models (~3.5GB) in models/ and ollama-models/"
fi
if [ "$KEEP_LOGS" = true ]; then
    echo "  - Log files"
fi
echo ""

# Confirmation
if [ "$FORCE" = false ]; then
    read -p "Continue? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Cancelled."
        exit 0
    fi
fi

echo ""
echo "Resetting data..."

# Delete database
if [ -f "$DATA_DIR/hotseat.db" ]; then
    rm -f "$DATA_DIR/hotseat.db"
    echo "  Deleted: hotseat.db"
fi

# Delete profiles directory (contains recordings, snapshots, etc.)
if [ -d "$DATA_DIR/profiles" ]; then
    rm -rf "$DATA_DIR/profiles"
    echo "  Deleted: profiles/"
fi

# Delete logs if not keeping
if [ "$KEEP_LOGS" = false ] && [ -d "$DATA_DIR/logs" ]; then
    rm -rf "$DATA_DIR/logs"
    echo "  Deleted: logs/"
fi

# Delete models if not keeping
if [ "$KEEP_MODELS" = false ]; then
    if [ -d "$DATA_DIR/models" ]; then
        rm -rf "$DATA_DIR/models"
        echo "  Deleted: models/"
    fi
    if [ -d "$DATA_DIR/ollama-models" ]; then
        rm -rf "$DATA_DIR/ollama-models"
        echo "  Deleted: ollama-models/"
    fi
fi

echo ""
echo "Reset complete!"
echo ""

# Show remaining
if [ -d "$DATA_DIR" ]; then
    echo "Remaining data:"
    du -sh "$DATA_DIR"/* 2>/dev/null || echo "(empty)"
fi
