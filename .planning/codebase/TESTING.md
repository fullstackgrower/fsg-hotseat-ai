# Testing Patterns

**Analysis Date:** 2026-01-07

## Test Framework

**Frontend Runner:**

- Vitest 1.1.0 (`frontend/package.json`)
- Config: `frontend/vite.config.ts` (Vitest integrated)

**Frontend Assertion Library:**

- Vitest built-in expect
- @testing-library/jest-dom for DOM matchers

**Backend Runner:**

- pytest 7.4.0+ (`backend/pyproject.toml`)
- pytest-asyncio 0.23.0+ for async test support

**Run Commands:**

```bash
# Frontend
npm test                              # Run all tests (watch mode)
npm test -- --watch                   # Watch mode explicit
npm run test:ui                       # Vitest UI
npm run test:coverage                 # Coverage report

# Backend
pytest                                # Run all tests
pytest tests/unit                     # Unit tests only
pytest tests/integration              # Integration tests only
pytest --cov=src                      # With coverage
```

## Test File Organization

**Location:**

- Frontend: No test files currently exist (infrastructure ready)
- Backend: `backend/tests/unit/`, `backend/tests/integration/`, `backend/tests/performance/`

**Naming:**

- Frontend: `*.test.ts`, `*.test.tsx` (co-located with source)
- Backend: `test_*.py` in tests directory

**Current Structure:**

```text
backend/tests/
├── unit/                 # Unit tests (empty)
├── integration/          # Integration tests (empty)
├── performance/          # Performance tests (empty)
└── conftest.py          # Pytest fixtures
```

## Test Structure

**Frontend Suite Organization (Vitest pattern):**

```typescript
import { describe, it, expect, beforeEach, vi } from 'vitest';

describe('ComponentName', () => {
  describe('functionName', () => {
    beforeEach(() => {
      // reset state
    });

    it('should handle valid input', () => {
      // arrange
      const input = createTestInput();

      // act
      const result = functionName(input);

      // assert
      expect(result).toEqual(expectedOutput);
    });

    it('should throw on invalid input', () => {
      expect(() => functionName(null)).toThrow('Invalid input');
    });
  });
});
```

**Backend Suite Organization (pytest pattern):**

```python
import pytest
from src.services.interview_engine import InterviewEngine

class TestInterviewEngine:
    @pytest.fixture
    def engine(self):
        return InterviewEngine()

    async def test_generate_greeting(self, engine):
        # arrange
        persona = create_test_persona()

        # act
        greeting = await engine.generate_greeting(persona)

        # assert
        assert "welcome" in greeting.lower()

    async def test_invalid_persona_raises_error(self, engine):
        with pytest.raises(ValueError):
            await engine.generate_greeting(None)
```

**Patterns:**

- Use beforeEach/fixtures for shared setup
- Use afterEach to restore mocks
- Arrange/Act/Assert pattern for test structure
- One assertion focus per test

## Mocking

**Frontend Framework:**

- Vitest built-in mocking (`vi`)
- Module mocking via `vi.mock()` at top of test file

**Frontend Patterns:**

```typescript
import { vi } from 'vitest';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    sessions: {
      get: vi.fn(),
    },
  },
}));

describe('test suite', () => {
  it('mocks API call', async () => {
    vi.mocked(api.sessions.get).mockResolvedValue({ id: '123' });

    // test code using mocked API

    expect(api.sessions.get).toHaveBeenCalledWith('123');
  });
});
```

**Backend Framework:**

- pytest fixtures for dependency injection
- `unittest.mock` or `pytest-mock` for mocking

**Backend Patterns:**

```python
from unittest.mock import AsyncMock, patch

@pytest.fixture
def mock_llm():
    with patch('src.ai.llm.LLMService') as mock:
        mock.return_value.generate = AsyncMock(return_value="test response")
        yield mock

async def test_question_generation(mock_llm):
    generator = QuestionGenerator()
    questions = await generator.generate(job_description="...")
    assert len(questions) > 0
```

**What to Mock:**

- External APIs (Ollama, whisper.cpp)
- File system operations
- Database connections
- Time/dates

**What NOT to Mock:**

- Pure functions, utilities
- Internal business logic
- Pydantic models

## Fixtures and Factories

**Backend Test Data (pytest):**

```python
# conftest.py
@pytest.fixture
def test_user_profile():
    return UserProfile(
        id="test-id",
        name="Test User",
        email="test@example.com",
    )

@pytest.fixture
def test_session(test_user_profile):
    return InterviewSession(
        id="session-123",
        profile_id=test_user_profile.id,
        status=SessionStatus.CREATED,
    )
```

**Frontend Test Data:**

```typescript
// test-utils.ts
export function createTestProfile(overrides?: Partial<UserProfile>): UserProfile {
  return {
    id: 'test-id',
    name: 'Test User',
    targetRole: 'Software Engineer',
    ...overrides,
  };
}
```

**Location:**

- Backend: `backend/tests/conftest.py`
- Frontend: `frontend/src/test-utils.ts` (to be created)

## Coverage

**Requirements:**

- No enforced coverage target currently
- pytest-cov configured for coverage reporting
- Vitest coverage via @vitest/coverage-v8

**Configuration (Backend):**

```toml
# pyproject.toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "-v --cov=src --cov-report=term-missing"
```

**View Coverage:**

```bash
# Backend
pytest --cov=src --cov-report=html
open htmlcov/index.html

# Frontend
npm run test:coverage
open coverage/index.html
```

## Test Types

**Unit Tests:**

- Scope: Test single function/class in isolation
- Mocking: Mock all external dependencies
- Speed: Must run in <1s per test
- Location: `backend/tests/unit/`, frontend co-located

**Integration Tests:**

- Scope: Test multiple modules together
- Mocking: Mock only external boundaries (Ollama, whisper)
- Database: Use test database
- Location: `backend/tests/integration/`

**E2E Tests:**

- Framework: Not currently configured
- Scope: Full user flows
- Status: Not implemented

## Common Patterns

**Async Testing (Backend):**

```python
@pytest.mark.asyncio
async def test_async_operation():
    result = await async_function()
    assert result == 'expected'
```

**Async Testing (Frontend):**

```typescript
it('should handle async operation', async () => {
  const result = await asyncFunction();
  expect(result).toBe('expected');
});
```

**Error Testing:**

```python
# Backend
async def test_raises_on_invalid_input():
    with pytest.raises(ValueError, match="Invalid"):
        await function_call(invalid_input)
```

```typescript
// Frontend
it('should throw on invalid input', () => {
  expect(() => functionCall(null)).toThrow('error message');
});

it('should reject on failure', async () => {
  await expect(asyncCall()).rejects.toThrow('error message');
});
```

**Snapshot Testing:**

- Not currently used in this codebase
- Prefer explicit assertions

## Current Test Coverage Gaps

**Critical Gaps:**

- No tests exist for `interview_engine.py` (core logic)
- No tests for `report_generator.py` (scoring)
- No tests for `question_generator.py` (AI integration)
- No tests for WebSocket handlers
- No frontend component tests

**Priority Areas:**

1. Interview engine flow
2. Report generation and scoring
3. Resume parsing
4. WebSocket message handling
5. Frontend form validation

---

*Testing analysis: 2026-01-07*
*Update when test patterns change*
