"""Unit tests for service.py module."""

import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException
from botocore.exceptions import ClientError

from src.service import (
    handle_insert,
    handle_query,
    handle_delete,
    handle_operation,
    create_vector_bucket,
    create_vector_index,
    _resolve_bucket_and_index,
    _to_float32_list,
)
from src.schemas import (
    VectorOperationRequest,
    CreateBucketRequest,
    CreateIndexRequest,
)


class TestResolveHelpers:
    """Test helper functions."""

    def test_to_float32_list(self):
        """Test vector conversion to float32."""
        input_vector = [1.0, 2.0, 3.0]
        result = _to_float32_list(input_vector)
        assert len(result) == 3
        assert all(isinstance(x, float) for x in result)

    def test_to_float32_list_with_integers(self):
        """Test vector conversion with integer input."""
        input_vector = [1, 2, 3]
        result = _to_float32_list(input_vector)
        assert result == [1.0, 2.0, 3.0]

    @patch('src.service.settings')
    def test_resolve_bucket_and_index_from_request(self, mock_settings):
        """Test resolving bucket and index from request."""
        mock_settings.vector_bucket_name = "default-bucket"
        mock_settings.index_name = "default-index"

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2],
            vector_bucket_name="custom-bucket",
            index_name="custom-index"
        )

        bucket, index = _resolve_bucket_and_index(req)
        assert bucket == "custom-bucket"
        assert index == "custom-index"

    @patch('src.service.settings')
    def test_resolve_bucket_and_index_from_settings(self, mock_settings):
        """Test resolving bucket and index from settings."""
        mock_settings.vector_bucket_name = "default-bucket"
        mock_settings.index_name = "default-index"

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2]
        )

        bucket, index = _resolve_bucket_and_index(req)
        assert bucket == "default-bucket"
        assert index == "default-index"

    @patch('src.service.settings')
    def test_resolve_bucket_and_index_missing(self, mock_settings):
        """Test error when bucket/index not configured."""
        mock_settings.vector_bucket_name = None
        mock_settings.index_name = None

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2]
        )

        with pytest.raises(HTTPException) as exc_info:
            _resolve_bucket_and_index(req)
        assert exc_info.value.status_code == 500


