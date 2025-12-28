#!/bin/bash
# Generate documentation files including PDF version of installation guide
# Requires: pandoc, wkhtmltopdf (or a LaTeX distribution)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DOCS_DIR="$PROJECT_ROOT/docs"

echo "================================================"
echo "  Hotseat AI - Documentation Generator"
echo "================================================"
echo ""

# Check for pandoc
if ! command -v pandoc &> /dev/null; then
    echo "Warning: pandoc is not installed"
    echo "Install it with:"
    echo "  macOS: brew install pandoc"
    echo "  Ubuntu: sudo apt-get install pandoc"
    echo "  Windows: choco install pandoc"
    echo ""
    echo "Skipping PDF generation..."
    exit 0
fi

# Check for PDF generation capability
PDF_ENGINE=""
if command -v pdflatex &> /dev/null; then
    PDF_ENGINE="--pdf-engine=pdflatex"
elif command -v wkhtmltopdf &> /dev/null; then
    PDF_ENGINE="--pdf-engine=wkhtmltopdf"
elif command -v weasyprint &> /dev/null; then
    PDF_ENGINE="--pdf-engine=weasyprint"
else
    echo "Warning: No PDF engine found"
    echo "Install one of:"
    echo "  - pdflatex (from TeX Live or MacTeX)"
    echo "  - wkhtmltopdf"
    echo "  - weasyprint"
    echo ""
    echo "Generating HTML version instead..."
fi

cd "$DOCS_DIR"

# Generate INSTALL.pdf (or HTML if no PDF engine)
echo "Generating installation guide..."

if [ -n "$PDF_ENGINE" ]; then
    pandoc INSTALL.md \
        -o INSTALL.pdf \
        $PDF_ENGINE \
        --metadata title="Hotseat AI Installation Guide" \
        --metadata author="Hotseat AI Team" \
        --toc \
        --toc-depth=2 \
        -V geometry:margin=1in \
        -V colorlinks=true \
        -V linkcolor=blue \
        -V urlcolor=blue
    echo "Created: docs/INSTALL.pdf"
else
    pandoc INSTALL.md \
        -o INSTALL.html \
        --standalone \
        --metadata title="Hotseat AI Installation Guide" \
        --toc \
        --toc-depth=2 \
        -c https://cdn.jsdelivr.net/npm/github-markdown-css/github-markdown.min.css
    echo "Created: docs/INSTALL.html"
fi

# Generate README PDF/HTML
echo "Generating README guide..."

if [ -n "$PDF_ENGINE" ]; then
    pandoc README.md \
        -o README.pdf \
        $PDF_ENGINE \
        --metadata title="Hotseat AI User Guide" \
        --metadata author="Hotseat AI Team" \
        --toc \
        --toc-depth=2 \
        -V geometry:margin=1in \
        -V colorlinks=true \
        -V linkcolor=blue \
        -V urlcolor=blue
    echo "Created: docs/README.pdf"
fi

# Generate combined documentation
echo "Generating combined documentation..."

if [ -n "$PDF_ENGINE" ]; then
    cat > combined.md << 'EOF'
---
title: Hotseat AI Complete Documentation
author: Hotseat AI Team
date: $(date +%Y-%m-%d)
---

EOF
    cat README.md >> combined.md
    echo -e "\n\n---\n\n" >> combined.md
    cat INSTALL.md >> combined.md
    echo -e "\n\n---\n\n" >> combined.md
    cat SECURITY.md >> combined.md

    pandoc combined.md \
        -o Hotseat-AI-Documentation.pdf \
        $PDF_ENGINE \
        --toc \
        --toc-depth=2 \
        -V geometry:margin=1in \
        -V colorlinks=true \
        -V linkcolor=blue \
        -V urlcolor=blue

    rm combined.md
    echo "Created: docs/Hotseat-AI-Documentation.pdf"
fi

echo ""
echo "================================================"
echo "  Documentation Generation Complete!"
echo "================================================"
echo ""
echo "Generated files:"
ls -la "$DOCS_DIR"/*.pdf 2>/dev/null || ls -la "$DOCS_DIR"/*.html 2>/dev/null || echo "No PDF/HTML files generated"
