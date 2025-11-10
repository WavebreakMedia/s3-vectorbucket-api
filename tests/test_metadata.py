"""Comprehensive tests for metadata handling in vector operations."""

import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException

from src.service import (
    handle_insert,
    handle_query,
    _build_query_filter,
)
from src.schemas import VectorOperationRequest


class TestMetadataInsertion:
    """Test metadata handling during vector insertion."""

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_insert_with_metadata(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test inserting vector with metadata."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_settings.enforce_dimension = False
        mock_get_client.return_value = mock_s3vectors_client

        metadata = {
            "wbmType": "image",
            "orientation": "landscape",
            "istransparent": False,
            "liveyear": 2024,
            "category": "fashion",
            "tags": ["summer", "beach"]
        }

        req = VectorOperationRequest(
            operation="insert",
            id="test-id-001",
            vector=[0.1, 0.2, 0.3],
            metadata=metadata
        )

        response = handle_insert(req)

        assert response.success is True
        assert response.operation == "insert"

        # Verify metadata was passed to put_vectors
        call_args = mock_s3vectors_client.put_vectors.call_args[1]
        assert "vectors" in call_args
        assert len(call_args["vectors"]) == 1
        assert call_args["vectors"][0]["metadata"] == metadata

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_insert_without_metadata(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test inserting vector without metadata (empty dict should be used)."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_settings.enforce_dimension = False
        mock_get_client.return_value = mock_s3vectors_client

        req = VectorOperationRequest(
            operation="insert",
            id="test-id-002",
            vector=[0.1, 0.2, 0.3]
        )

        response = handle_insert(req)

        assert response.success is True

        # Verify empty metadata dict was passed
        call_args = mock_s3vectors_client.put_vectors.call_args[1]
        assert call_args["vectors"][0]["metadata"] == {}

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_insert_with_complex_metadata(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test inserting vector with complex nested metadata."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_settings.enforce_dimension = False
        mock_get_client.return_value = mock_s3vectors_client

        metadata = {
            "product": {
                "id": "P123",
                "name": "Summer Dress"
            },
            "dimensions": {
                "width": 1920,
                "height": 1080
            },
            "tags": ["fashion", "summer", "trending"],
            "score": 0.95,
            "active": True
        }

        req = VectorOperationRequest(
            operation="insert",
            id="test-id-003",
            vector=[0.1, 0.2, 0.3],
            metadata=metadata
        )

        response = handle_insert(req)

        assert response.success is True
        call_args = mock_s3vectors_client.put_vectors.call_args[1]
        assert call_args["vectors"][0]["metadata"] == metadata


class TestQueryFilterBuilding:
    """Test the _build_query_filter function that builds metadata filters."""

    def test_build_query_filter_no_filters(self):
        """Test building filter with no conditions."""
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3]
        )

        result = _build_query_filter(req)
        assert result is None

    def test_build_query_filter_single_helper_field(self):
        """Test building filter with single helper field."""
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            wbmType="image"
        )

        result = _build_query_filter(req)
        assert result == {"wbmType": {"$eq": "image"}}

    def test_build_query_filter_multiple_helper_fields(self):
        """Test building filter with multiple helper fields (AND-ed)."""
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            wbmType="image",
            orientation="landscape",
            istransparent=False,
            liveyear=2024
        )

        result = _build_query_filter(req)
        assert "$and" in result
        assert len(result["$and"]) == 4
        assert {"wbmType": {"$eq": "image"}} in result["$and"]
        assert {"orientation": {"$eq": "landscape"}} in result["$and"]
        assert {"istransparent": {"$eq": False}} in result["$and"]
        assert {"liveyear": {"$eq": 2024}} in result["$and"]

    def test_build_query_filter_raw_filter_only(self):
        """Test building filter with only raw filter."""
        raw_filter = {
            "category": {"$eq": "fashion"},
            "$and": [
                {"price": {"$gte": 10}},
                {"price": {"$lte": 100}}
            ]
        }

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            filter=raw_filter
        )

        result = _build_query_filter(req)
        assert result == raw_filter

    def test_build_query_filter_raw_and_helpers_combined(self):
        """Test combining raw filter with helper fields."""
        raw_filter = {"category": {"$eq": "fashion"}}

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            filter=raw_filter,
            wbmType="image",
            orientation="portrait"
        )

        result = _build_query_filter(req)
        assert "$and" in result
        assert len(result["$and"]) == 3
        assert raw_filter in result["$and"]
        assert {"wbmType": {"$eq": "image"}} in result["$and"]
        assert {"orientation": {"$eq": "portrait"}} in result["$and"]

    def test_build_query_filter_boolean_false(self):
        """Test that boolean False value is correctly handled."""
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            istransparent=False
        )

        result = _build_query_filter(req)
        assert result == {"istransparent": {"$eq": False}}

    def test_build_query_filter_boolean_true(self):
        """Test that boolean True value is correctly handled."""
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            istransparent=True
        )

        result = _build_query_filter(req)
        assert result == {"istransparent": {"$eq": True}}

    def test_build_query_filter_year_integer(self):
        """Test that integer year value is correctly handled."""
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            liveyear=2024
        )

        result = _build_query_filter(req)
        assert result == {"liveyear": {"$eq": 2024}}


