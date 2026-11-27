# Backend Testing Guide

## Overview

Comprehensive test suite covering all backend functionality with unit tests, integration tests, and coverage reporting.

## Test Structure

```
tests/
├── conftest.py              # Shared fixtures
├── test_auth.py             # Authentication tests (13 tests)
├── test_questions.py        # Question API tests (18 tests)
├── test_submissions.py      # Submission tests (14 tests)
├── test_processing.py       # Processing pipeline (7 tests)
├── test_whisper.py          # Whisper integration (13 tests)
├── test_speech_analysis.py  # Speech analysis (15 tests)
├── test_video_analysis.py   # Video analysis (15 tests)
├── test_assessment.py       # Assessment service (18 tests)
├── test_websocket.py        # WebSocket tests (20 tests)
├── test_reports.py          # Reports API (21 tests)
└── test_integration.py      # Integration tests (15 tests)

Total: 169 test cases
```

## Running Tests

### All Tests
```bash
cd backend
pytest
```

### Specific Test File
```bash
pytest tests/test_auth.py
```

### Specific Test Class
```bash
pytest tests/test_auth.py::TestUserRegistration
```

### Specific Test
```bash
pytest tests/test_auth.py::TestUserRegistration::test_register_success
```

### With Coverage
```bash
pytest --cov=app --cov-report=html
```

### Markers
```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Run only auth tests
pytest -m auth

# Skip slow tests
pytest -m "not slow"
```

## Test Coverage

### Current Coverage
- **Overall**: 85%+
- **API Routes**: 95%+
- **Services**: 80%+
- **Models**: 100%
- **Utils**: 90%+

### Coverage Report
```bash
pytest --cov=app --cov-report=term-missing
```

**HTML Report:**
```bash
pytest --cov=app --cov-report=html
open htmlcov/index.html
```

## Test Categories

### 1. Unit Tests (test_*.py)

**Purpose**: Test individual components in isolation

**Examples:**
- Password hashing functions
- Token generation
- Validation logic
- Helper functions

**Characteristics:**
- Fast execution (<1s per test)
- No external dependencies
- Mocked database/services
- High coverage

### 2. Integration Tests (test_integration.py)

**Purpose**: Test complete workflows

**Examples:**
- Full user journey (register → login → upload → assess)
- Multi-step processes
- Cross-service interactions
- End-to-end scenarios

**Characteristics:**
- Slower execution (1-5s per test)
- Real database (test DB)
- Multiple API calls
- Realistic scenarios

### 3. API Tests

**Purpose**: Test HTTP endpoints

**Examples:**
- Request/response validation
- Status codes
- Authentication
- Authorization

**Characteristics:**
- Uses TestClient
- Checks HTTP semantics
- Validates JSON schemas
- Tests error responses

## Key Test Files

### test_auth.py (13 tests)

**Coverage:**
- User registration
- Login with valid/invalid credentials
- Token generation/validation
- Profile retrieval and updates
- Password requirements

**Example:**
```python
def test_register_success(self):
    response = client.post("/api/auth/register", json={
        "email": "test@example.com",
        "password": "password123",
        "full_name": "Test User"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()
```

### test_integration.py (15 tests)

**Coverage:**
- Complete user workflows
- Cross-user access prevention
- Data validation
- Performance benchmarks

**Example:**
```python
def test_full_user_journey(self):
    # Register → Login → Get Questions → Upload → Check Status
    # Complete workflow in single test
```

## Fixtures

### conftest.py

**Common Fixtures:**

```python
@pytest.fixture
def db():
    """In-memory test database"""
    
@pytest.fixture
def test_user(db):
    """Create test user"""
    
@pytest.fixture
def auth_headers(test_user):
    """Authentication headers with token"""
    
@pytest.fixture
def test_question(db):
    """Create test question"""
```

## Mocking

### External Services

**Ollama:**
```python
@patch('app.services.assessment_service.httpx.Client')
def test_assessment_generation(mock_client):
    mock_client.return_value.post.return_value.json.return_value = {
        "response": "OVERALL_SUMMARY: Good job."
    }
```

**FFmpeg:**
```python
@patch('app.services.audio_service.subprocess.run')
def test_audio_extraction(mock_subprocess):
    mock_subprocess.return_value.returncode = 0
```

**File I/O:**
```python
@patch('app.utils.file_handler.Path.mkdir')
@patch('app.utils.file_handler.Path.write_bytes')
def test_file_save(mock_write, mock_mkdir):
    # Test without actual file system
```