class TestHandleInsert:
    """Test handle_insert function."""

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_handle_insert_success(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test successful vector insertion."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_settings.enforce_dimension = False
        mock_get_client.return_value = mock_s3vectors_client

        req = VectorOperationRequest(
            operation="insert",
            id="test-id",
            vector=[0.1, 0.2, 0.3],
            metadata={"key": "value"}
        )

        response = handle_insert(req)

        assert response.operation == "insert"
        assert response.success is True
        assert "test-id" in response.message
        mock_s3vectors_client.put_vectors.assert_called_once()

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_handle_insert_dimension_validation_pass(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test insertion with dimension validation passing."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_settings.enforce_dimension = True
        mock_settings.index_dimension = 3
        mock_get_client.return_value = mock_s3vectors_client

        req = VectorOperationRequest(
            operation="insert",
            id="test-id",
            vector=[0.1, 0.2, 0.3]
        )

        response = handle_insert(req)
        assert response.success is True

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_handle_insert_dimension_validation_fail(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test insertion with dimension validation failing."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_settings.enforce_dimension = True
        mock_settings.index_dimension = 512
        mock_get_client.return_value = mock_s3vectors_client

        req = VectorOperationRequest(
            operation="insert",
            id="test-id",
            vector=[0.1, 0.2, 0.3]  # Wrong dimension
        )

        with pytest.raises(HTTPException) as exc_info:
            handle_insert(req)
        assert exc_info.value.status_code == 400
        assert "dimension" in str(exc_info.value.detail).lower()

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_handle_insert_client_error(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test insertion with S3 client error."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_settings.enforce_dimension = False
        mock_get_client.return_value = mock_s3vectors_client

        mock_s3vectors_client.put_vectors.side_effect = ClientError(
            {"Error": {"Code": "InvalidRequest"}}, "PutVectors"
        )

        req = VectorOperationRequest(
            operation="insert",
            id="test-id",
            vector=[0.1, 0.2, 0.3]
        )

        with pytest.raises(HTTPException) as exc_info:
            handle_insert(req)
        assert exc_info.value.status_code == 400


class TestHandleQuery:
    """Test handle_query function."""

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_handle_query_success(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test successful vector query."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client

        mock_s3vectors_client.query_vectors.return_value = {
            "vectors": [
                {
                    "key": "vector-1",
                    "distance": 0.1,
                    "metadata": {"category": "test"}
                },
                {
                    "key": "vector-2",
                    "distance": 0.2,
                    "metadata": {"category": "test2"}
                }
            ]
        }

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            top_k=5
        )

        response = handle_query(req)

        assert response.operation == "query"
        assert response.success is True
        assert len(response.results) == 2
        assert response.results[0].key == "vector-1"
        assert response.results[0].distance == 0.1

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_handle_query_with_filter(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test query with metadata filter."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.query_vectors.return_value = {"vectors": []}

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            top_k=10,
            filter={"category": "fashion"}
        )

        response = handle_query(req)

        assert response.success is True
        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        assert "filter" in call_args
        assert call_args["filter"] == {"category": "fashion"}

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_handle_query_client_error(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test query with S3 client error."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client

        mock_s3vectors_client.query_vectors.side_effect = ClientError(
            {"Error": {"Code": "InvalidRequest"}}, "QueryVectors"
        )

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            top_k=5
        )

        with pytest.raises(HTTPException) as exc_info:
            handle_query(req)
        assert exc_info.value.status_code == 400


class TestHandleDelete:
    """Test handle_delete function."""

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_handle_delete_single_id(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test deleting a single vector by id."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client

        req = VectorOperationRequest(
            operation="delete",
            id="test-id"
        )

        response = handle_delete(req)

        assert response.operation == "delete"
        assert response.success is True
        assert "1" in response.message
        call_args = mock_s3vectors_client.delete_vectors.call_args[1]
        assert call_args["keys"] == ["test-id"]

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_handle_delete_multiple_ids(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test deleting multiple vectors by ids."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client

        req = VectorOperationRequest(
            operation="delete",
            delete_ids=["id1", "id2", "id3"]
        )

        response = handle_delete(req)

        assert response.success is True
        assert "3" in response.message
        call_args = mock_s3vectors_client.delete_vectors.call_args[1]
        assert call_args["keys"] == ["id1", "id2", "id3"]

    def test_handle_delete_no_ids(self):
        """Test delete with no ids provided - caught by Pydantic validation."""
        from pydantic import ValidationError

        # Pydantic should catch this before the service function is called
        with pytest.raises(ValidationError) as exc_info:
            VectorOperationRequest(
                operation="delete"
            )
        errors = exc_info.value.errors()
        assert any("delete_ids" in str(e) or "id" in str(e) for e in errors)


class TestHandleOperation:
    """Test handle_operation dispatcher."""

    @patch('src.service.handle_insert')
    def test_handle_operation_insert(self, mock_handle_insert):
        """Test operation dispatcher for insert."""
        mock_handle_insert.return_value = MagicMock()
        req = VectorOperationRequest(
            operation="insert",
            id="test",
            vector=[0.1, 0.2]
        )

        handle_operation(req)
        mock_handle_insert.assert_called_once_with(req)

    @patch('src.service.handle_query')
    def test_handle_operation_query(self, mock_handle_query):
        """Test operation dispatcher for query."""
        mock_handle_query.return_value = MagicMock()
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2]
        )

        handle_operation(req)
        mock_handle_query.assert_called_once_with(req)

    @patch('src.service.handle_delete')
    def test_handle_operation_delete(self, mock_handle_delete):
        """Test operation dispatcher for delete."""
        mock_handle_delete.return_value = MagicMock()
        req = VectorOperationRequest(
            operation="delete",
            id="test"
        )

        handle_operation(req)
        mock_handle_delete.assert_called_once_with(req)

    def test_handle_operation_invalid(self):
        """Test operation dispatcher with invalid operation."""
        # This should be caught by Pydantic validation
        # but testing the service layer
        with pytest.raises(Exception):
            req = MagicMock()
            req.operation = "invalid_operation"
            handle_operation(req)


class TestCreateVectorBucket:
    """Test create_vector_bucket function."""

    @patch('src.service.get_s3vectors_client')
    def test_create_bucket_success(self, mock_get_client, mock_s3vectors_client):
        """Test successful bucket creation."""
        mock_get_client.return_value = mock_s3vectors_client

        req = CreateBucketRequest(bucket_name="test-bucket")
        response = create_vector_bucket(req)

        assert response.success is True
        assert "test-bucket" in response.message
        mock_s3vectors_client.create_vector_bucket.assert_called_once()

    @patch('src.service.get_s3vectors_client')
    def test_create_bucket_with_kms(self, mock_get_client, mock_s3vectors_client):
        """Test bucket creation with KMS encryption."""
        mock_get_client.return_value = mock_s3vectors_client

        req = CreateBucketRequest(
            bucket_name="test-bucket",
            kms_key_arn="arn:aws:kms:eu-west-1:123456789012:key/test"
        )
        response = create_vector_bucket(req)

        assert response.success is True
        call_args = mock_s3vectors_client.create_vector_bucket.call_args[1]
        assert "encryptionConfiguration" in call_args

    @patch('src.service.get_s3vectors_client')
    def test_create_bucket_already_exists(self, mock_get_client, mock_s3vectors_client):
        """Test bucket creation when bucket already exists."""
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.create_vector_bucket.side_effect = mock_s3vectors_client.exceptions.ConflictException()

        req = CreateBucketRequest(bucket_name="test-bucket")
        response = create_vector_bucket(req)

        assert response.success is True
        assert "already exists" in response.message


class TestCreateVectorIndex:
    """Test create_vector_index function."""

    @patch('src.service.get_s3vectors_client')
    def test_create_index_success(self, mock_get_client, mock_s3vectors_client):
        """Test successful index creation."""
        mock_get_client.return_value = mock_s3vectors_client

        req = CreateIndexRequest(
            bucket_name="test-bucket",
            index_name="test-index",
            dimension=512,
            distance_metric="cosine"
        )
        response = create_vector_index(req)

        assert response.success is True
        assert "test-index" in response.message
        assert "512" in response.message
        mock_s3vectors_client.create_index.assert_called_once()

    @patch('src.service.get_s3vectors_client')
    def test_create_index_euclidean(self, mock_get_client, mock_s3vectors_client):
        """Test index creation with euclidean metric."""
        mock_get_client.return_value = mock_s3vectors_client

        req = CreateIndexRequest(
            bucket_name="test-bucket",
            index_name="test-index",
            dimension=1024,
            distance_metric="euclidean"
        )
        response = create_vector_index(req)

        assert response.success is True
        call_args = mock_s3vectors_client.create_index.call_args[1]
        assert call_args["distanceMetric"] == "euclidean"

    @patch('src.service.get_s3vectors_client')
    def test_create_index_invalid_metric(self, mock_get_client, mock_s3vectors_client):
        """Test index creation with invalid metric."""
        mock_get_client.return_value = mock_s3vectors_client

        req = CreateIndexRequest(
            bucket_name="test-bucket",
            index_name="test-index",
            dimension=512,
            distance_metric="invalid"
        )

        with pytest.raises(HTTPException) as exc_info:
            create_vector_index(req)
        assert exc_info.value.status_code == 400

    @patch('src.service.get_s3vectors_client')
    def test_create_index_with_non_filterable_keys(self, mock_get_client, mock_s3vectors_client):
        """Test index creation with non-filterable metadata keys."""
        mock_get_client.return_value = mock_s3vectors_client

        req = CreateIndexRequest(
            bucket_name="test-bucket",
            index_name="test-index",
            dimension=512,
            distance_metric="cosine",
            non_filterable_metadata_keys=["description", "long_text"]
        )
        response = create_vector_index(req)

        assert response.success is True
        call_args = mock_s3vectors_client.create_index.call_args[1]
        assert "metadataConfiguration" in call_args

    @patch('src.service.get_s3vectors_client')
    def test_create_index_bucket_not_found(self, mock_get_client, mock_s3vectors_client):
        """Test index creation when bucket doesn't exist."""
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.create_index.side_effect = mock_s3vectors_client.exceptions.ResourceNotFoundException()

        req = CreateIndexRequest(
            bucket_name="nonexistent-bucket",
            index_name="test-index",
            dimension=512,
            distance_metric="cosine"
        )

        with pytest.raises(HTTPException) as exc_info:
            create_vector_index(req)
        assert exc_info.value.status_code == 404