class TestQueryWithMetadataFilter:
    """Test query operations with various metadata filters."""

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_with_wbmtype_filter(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test query filtered by wbmType."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client

        mock_s3vectors_client.query_vectors.return_value = {
            "vectors": [
                {
                    "key": "img-001",
                    "distance": 0.15,
                    "metadata": {"wbmType": "image", "category": "fashion"}
                }
            ]
        }

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            top_k=10,
            wbmType="image"
        )

        response = handle_query(req)

        assert response.success is True
        assert len(response.results) == 1

        # Verify filter was passed to query_vectors
        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        assert "filter" in call_args
        assert call_args["filter"] == {"wbmType": {"$eq": "image"}}

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_with_orientation_filter(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test query filtered by orientation."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.query_vectors.return_value = {"vectors": []}

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            orientation="landscape"
        )

        response = handle_query(req)

        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        assert call_args["filter"] == {"orientation": {"$eq": "landscape"}}

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_with_transparency_filter(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test query filtered by transparency."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.query_vectors.return_value = {"vectors": []}

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            istransparent=True
        )

        response = handle_query(req)

        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        assert call_args["filter"] == {"istransparent": {"$eq": True}}

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_with_liveyear_filter(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test query filtered by liveyear."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.query_vectors.return_value = {"vectors": []}

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            liveyear=2024
        )

        response = handle_query(req)

        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        assert call_args["filter"] == {"liveyear": {"$eq": 2024}}

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_with_combined_helper_filters(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test query with multiple helper filters combined."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client

        mock_s3vectors_client.query_vectors.return_value = {
            "vectors": [
                {
                    "key": "img-landscape-2024",
                    "distance": 0.08,
                    "metadata": {
                        "wbmType": "image",
                        "orientation": "landscape",
                        "istransparent": False,
                        "liveyear": 2024
                    }
                }
            ]
        }

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            wbmType="image",
            orientation="landscape",
            istransparent=False,
            liveyear=2024
        )

        response = handle_query(req)

        assert response.success is True

        # Verify all filters were combined with $and
        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        assert "filter" in call_args
        assert "$and" in call_args["filter"]
        assert len(call_args["filter"]["$and"]) == 4

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_with_raw_and_helper_filters(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test query with both raw filter and helper filters."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.query_vectors.return_value = {"vectors": []}

        raw_filter = {
            "price": {"$gte": 50},
            "rating": {"$gte": 4.5}
        }

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            filter=raw_filter,
            wbmType="image",
            orientation="square"
        )

        response = handle_query(req)

        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        filter_result = call_args["filter"]

        # Should combine raw filter + 2 helper filters = 3 conditions
        assert "$and" in filter_result
        assert len(filter_result["$and"]) == 3
        assert raw_filter in filter_result["$and"]
        assert {"wbmType": {"$eq": "image"}} in filter_result["$and"]
        assert {"orientation": {"$eq": "square"}} in filter_result["$and"]

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_without_metadata_filter(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test query without any metadata filters."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.query_vectors.return_value = {"vectors": []}

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            top_k=20
        )

        response = handle_query(req)

        # No filter should be passed
        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        assert "filter" not in call_args

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_return_metadata_flag(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test that return_metadata flag is passed correctly."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.query_vectors.return_value = {"vectors": []}

        # Test with return_metadata=True (default)
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            return_metadata=True
        )

        handle_query(req)
        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        assert call_args["returnMetadata"] is True

        # Test with return_metadata=False
        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            return_metadata=False
        )

        handle_query(req)
        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        assert call_args["returnMetadata"] is False

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_result_includes_metadata(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test that query results include metadata from response."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client

        mock_s3vectors_client.query_vectors.return_value = {
            "vectors": [
                {
                    "key": "vec-001",
                    "distance": 0.05,
                    "metadata": {
                        "wbmType": "image",
                        "orientation": "landscape",
                        "category": "nature",
                        "tags": ["mountain", "sunset"]
                    }
                },
                {
                    "key": "vec-002",
                    "distance": 0.12,
                    "metadata": {
                        "wbmType": "video",
                        "duration": 30,
                        "resolution": "4K"
                    }
                }
            ]
        }

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            top_k=5
        )

        response = handle_query(req)

        assert response.success is True
        assert len(response.results) == 2

        # Check first result metadata
        assert response.results[0].key == "vec-001"
        assert response.results[0].distance == 0.05
        assert response.results[0].metadata["wbmType"] == "image"
        assert response.results[0].metadata["orientation"] == "landscape"

        # Check second result metadata
        assert response.results[1].key == "vec-002"
        assert response.results[1].distance == 0.12
        assert response.results[1].metadata["wbmType"] == "video"
        assert response.results[1].metadata["duration"] == 30