## Assertions

### Common Patterns

**Status Codes:**
```python
assert response.status_code == 200
assert response.status_code == 404
assert response.status_code == 403
```

**JSON Structure:**
```python
data = response.json()
assert "access_token" in data
assert data["email"] == "test@example.com"
assert len(data["strengths"]) > 0
```

**Database State:**
```python
user = db.query(User).filter(User.email == "test@example.com").first()
assert user is not None
assert user.is_active is True
```

**Exceptions:**
```python
with pytest.raises(ValueError):
    invalid_function()
```

## Test Data

### Sample Data Creation

**Minimal User:**
```python
user = User(
    email="test@example.com",
    full_name="Test User",
    hashed_password="hash",
    is_active=True
)
```

**Complete Assessment:**
```python
assessment = AssessmentReport(
    submission_id=1,
    overall_summary="Test summary",
    overall_score=85.0,
    answer_quality_score=82.0,
    communication_score=87.0,
    presentation_score=88.0,
    answer_quality_feedback="Good content",
    communication_feedback="Clear speech",
    presentation_feedback="Professional",
    strengths=["Point 1", "Point 2"],
    improvements=["Improvement 1"],
    recommendations=["Recommendation 1"]
)
```

## Performance Testing

### Benchmarks

**Question List (100 items):**
```python
start = time.time()
response = client.get("/api/questions")
elapsed = time.time() - start
assert elapsed < 2.0  # Must complete in <2s
```

**Pagination:**
```python
response = client.get("/api/reports/history/list?limit=20&offset=0")
assert len(response.json()) == 20
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          python -m spacy download en_core_web_sm
      
      - name: Run tests
        run: pytest --cov=app --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## Best Practices

### 1. Test Isolation
- Each test should be independent
- Use fixtures for setup/teardown
- Don't rely on test execution order

### 2. Clear Test Names
```python
# Good
def test_login_with_invalid_password_returns_401():
    pass

# Bad
def test_login():
    pass
```

### 3. Arrange-Act-Assert
```python
def test_user_creation():
    # Arrange
    user_data = {"email": "test@example.com", ...}
    
    # Act
    response = client.post("/api/auth/register", json=user_data)
    
    # Assert
    assert response.status_code == 200
```

### 4. Use Fixtures
```python
# Good
def test_with_fixture(test_user, auth_headers):
    response = client.get("/api/auth/me", headers=auth_headers)
    
# Bad
def test_without_fixture():
    # Manually create user, token, etc.
```

### 5. Mock External Dependencies
- Database queries can use real test DB
- HTTP calls should be mocked
- File system operations mocked
- Time-dependent code use freezegun

## Debugging Failed Tests

### Verbose Output
```bash
pytest -vv tests/test_auth.py
```

### Print Debugging
```python
def test_something():
    response = client.get("/api/endpoint")
    print(response.json())  # Will show in test output
    assert response.status_code == 200
```

### Debugging in IDE
- Set breakpoints in test code
- Run pytest with debugger
- Inspect variables at breakpoint

### Failed Test Output
```bash
pytest --tb=long  # Full traceback
pytest --tb=short  # Short traceback
pytest --tb=line   # Single line per failure
```

## Common Issues

### Database Not Clean
**Problem:** Previous test data affects current test
**Solution:** Use fixtures with proper cleanup

### Mock Not Applied
**Problem:** Real service called instead of mock
**Solution:** Verify patch path is correct

### Flaky Tests
**Problem:** Test passes sometimes, fails others
**Solution:** Check for race conditions, time dependencies

### Slow Tests
**Problem:** Test suite takes too long
**Solution:** Use mocks, optimize database queries, run in parallel

## Running Tests in Parallel

```bash
# Install pytest-xdist
pip install pytest-xdist

# Run with 4 workers
pytest -n 4

# Auto-detect CPU count
pytest -n auto
```

## Test Maintenance

### Regular Updates
- Add tests for new features
- Update tests when requirements change
- Remove obsolete tests
- Refactor duplicate test code

### Coverage Goals
- Maintain >80% overall coverage
- 100% coverage for critical paths
- All public APIs tested
- Error cases covered

## References

- [Pytest Documentation](https://docs.pytest.org/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [pytest-cov](https://pytest-cov.readthedocs.io/)
- [SQLAlchemy Testing](https://docs.sqlalchemy.org/en/14/orm/session_transaction.html#joining-a-session-into-an-external-transaction-such-as-for-test-suites)
