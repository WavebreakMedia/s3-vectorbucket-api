"""Unit tests for schemas.py module."""

import pytest
from pydantic import ValidationError

from src.schemas import (
    VectorOperationRequest,
    QueryMatch,
    VectorOperationResponse,
    CreateBucketRequest,
    CreateIndexRequest,
    AdminSimpleResponse,
)


class TestVectorOperationRequest:
    """Test VectorOperationRequest schema."""

    def test_insert_valid(self):
        """Test valid insert request."""
        req = VectorOperationRequest(
            operation="insert",
            id="test-id",
            vector=[0.1, 0.2, 0.3],
            metadata={"key": "value"}
        )
        assert req.operation == "insert"
        assert req.id == "test-id"
        assert len(req.vector) == 3
        assert req.metadata == {"key": "value"}

    def test_insert_missing_id(self):
        """Test insert request with missing id."""
        with pytest.raises(ValidationError) as exc_info:
            VectorOperationRequest(
                operation="insert",
                vector=[0.1, 0.2, 0.3]
            )
        errors = exc_info.value.errors()
        assert any("id" in str(e) for e in errors)

    def test_insert_missing_vector(self):
        """Test insert request with missing vector."""
        with pytest.raises(ValidationError) as exc_info:
            VectorOperationRequest(
                operation="insert",
                id="test-id"
            )
        errors = exc_info.value.errors()
        assert any("vector" in str(e) for e in errors)

    def test_query_valid(self):
        """Test valid query request."""
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            top_k=10,
            filter={"category": "fashion"}
        )
        assert req.operation == "query"
        assert req.top_k == 10
        assert req.filter == {"category": "fashion"}

    def test_query_missing_vector(self):
        """Test query request with missing vector."""
        with pytest.raises(ValidationError) as exc_info:
            VectorOperationRequest(
                operation="query",
                top_k=5
            )
        errors = exc_info.value.errors()
        assert any("vector" in str(e) for e in errors)

    def test_query_invalid_top_k(self):
        """Test query request with invalid top_k."""
        with pytest.raises(ValidationError) as exc_info:
            VectorOperationRequest(
                operation="query",
                vector=[0.1, 0.2, 0.3],
                top_k=0
            )
        errors = exc_info.value.errors()
        assert any("top_k" in str(e) for e in errors)

    def test_query_defaults(self):
        """Test query request with default values."""
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3]
        )
        assert req.top_k == 10
        assert req.return_metadata is True
        assert req.return_distance is True
        assert req.filter is None

    def test_delete_with_single_id(self):
        """Test valid delete request with single id."""
        req = VectorOperationRequest(
            operation="delete",
            id="test-id"
        )
        assert req.operation == "delete"
        assert req.id == "test-id"

    def test_delete_with_multiple_ids(self):
        """Test valid delete request with multiple ids."""
        req = VectorOperationRequest(
            operation="delete",
            delete_ids=["id1", "id2", "id3"]
        )
        assert req.operation == "delete"
        assert len(req.delete_ids) == 3

    def test_delete_missing_ids(self):
        """Test delete request with no ids."""
        with pytest.raises(ValidationError) as exc_info:
            VectorOperationRequest(
                operation="delete"
            )
        errors = exc_info.value.errors()
        assert any("delete_ids" in str(e) or "id" in str(e) for e in errors)

    def test_bucket_and_index_override(self):
        """Test overriding bucket and index names."""
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2],
            vector_bucket_name="custom-bucket",
            index_name="custom-index"
        )
        assert req.vector_bucket_name == "custom-bucket"
        assert req.index_name == "custom-index"

    def test_invalid_operation(self):
        """Test invalid operation type."""
        with pytest.raises(ValidationError) as exc_info:
            VectorOperationRequest(
                operation="invalid",
                vector=[0.1, 0.2]
            )
        errors = exc_info.value.errors()
        assert any("operation" in str(e) for e in errors)


