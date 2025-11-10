"""Pytest configuration and shared fixtures."""

import os
import pytest
from unittest.mock import Mock, MagicMock
from fastapi.testclient import TestClient


# Set minimal environment variables before any imports
os.environ.setdefault("AWS_REGION", "eu-west-1")
os.environ.setdefault("VECTOR_BUCKET_NAME", "test-bucket")
os.environ.setdefault("VECTOR_INDEX_NAME", "test-index")


@pytest.fixture
def mock_s3vectors_client():
    """Mock S3 Vectors client for testing."""
    mock_client = MagicMock()

    # Mock exceptions
    mock_client.exceptions.ConflictException = type('ConflictException', (Exception,), {})
    mock_client.exceptions.ResourceNotFoundException = type('ResourceNotFoundException', (Exception,), {})

    # Default successful responses
    mock_client.put_vectors.return_value = {}
    mock_client.query_vectors.return_value = {"vectors": []}
    mock_client.delete_vectors.return_value = {}
    mock_client.create_vector_bucket.return_value = {}
    mock_client.create_index.return_value = {}

    return mock_client


@pytest.fixture
def test_env_vars(monkeypatch):
    """Set test environment variables."""
    monkeypatch.setenv("AWS_REGION", "eu-west-1")
    monkeypatch.setenv("VECTOR_BUCKET_NAME", "test-bucket")
    monkeypatch.setenv("VECTOR_INDEX_NAME", "test-index")
    monkeypatch.setenv("ENFORCE_DIMENSION", "true")
    monkeypatch.setenv("INDEX_DIMENSION", "512")
    monkeypatch.setenv("ADMIN_TOKEN", "test-token")


@pytest.fixture
def test_env_minimal(monkeypatch):
    """Set minimal test environment variables."""
    monkeypatch.setenv("AWS_REGION", "eu-west-1")
    # Clear optional vars
    monkeypatch.delenv("VECTOR_BUCKET_NAME", raising=False)
    monkeypatch.delenv("VECTOR_INDEX_NAME", raising=False)
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)


@pytest.fixture
def client(test_env_vars):
    """FastAPI test client."""
    from src.main import app
    return TestClient(app)


@pytest.fixture
def sample_vector_512():
    """Sample 512-dimensional vector."""
    return [0.1] * 512


@pytest.fixture
def sample_vector_1024():
    """Sample 1024-dimensional vector."""
    return [0.1] * 1024


@pytest.fixture
def sample_metadata():
    """Sample metadata dictionary."""
    return {
        "product_id": "P123",
        "category": "fashion",
        "season": "summer"
    }
