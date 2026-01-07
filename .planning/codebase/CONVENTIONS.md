# Coding Conventions

**Analysis Date:** 2026-01-07

## Naming Patterns

**Files:**

- PascalCase.tsx: React components (`Button.tsx`, `ProfileSelectionPage.tsx`)
- camelCase.ts: TypeScript services/utilities (`store.ts`, `api.ts`)
- snake_case.py: Python modules (`interview_engine.py`, `user_profile.py`)
- *.test.ts /*_test.py: Test files (co-located with source)
- index.ts / **init**.py: Barrel exports

**Functions:**

- camelCase for TypeScript/JavaScript (`handleSelectProfile`, `fetchSessions`)
- snake_case for Python (`generate_questions`, `parse_resume`)
- Async: No special prefix for async functions
- Handlers: `handle{EventName}` pattern for event handlers

**Variables:**

- camelCase for TypeScript (`profileMenuOpen`, `currentSession`)
- snake_case for Python (`session_id`, `user_profile`)
- Constants: UPPER_SNAKE_CASE (`DEFAULT_PERSONAS`, `MAX_RETRIES`)
- Private: No underscore prefix convention

**Types:**

- PascalCase for interfaces, no I prefix (`UserProfile`, not `IUserProfile`)
- PascalCase for type aliases (`SessionStatus`, `PersonaResponse`)
- PascalCase for Python Pydantic models (`CreatePersonaRequest`)
- Enums: PascalCase name, UPPER_CASE values (`SessionPhase.QA`)

## Code Style

**Formatting (Frontend):**

- Prettier with `.prettierrc`
- 2-space indentation
- 100 character line length
- Single quotes for strings
- Semicolons required
- Trailing commas: ES5 style
- Arrow parentheses: always

**Formatting (Backend):**

- Black formatter (via pre-commit)
- 100 character line length
- Python 3.11+ target

**Linting (Frontend):**

- ESLint with `.eslintrc.cjs`
- Extends: `eslint:recommended`, `@typescript-eslint/recommended`, `react-hooks/recommended`
- Unused variables with `_` prefix ignored
- `no-explicit-any`: warn
- `console`: warn (except warn/error)

**Linting (Backend):**

- Ruff linter with rules: E, W, F, I, B, C4, UP
- isort for import sorting (black profile)
- MyPy strict type checking

## Import Organization

**Frontend Order:**

1. React and external packages (`react`, `zustand`, `lucide-react`)
2. Internal modules with aliases (`@/services`, `@/components`)
3. Relative imports (`./utils`, `../types`)
4. Type imports (`import type { User }`)

**Path Aliases (tsconfig.json):**

- `@/*` → `src/*`
- `@components/*` → `src/components/*`
- `@services/*` → `src/services/*`
- `@hooks/*` → `src/hooks/*`
- `@utils/*` → `src/utils/*`

**Backend Order:**

1. Standard library (`asyncio`, `json`, `typing`)
2. Third-party packages (`fastapi`, `sqlalchemy`, `pydantic`)
3. Local modules (`from src.models import ...`)

## Error Handling

**Patterns:**

- Backend: Global error handler middleware catches exceptions
- Frontend: Try/catch in async operations
- Custom errors: Extend Error class (Python: Exception)
- Async: Use try/catch, no .catch() chains

**Error Types:**

- Throw on invalid input, missing dependencies
- Log error with context before throwing
- Return structured error responses from API

**API Error Response:**

```python
{
  "error": True,
  "message": "User-friendly message",
  "detail": "Technical details (debug only)"
}
```

## Logging

**Backend Framework:**

- Python `logging` module
- Levels: DEBUG, INFO, WARNING, ERROR
- Configured via `HOTSEAT_LOG_LEVEL` environment variable

**Patterns:**

- Log at service boundaries, API handlers
- Log state transitions, external calls, errors
- Issue: Many `print()` statements need conversion to logger

**Frontend:**

- Custom logger at `frontend/src/services/logger.ts`
- Console methods wrapped for production filtering

## Comments

**When to Comment:**

- Explain why, not what
- Document business logic, algorithms, edge cases
- Avoid obvious comments

**Python Docstrings:**

- Module docstrings: """Module description."""
- Class docstrings: Purpose and usage
- Method docstrings: Brief description, return type

**TypeScript JSDoc:**

- Interface documentation for complex types
- Inline comments for non-obvious logic

**TODO Comments:**

- Format: `// TODO: description` or `# TODO: description`
- Link to issue if exists

## Function Design

**Size:**

- Keep under 50 lines where possible
- Extract helpers for complex logic
- Issue: Several large files (1000+ lines) need refactoring

**Parameters:**

- Max 3-4 parameters
- Use object/dict for more parameters
- Destructure in parameter list (TypeScript)

**Return Values:**

- Explicit return statements
- Return early for guard clauses
- Use Optional/None for missing values

## Module Design

**Exports (Frontend):**

- Named exports preferred
- Default exports for page components
- Barrel files (index.ts) for public API

**Python Modules:**

- `__init__.py` for package exports
- One class per file for models
- Multiple related functions per service file

**Barrel Files:**

- `components/ui/index.ts` re-exports all UI components
- `backend/src/api/__init__.py` aggregates routers

## State Management

**Zustand Stores:**

```typescript
const useProfileStore = create<ProfileState>()(
  persist(
    (set) => ({
      profiles: [],
      selectedProfile: null,
      setSelectedProfile: (profile) => set({ selectedProfile: profile }),
    }),
    { name: 'hotseat-profiles' }
  )
)
```

**Naming:**

- `use{Domain}Store` for store hooks
- `set{Property}` for setters
- `reset{Domain}` for reset functions

---

*Convention analysis: 2026-01-07*
*Update when patterns change*
