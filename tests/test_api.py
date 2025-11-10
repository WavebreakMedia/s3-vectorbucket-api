"""Integration tests for API endpoints."""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


class TestVectorsEndpoint:
    """Test /api/vectors endpoint."""

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_insert_vector_success(self, mock_settings, mock_get_client, client, mock_s3vectors_client):
        """Test successful vector insertion via API."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_settings.enforce_dimension = False
        mock_get_client.return_value = mock_s3vectors_client

        response = client.post("/api/vectors", json={
            "operation": "insert",
            "id": "test-vector-1",
            "vector": [0.1, 0.2, 0.3],
            "metadata": {"category": "test"}
        })

        assert response.status_code == 200
        data = response.json()
        assert data["operation"] == "insert"
        assert data["success"] is True
        assert "test-vector-1" in data["message"]

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_vector_success(self, mock_settings, mock_get_client, client, mock_s3vectors_client):
        """Test successful vector query via API."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client

        mock_s3vectors_client.query_vectors.return_value = {
            "vectors": [
                {"key": "v1", "distance": 0.1, "metadata": {"cat": "test"}},
                {"key": "v2", "distance": 0.2, "metadata": {"cat": "test2"}}
            ]
        }

        response = client.post("/api/vectors", json={
            "operation": "query",
            "vector": [0.1, 0.2, 0.3],
            "top_k": 5
        })

        assert response.status_code == 200
        data = response.json()
        assert data["operation"] == "query"
        assert data["success"] is True
        assert len(data["results"]) == 2
        assert data["results"][0]["key"] == "v1"

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_with_filter(self, mock_settings, mock_get_client, client, mock_s3vectors_client):
        """Test vector query with metadata filter."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.query_vectors.return_value = {"vectors": []}

        response = client.post("/api/vectors", json={
            "operation": "query",
            "vector": [0.1, 0.2, 0.3],
            "top_k": 10,
            "filter": {"category": "fashion", "season": "summer"}
        })

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_delete_single_vector(self, mock_settings, mock_get_client, client, mock_s3vectors_client):
        """Test deleting a single vector via API."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client

        response = client.post("/api/vectors", json={
            "operation": "delete",
            "id": "test-vector-1"
        })

        assert response.status_code == 200
        data = response.json()
        assert data["operation"] == "delete"
        assert data["success"] is True

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_delete_multiple_vectors(self, mock_settings, mock_get_client, client, mock_s3vectors_client):
        """Test deleting multiple vectors via API."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client

        response = client.post("/api/vectors", json={
            "operation": "delete",
            "delete_ids": ["v1", "v2", "v3"]
        })

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "3" in data["message"]

    def test_insert_missing_id(self, client):
        """Test insert with missing id field."""
        response = client.post("/api/vectors", json={
            "operation": "insert",
            "vector": [0.1, 0.2, 0.3]
        })

        assert response.status_code == 422  # Validation error

    def test_insert_missing_vector(self, client):
        """Test insert with missing vector field."""
        response = client.post("/api/vectors", json={
            "operation": "insert",
            "id": "test-id"
        })

        assert response.status_code == 422  # Validation error

    def test_query_missing_vector(self, client):
        """Test query with missing vector field."""
        response = client.post("/api/vectors", json={
            "operation": "query",
            "top_k": 5
        })

        assert response.status_code == 422  # Validation error

    def test_delete_missing_ids(self, client):
        """Test delete with no id or delete_ids."""
        response = client.post("/api/vectors", json={
            "operation": "delete"
        })

        assert response.status_code == 422  # Validation error

    def test_invalid_operation(self, client):
        """Test with invalid operation type."""
        response = client.post("/api/vectors", json={
            "operation": "invalid_op",
            "vector": [0.1, 0.2, 0.3]
        })

        assert response.status_code == 422  # Validation error

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_custom_bucket_and_index(self, mock_settings, mock_get_client, client, mock_s3vectors_client):
        """Test specifying custom bucket and index."""
        mock_settings.vector_bucket_name = "default-bucket"
        mock_settings.index_name = "default-index"
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.query_vectors.return_value = {"vectors": []}

        response = client.post("/api/vectors", json={
            "operation": "query",
            "vector_bucket_name": "custom-bucket",
            "index_name": "custom-index",
            "vector": [0.1, 0.2, 0.3],
            "top_k": 5
        })

        assert response.status_code == 200


class TestAdminCreateBucket:
    """Test /api/admin/vector-bucket endpoint."""

    @patch('src.service.get_s3vectors_client')
    def test_create_bucket_success(self, mock_get_client, client, mock_s3vectors_client, test_env_vars):
        """Test successful bucket creation."""
        mock_get_client.return_value = mock_s3vectors_client

        response = client.post(
            "/api/admin/vector-bucket",
            headers={"X-Admin-Token": "test-token"},
            json={"bucket_name": "new-bucket"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "new-bucket" in data["message"]

    @patch('src.service.get_s3vectors_client')
    def test_create_bucket_with_kms(self, mock_get_client, client, mock_s3vectors_client, test_env_vars):
        """Test bucket creation with KMS encryption."""
        mock_get_client.return_value = mock_s3vectors_client

        response = client.post(
            "/api/admin/vector-bucket",
            headers={"X-Admin-Token": "test-token"},
            json={
                "bucket_name": "encrypted-bucket",
                "kms_key_arn": "arn:aws:kms:eu-west-1:123456789012:key/test"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_create_bucket_missing_token(self, client, test_env_vars):
        """Test bucket creation without admin token."""
        response = client.post(
            "/api/admin/vector-bucket",
            json={"bucket_name": "new-bucket"}
        )

        assert response.status_code == 403

    def test_create_bucket_wrong_token(self, client, test_env_vars):
        """Test bucket creation with wrong admin token."""
        response = client.post(
            "/api/admin/vector-bucket",
            headers={"X-Admin-Token": "wrong-token"},
            json={"bucket_name": "new-bucket"}
        )

        assert response.status_code == 403

    def test_create_bucket_missing_name(self, client, test_env_vars):
        """Test bucket creation without bucket name."""
        response = client.post(
            "/api/admin/vector-bucket",
            headers={"X-Admin-Token": "test-token"},
            json={}
        )

        assert response.status_code == 422  # Validation error

    @patch('src.service.get_s3vectors_client')
    def test_create_bucket_already_exists(self, mock_get_client, client, mock_s3vectors_client, test_env_vars):
        """Test bucket creation when bucket already exists."""
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.create_vector_bucket.side_effect = mock_s3vectors_client.exceptions.ConflictException()

        response = client.post(
            "/api/admin/vector-bucket",
            headers={"X-Admin-Token": "test-token"},
            json={"bucket_name": "existing-bucket"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "already exists" in data["message"]


class TestAdminCreateIndex:
    """Test /api/admin/vector-index endpoint."""

    @patch('src.service.get_s3vectors_client')
    def test_create_index_success(self, mock_get_client, client, mock_s3vectors_client, test_env_vars):
        """Test successful index creation."""
        mock_get_client.return_value = mock_s3vectors_client

        response = client.post(
            "/api/admin/vector-index",
            headers={"X-Admin-Token": "test-token"},
            json={
                "bucket_name": "test-bucket",
                "index_name": "test-index",
                "dimension": 512,
                "distance_metric": "cosine"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "test-index" in data["message"]
        assert "512" in data["message"]

    @patch('src.service.get_s3vectors_client')
    def test_create_index_euclidean(self, mock_get_client, client, mock_s3vectors_client, test_env_vars):
        """Test index creation with euclidean metric."""
        mock_get_client.return_value = mock_s3vectors_client

        response = client.post(
            "/api/admin/vector-index",
            headers={"X-Admin-Token": "test-token"},
            json={
                "bucket_name": "test-bucket",
                "index_name": "test-index",
                "dimension": 1024,
                "distance_metric": "euclidean"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "euclidean" in data["message"]

    @patch('src.service.get_s3vectors_client')
    def test_create_index_with_non_filterable(self, mock_get_client, client, mock_s3vectors_client, test_env_vars):
        """Test index creation with non-filterable metadata keys."""
        mock_get_client.return_value = mock_s3vectors_client

        response = client.post(
            "/api/admin/vector-index",
            headers={"X-Admin-Token": "test-token"},
            json={
                "bucket_name": "test-bucket",
                "index_name": "test-index",
                "dimension": 256,
                "distance_metric": "cosine",
                "non_filterable_metadata_keys": ["description", "long_text"]
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_create_index_missing_token(self, client, test_env_vars):
        """Test index creation without admin token."""
        response = client.post(
            "/api/admin/vector-index",
            json={
                "bucket_name": "test-bucket",
                "index_name": "test-index",
                "dimension": 512
            }
        )

        assert response.status_code == 403

    def test_create_index_missing_required_fields(self, client, test_env_vars):
        """Test index creation with missing required fields."""
        response = client.post(
            "/api/admin/vector-index",
            headers={"X-Admin-Token": "test-token"},
            json={"bucket_name": "test-bucket"}
        )

        assert response.status_code == 422  # Validation error

    @patch('src.service.get_s3vectors_client')
    def test_create_index_invalid_metric(self, mock_get_client, client, mock_s3vectors_client, test_env_vars):
        """Test index creation with invalid distance metric."""
        mock_get_client.return_value = mock_s3vectors_client

        response = client.post(
            "/api/admin/vector-index",
            headers={"X-Admin-Token": "test-token"},
            json={
                "bucket_name": "test-bucket",
                "index_name": "test-index",
                "dimension": 512,
                "distance_metric": "manhattan"
            }
        )

        assert response.status_code == 400
        data = response.json()
        assert "distance_metric" in data["detail"].lower()

    @patch('src.service.get_s3vectors_client')
    def test_create_index_bucket_not_found(self, mock_get_client, client, mock_s3vectors_client, test_env_vars):
        """Test index creation when bucket doesn't exist."""
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.create_index.side_effect = mock_s3vectors_client.exceptions.ResourceNotFoundException()

        response = client.post(
            "/api/admin/vector-index",
            headers={"X-Admin-Token": "test-token"},
            json={
                "bucket_name": "nonexistent-bucket",
                "index_name": "test-index",
                "dimension": 512,
                "distance_metric": "cosine"
            }
        )

        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["detail"].lower()

    @patch('src.service.get_s3vectors_client')
    def test_create_index_already_exists(self, mock_get_client, client, mock_s3vectors_client, test_env_vars):
        """Test index creation when index already exists."""
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.create_index.side_effect = mock_s3vectors_client.exceptions.ConflictException()

        response = client.post(
            "/api/admin/vector-index",
            headers={"X-Admin-Token": "test-token"},
            json={
                "bucket_name": "test-bucket",
                "index_name": "existing-index",
                "dimension": 512,
                "distance_metric": "cosine"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "already exists" in data["message"]


class TestAdminTokenOptional:
    """Test admin endpoints when ADMIN_TOKEN is not set."""

    @patch('src.service.get_s3vectors_client')
    def test_admin_endpoint_no_token_configured(self, mock_get_client, client, mock_s3vectors_client, test_env_minimal):
        """Test admin endpoint when no admin token is configured."""
        mock_get_client.return_value = mock_s3vectors_client

        # Should succeed without token header when ADMIN_TOKEN not set
        response = client.post(
            "/api/admin/vector-bucket",
            json={"bucket_name": "new-bucket"}
        )

        assert response.status_code == 200
