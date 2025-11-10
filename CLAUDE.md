# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

FastAPI microservice providing an HTTP gateway for Amazon S3 Vectors. Single unified endpoint for vector operations (insert/query/delete) with admin endpoints for managing vector buckets and indexes.

## Running the Service

```bash
# Install dependencies
pip install -r requirements.txt

# Run development server (hot reload)
uvicorn src.main:app --reload

# Run production server
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

## Testing

### Running Tests

```bash
# Run all tests with coverage
./run_tests.sh
# or
pytest tests/ --cov=src --cov-report=html --cov-report=term-missing

# Run only unit tests
./run_tests.sh unit
# or
pytest tests/test_service.py tests/test_schemas.py tests/test_config.py -v

# Run only integration tests
./run_tests.sh integration
# or
pytest tests/test_api.py -v

# Run quick tests (no coverage)
./run_tests.sh quick
# or
pytest tests/ -v
```

Coverage reports are generated in `htmlcov/index.html`.

### Test Structure

- **`tests/conftest.py`**: Pytest fixtures and configuration (mock S3 client, test environments)
- **`tests/test_service.py`**: Unit tests for business logic (service layer)
- **`tests/test_schemas.py`**: Unit tests for Pydantic models and validation
- **`tests/test_config.py`**: Unit tests for configuration loading
- **`tests/test_api.py`**: Integration tests for API endpoints

### Manual Testing

**Python Script** (`request.py`): Interactive test script with all endpoints
```bash
# Start server first
uvicorn src.main:app --reload

# Run test script
python request.py
```

**HTTP File** (`requests.http`): REST Client format for VS Code
- Admin operations: create vector bucket, create indexes
- Vector operations: insert, query (with/without filters), delete (single/batch)

## Environment Configuration

Required environment variables (set in `.env` or system environment):

```bash
AWS_REGION=eu-west-1                    # Required (this project uses eu-west-1)
VECTOR_BUCKET_NAME=wbm-prod-vectors     # Default bucket (can be overridden per request)
VECTOR_INDEX_NAME=faces_512_cosine      # Default index (can be overridden per request)
ENFORCE_DIMENSION=true                  # Validate vector dimensions
INDEX_DIMENSION=512                     # Expected vector dimension (if ENFORCE_DIMENSION=true)
ADMIN_TOKEN=your-secret-token           # Optional; if set, required for admin endpoints
```

AWS credentials are picked up from standard SDK chain (environment variables, IAM role, EC2 instance profile, etc).

## Architecture

### Module Structure

- **`src/main.py`**: FastAPI app initialization and router registration
- **`src/api.py`**: Route handlers for `/api/vectors` and `/api/admin/*` endpoints
- **`src/service.py`**: Business logic layer (insert/query/delete operations, bucket/index creation)
- **`src/s3vectors_client.py`**: Singleton boto3 S3 Vectors client factory
- **`src/schemas.py`**: Pydantic models for request/response validation
- **`src/config.py`**: Environment variable configuration using Pydantic BaseSettings

### Request Flow

1. **Client** → `/api/vectors` with `{"operation": "insert|query|delete", ...}`
2. **`api.py`** validates request via Pydantic schema → routes to `service.handle_operation()`
3. **`service.py`** resolves bucket/index (from request or env defaults) → dispatches to operation handler
4. **Operation handler** (`handle_insert`/`handle_query`/`handle_delete`):
   - Converts vectors to float32
   - Validates dimension (if configured)
   - Calls S3 Vectors API via boto3 client
   - Returns structured response

### Key Concepts

**Multi-Index Support**: One vector bucket can contain multiple indexes. Each index has its own dimension, distance metric, and metadata configuration. Specify `vector_bucket_name` and `index_name` in request body to target specific indexes, or omit to use environment defaults.

**Vector Operations**:
- **Insert**: Upserts vector with key (id), embedding, and optional metadata
- **Query**: KNN search with optional metadata filters, returns top_k matches with distances
- **Delete**: Removes vectors by key(s)

**Admin Operations** (require `X-Admin-Token` header if `ADMIN_TOKEN` is set):
- Create vector bucket (with optional KMS encryption)
- Create index within bucket (specify dimension, metric: cosine/euclidean)

### Data Validation

- All vectors are converted to float32 numpy arrays before sending to S3 Vectors
- Dimension validation enforced when `ENFORCE_DIMENSION=true` and `INDEX_DIMENSION` is set
- Pydantic validators ensure required fields based on operation type:
  - `insert`: requires `id` and `vector`
  - `query`: requires `vector`
  - `delete`: requires `id` OR `delete_ids` array

## Common Issues

1. **Missing AWS Credentials**: Ensure AWS credentials are configured via env vars, IAM role, or AWS CLI config
2. **S3 Vectors SDK**: Requires AWS SDK with S3 Vectors support (boto3 with s3vectors client)
3. **Dimension Mismatch**: If `ENFORCE_DIMENSION=true`, all vectors must match `INDEX_DIMENSION`
4. **Pydantic v2**: This project uses Pydantic v2. `BaseSettings` must be imported from `pydantic-settings` package