class TestQueryMatch:
    """Test QueryMatch schema."""

    def test_query_match_full(self):
        """Test QueryMatch with all fields."""
        match = QueryMatch(
            key="vector-1",
            distance=0.123,
            metadata={"category": "test"}
        )
        assert match.key == "vector-1"
        assert match.distance == 0.123
        assert match.metadata == {"category": "test"}

    def test_query_match_minimal(self):
        """Test QueryMatch with minimal fields."""
        match = QueryMatch(key="vector-1")
        assert match.key == "vector-1"
        assert match.distance is None
        assert match.metadata is None


class TestVectorOperationResponse:
    """Test VectorOperationResponse schema."""

    def test_response_insert(self):
        """Test insert operation response."""
        response = VectorOperationResponse(
            operation="insert",
            success=True,
            message="Vector inserted"
        )
        assert response.operation == "insert"
        assert response.success is True
        assert response.results is None

    def test_response_query_with_results(self):
        """Test query operation response with results."""
        matches = [
            QueryMatch(key="v1", distance=0.1),
            QueryMatch(key="v2", distance=0.2),
        ]
        response = VectorOperationResponse(
            operation="query",
            success=True,
            message="Found 2 matches",
            results=matches
        )
        assert response.operation == "query"
        assert len(response.results) == 2
        assert response.results[0].key == "v1"

    def test_response_delete(self):
        """Test delete operation response."""
        response = VectorOperationResponse(
            operation="delete",
            success=True,
            message="Deleted 3 vectors"
        )
        assert response.operation == "delete"
        assert response.success is True


class TestCreateBucketRequest:
    """Test CreateBucketRequest schema."""

    def test_create_bucket_basic(self):
        """Test basic bucket creation request."""
        req = CreateBucketRequest(bucket_name="test-bucket")
        assert req.bucket_name == "test-bucket"
        assert req.kms_key_arn is None

    def test_create_bucket_with_kms(self):
        """Test bucket creation with KMS encryption."""
        req = CreateBucketRequest(
            bucket_name="test-bucket",
            kms_key_arn="arn:aws:kms:eu-west-1:123456789012:key/test"
        )
        assert req.bucket_name == "test-bucket"
        assert req.kms_key_arn is not None

    def test_create_bucket_missing_name(self):
        """Test bucket creation without name."""
        with pytest.raises(ValidationError) as exc_info:
            CreateBucketRequest()
        errors = exc_info.value.errors()
        assert any("bucket_name" in str(e) for e in errors)


class TestCreateIndexRequest:
    """Test CreateIndexRequest schema."""

    def test_create_index_basic(self):
        """Test basic index creation request."""
        req = CreateIndexRequest(
            bucket_name="test-bucket",
            index_name="test-index",
            dimension=512,
            distance_metric="cosine"
        )
        assert req.bucket_name == "test-bucket"
        assert req.index_name == "test-index"
        assert req.dimension == 512
        assert req.distance_metric == "cosine"

    def test_create_index_default_metric(self):
        """Test index creation with default metric."""
        req = CreateIndexRequest(
            bucket_name="test-bucket",
            index_name="test-index",
            dimension=1024
        )
        assert req.distance_metric == "cosine"

    def test_create_index_with_non_filterable(self):
        """Test index creation with non-filterable keys."""
        req = CreateIndexRequest(
            bucket_name="test-bucket",
            index_name="test-index",
            dimension=256,
            distance_metric="euclidean",
            non_filterable_metadata_keys=["description", "text"]
        )
        assert len(req.non_filterable_metadata_keys) == 2

    def test_create_index_missing_required(self):
        """Test index creation with missing required fields."""
        with pytest.raises(ValidationError):
            CreateIndexRequest(
                bucket_name="test-bucket"
                # Missing index_name and dimension
            )


class TestAdminSimpleResponse:
    """Test AdminSimpleResponse schema."""

    def test_admin_response_success(self):
        """Test successful admin response."""
        response = AdminSimpleResponse(
            success=True,
            message="Operation completed"
        )
        assert response.success is True
        assert response.message == "Operation completed"

    def test_admin_response_failure(self):
        """Test failure admin response."""
        response = AdminSimpleResponse(
            success=False,
            message="Operation failed"
        )
        assert response.success is False
        assert response.message == "Operation failed"