class TestMetadataEdgeCases:
    """Test edge cases and special scenarios for metadata handling."""

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_insert_metadata_with_special_characters(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test metadata with special characters and unicode."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_settings.enforce_dimension = False
        mock_get_client.return_value = mock_s3vectors_client

        metadata = {
            "description": "Summer collection 2024 ☀️ 🌊",
            "tags": ["été", "verano", "夏"],
            "unicode_key_🔑": "unicode_value_✨"
        }

        req = VectorOperationRequest(
            operation="insert",
            id="unicode-test",
            vector=[0.1, 0.2, 0.3],
            metadata=metadata
        )

        response = handle_insert(req)
        assert response.success is True

    @patch('src.service.get_s3vectors_client')
    @patch('src.service.settings')
    def test_query_with_complex_raw_filter(self, mock_settings, mock_get_client, mock_s3vectors_client):
        """Test query with complex nested raw filter."""
        mock_settings.vector_bucket_name = "test-bucket"
        mock_settings.index_name = "test-index"
        mock_get_client.return_value = mock_s3vectors_client
        mock_s3vectors_client.query_vectors.return_value = {"vectors": []}

        complex_filter = {
            "$and": [
                {
                    "$or": [
                        {"category": {"$eq": "fashion"}},
                        {"category": {"$eq": "lifestyle"}}
                    ]
                },
                {"price": {"$gte": 10, "$lte": 100}},
                {"rating": {"$gte": 4.0}}
            ]
        }

        req = VectorOperationRequest(
            operation="query",
            vector=[0.1, 0.2, 0.3],
            filter=complex_filter
        )

        response = handle_query(req)

        call_args = mock_s3vectors_client.query_vectors.call_args[1]
        assert call_args["filter"] == complex_filter

    def test_metadata_optional_in_schema(self):
        """Test that metadata is optional in VectorOperationRequest schema."""
        # Should not raise validation error
        req = VectorOperationRequest(
            operation="insert",
            id="test",
            vector=[0.1, 0.2]
        )
        assert req.metadata is None

        # Should accept metadata
        req_with_meta = VectorOperationRequest(
            operation="insert",
            id="test",
            vector=[0.1, 0.2],
            metadata={"key": "value"}
        )
        assert req_with_meta.metadata == {"key": "value"}
