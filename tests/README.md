# Test Suite Documentation

## Overview

Comprehensive test suite for the S3 Vector API with **90% code coverage** and **85 tests** covering all major functionality.

## Test Statistics

- **Total Tests**: 85
- **Code Coverage**: 90%
- **Test Types**: Unit tests, Integration tests, Schema validation tests

## Test Structure

```
tests/
├── conftest.py              # Pytest fixtures and configuration
├── test_api.py             # Integration tests for API endpoints (26 tests)
├── test_config.py          # Configuration and settings tests (6 tests)
├── test_schemas.py         # Pydantic schema validation tests (27 tests)
└── test_service.py         # Business logic unit tests (26 tests)
```

## Running Tests

### All Tests with Coverage
```bash
./run_tests.sh
# or
pytest tests/ --cov=src --cov-report=html --cov-report=term-missing
```

### Unit Tests Only
```bash
./run_tests.sh unit
# or
pytest tests/test_service.py tests/test_schemas.py tests/test_config.py -v
```

### Integration Tests Only
```bash
./run_tests.sh integration
# or
pytest tests/test_api.py -v
```

### Quick Run (No Coverage)
```bash
./run_tests.sh quick
# or
pytest tests/ -v
```

### Single Test File
```bash
pytest tests/test_service.py -v
```

### Single Test Class
```bash
pytest tests/test_service.py::TestHandleInsert -v
```

### Single Test Function
```bash
pytest tests/test_service.py::TestHandleInsert::test_handle_insert_success -v
```

## Test Coverage by Module

| Module | Coverage | Missing Lines |
|--------|----------|---------------|
| `src/api.py` | 100% | - |
| `src/config.py` | 100% | - |
| `src/main.py` | 100% | - |
| `src/schemas.py` | 100% | - |
| `src/service.py` | 84% | Error handling edge cases |
| `src/s3vectors_client.py` | 57% | Singleton pattern internals |
| **TOTAL** | **90%** | - |

## Test Categories

### 1. API Integration Tests (`test_api.py`)

Tests the FastAPI endpoints with mocked S3 client:

- **Vector Operations** (11 tests)
  - Insert vector (default/custom bucket)
  - Query vectors (with/without filters)
  - Delete vectors (single/multiple)
  - Validation errors (missing fields, invalid operations)

- **Admin Bucket Operations** (6 tests)
  - Create bucket (basic/with KMS)
  - Authorization (missing/wrong token)
  - Conflict handling (bucket already exists)

- **Admin Index Operations** (8 tests)
  - Create index (cosine/euclidean)
  - Non-filterable metadata keys
  - Validation (invalid metric, missing fields)
  - Error handling (bucket not found, index exists)

- **Admin Token Optional** (1 test)
  - No token required when ADMIN_TOKEN not configured

### 2. Service Layer Unit Tests (`test_service.py`)

Tests business logic with mocked dependencies:

- **Helper Functions** (5 tests)
  - Vector float32 conversion
  - Bucket/index resolution (request/settings/missing)

- **Insert Operations** (4 tests)
  - Successful insertion
  - Dimension validation (pass/fail)
  - S3 client errors

- **Query Operations** (3 tests)
  - Successful query with results
  - Query with metadata filters
  - S3 client errors

- **Delete Operations** (3 tests)
  - Single vector deletion
  - Multiple vector deletion
  - Validation (no IDs provided)

- **Operation Dispatcher** (4 tests)
  - Route to insert/query/delete
  - Invalid operation handling

- **Admin Operations** (7 tests)
  - Bucket creation (basic/with KMS/already exists)
  - Index creation (cosine/euclidean/invalid metric)
  - Non-filterable metadata keys
  - Bucket not found error

### 3. Schema Validation Tests (`test_schemas.py`)

Tests Pydantic models and validators:

- **VectorOperationRequest** (12 tests)
  - Insert validation (id + vector required)
  - Query validation (vector required, top_k >= 1)
  - Delete validation (id or delete_ids required)
  - Bucket/index overrides
  - Invalid operation types

- **QueryMatch** (2 tests)
  - Full/minimal field validation

- **VectorOperationResponse** (3 tests)
  - Insert/query/delete responses

- **CreateBucketRequest** (3 tests)
  - Basic/with KMS/missing name

- **CreateIndexRequest** (4 tests)
  - Basic/default metric/non-filterable keys/missing fields

- **AdminSimpleResponse** (2 tests)
  - Success/failure responses

### 4. Configuration Tests (`test_config.py`)

Tests environment variable loading:

- Settings with all variables
- Minimal configuration (required only)
- Missing required variable (AWS_REGION)
- Default values
- Boolean/integer parsing

## Fixtures

### `conftest.py` Fixtures

- `mock_s3vectors_client`: Mocked boto3 S3 Vectors client
- `test_env_vars`: Full test environment variables
- `test_env_minimal`: Minimal environment (AWS_REGION only)
- `client`: FastAPI TestClient
- `sample_vector_512`: 512-dimensional test vector
- `sample_vector_1024`: 1024-dimensional test vector
- `sample_metadata`: Sample metadata dictionary

## Coverage Gaps

The following areas have lower coverage and could be improved:

1. **`src/s3vectors_client.py` (57%)**:
   - Singleton client caching logic
   - Not critical as it's simple pass-through code

2. **`src/service.py` (84%)**:
   - Exception handling edge cases in catch blocks
   - Generic exception handlers (lines 67-68, 99-100, 142-145, etc.)

These gaps are primarily defensive error handling that's difficult to test without actual AWS S3 Vectors service failures.

## Mock Strategy

All tests use **mocked S3 Vectors client** to avoid:
- AWS credentials requirements
- Actual S3 API calls
- Network dependencies
- Cost of running tests

Mocks are configured in `conftest.py` with realistic return values and exception types.

## Continuous Testing

Tests are designed to run quickly (<2 seconds) and can be integrated into CI/CD pipelines:

```yaml
# Example GitHub Actions
- name: Run tests
  run: |
    pip install -r requirements.txt
    pytest tests/ --cov=src --cov-report=xml
```

## Dependencies

Test dependencies (included in `requirements.txt`):
- `pytest`: Test framework
- `pytest-cov`: Coverage reporting
- `pytest-mock`: Mocking utilities
- `httpx`: FastAPI TestClient backend
