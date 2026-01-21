# Contributing to HotSeatAI

Thank you for your interest in contributing to HotSeatAI! This document provides guidelines and instructions for contributing.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Project Structure](#project-structure)
- [Making Changes](#making-changes)
- [Coding Standards](#coding-standards)
- [Testing](#testing)
- [Submitting Changes](#submitting-changes)
- [Issue Guidelines](#issue-guidelines)

## Code of Conduct

This project follows the [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md). By participating, you agree to uphold this code. Please report unacceptable behavior to the project maintainers.

## Getting Started

### Types of Contributions

We welcome:

- **Bug fixes** - Help us squash bugs
- **Feature improvements** - Enhance existing functionality
- **Documentation** - Improve docs, fix typos, add examples
- **Bug reports** - Report issues with clear reproduction steps
- **Feature requests** - Suggest new features via issues

### Before You Start

1. Check [existing issues](../../issues) to avoid duplicates
2. For large changes, open an issue first to discuss the approach
3. Fork the repository and create a branch for your work

## Development Setup

### Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.11+ | Backend runtime |
| Node.js | 18+ | Frontend tooling |
| Ollama | Latest | Local LLM inference |
| Rust | Latest | Tauri desktop shell (optional) |

### Setup Steps

```bash
# 1. Clone your fork
git clone https://github.com/YOUR_USERNAME/fsg-hotseat-ai.git
cd fsg-hotseat-ai

# 2. Start Ollama
ollama serve

# 3. Backend setup
cd backend
python3.11 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Development dependencies

# 4. Frontend setup (new terminal)
cd frontend
npm install

# 5. Run development servers
# Terminal 1 (backend):
cd backend && source venv/bin/activate && python run_server.py

# Terminal 2 (frontend):
cd frontend && npm run dev
```

Open `http://localhost:5173` in your browser.

### Running with Tauri (Desktop App)

```bash
# Install Tauri CLI
cargo install tauri-cli

# Run desktop app in development mode
cd src-tauri
cargo tauri dev
```

## Project Structure

```
hotseat-ai/
├── frontend/                 # React 18 + TypeScript + Vite
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Page components
│   │   ├── services/         # API client, utilities
│   │   ├── stores/           # Zustand state stores
│   │   └── types/            # TypeScript types
│   └── package.json
│
├── backend/                  # FastAPI Python backend
│   ├── src/
│   │   ├── ai/               # LLM integration, prompts
│   │   ├── api/              # REST API routes
│   │   ├── core/             # Configuration, logging
│   │   ├── data/             # Static data (roles, benchmarks)
│   │   ├── db/               # Database models, migrations
│   │   └── services/         # Business logic
│   ├── models/               # MediaPipe model files
│   └── requirements.txt
│
├── shared/                   # Shared TypeScript types
│   └── types/
│
├── src-tauri/                # Tauri desktop shell (Rust)
│   ├── src/
│   └── Cargo.toml
│
└── docs/                     # Documentation
```

## Making Changes

### Branch Naming

Use descriptive branch names:

- `fix/issue-number-short-description` - Bug fixes
- `feat/short-description` - New features
- `docs/what-changed` - Documentation updates
- `refactor/what-changed` - Code refactoring

### Commit Messages

Write clear, concise commit messages:

```
type: short description

Longer explanation if needed. Wrap at 72 characters.
Explain what and why, not how.

Fixes #123
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

Examples:
- `feat: add keyboard shortcuts for interview controls`
- `fix: prevent crash when microphone disconnects mid-session`
- `docs: update installation instructions for Linux`

## Coding Standards

### Python (Backend)

- **Formatter**: [Ruff](https://github.com/astral-sh/ruff) (format)
- **Linter**: Ruff (lint)
- **Type hints**: Required for function signatures
- **Docstrings**: Required for public functions and classes

```bash
# Format and lint
cd backend
ruff format .
ruff check . --fix
```

### TypeScript (Frontend)

- **Formatter**: Prettier
- **Linter**: ESLint
- **Types**: Strict TypeScript, avoid `any`

```bash
# Format and lint
cd frontend
npm run lint
npm run format  # If configured
```

### General Guidelines

- Keep functions focused and small
- Prefer explicit over implicit
- Handle errors gracefully
- Add comments for complex logic only
- Follow existing patterns in the codebase

## Testing

### Backend Tests

```bash
cd backend
source venv/bin/activate
pytest
pytest --cov=src  # With coverage
```

### Frontend Tests

```bash
cd frontend
npm run test
npm run test:coverage  # With coverage
```

### Before Submitting

- [ ] All tests pass locally
- [ ] New code has appropriate tests
- [ ] Linters pass without errors
- [ ] Documentation updated if needed

## Submitting Changes

### Pull Request Process

1. **Update your branch** with the latest `main`:
   ```bash
   git fetch origin
   git rebase origin/main
   ```

2. **Push your branch**:
   ```bash
   git push origin your-branch-name
   ```

3. **Open a Pull Request** with:
   - Clear title describing the change
   - Description of what changed and why
   - Reference to related issues (`Fixes #123`)
   - Screenshots for UI changes

4. **Address review feedback** promptly

### PR Requirements

- Passes all CI checks
- Has at least one approving review
- No merge conflicts
- Follows coding standards

## Issue Guidelines

### Bug Reports

Include:

1. **Environment**: OS, Python/Node versions, hardware specs
2. **Steps to reproduce**: Numbered, specific steps
3. **Expected behavior**: What should happen
4. **Actual behavior**: What actually happens
5. **Logs/Screenshots**: Relevant error messages or visuals

### Feature Requests

Include:

1. **Problem statement**: What problem does this solve?
2. **Proposed solution**: How should it work?
3. **Alternatives considered**: Other approaches you thought of
4. **Additional context**: Mockups, examples, etc.

## Questions?

- Open a [Discussion](../../discussions) for questions
- Check existing [Issues](../../issues) and Discussions first
- Review the [Documentation](docs/) for architecture details

---

Thank you for contributing to HotSeatAI!
