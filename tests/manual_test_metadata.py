#!/usr/bin/env python3
"""
Interactive test script for metadata functionality in S3 Vector API.
Tests various metadata scenarios including insertion, querying with filters, and edge cases.

Usage:
    1. Start the API server: uvicorn src.main:app --reload
    2. Run this script: python tests/test_metadata_requests.py
"""

import requests
import json
from typing import List, Dict, Any

# Configuration
BASE_URL = "http://localhost:8000/api"
VECTOR_BUCKET = "wbm-prod-vectors"
INDEX_NAME = "faces_512_cosine"


def generate_test_vector(dimension: int = 512) -> List[float]:
    """Generate a test vector of specified dimension."""
    return [0.1] * dimension


def print_response(title: str, response: requests.Response):
    """Pretty print API response."""
    print(f"\n{'='*60}")
    print(f"{title}")
    print(f"{'='*60}")
    print(f"Status Code: {response.status_code}")
    try:
        print(f"Response:\n{json.dumps(response.json(), indent=2)}")
    except:
        print(f"Raw Response: {response.text}")
    print()


def test_insert_with_metadata():
    """Test 1: Insert vectors with various metadata."""
    print("\n🔵 TEST 1: Insert Vectors with Metadata")
    print("-" * 60)

    test_cases = [
        {
            "id": "img-landscape-001",
            "metadata": {
                "wbmType": "image",
                "orientation": "landscape",
                "istransparent": False,
                "liveyear": 2024,
                "category": "fashion",
                "tags": ["summer", "beach", "sunset"]
            }
        },
        {
            "id": "img-portrait-002",
            "metadata": {
                "wbmType": "image",
                "orientation": "portrait",
                "istransparent": False,
                "liveyear": 2024,
                "category": "lifestyle",
                "tags": ["people", "urban"]
            }
        },
        {
            "id": "img-square-003",
            "metadata": {
                "wbmType": "image",
                "orientation": "square",
                "istransparent": True,
                "liveyear": 2023,
                "category": "design",
                "tags": ["logo", "branding"]
            }
        },
        {
            "id": "video-landscape-004",
            "metadata": {
                "wbmType": "video",
                "orientation": "landscape",
                "istransparent": False,
                "liveyear": 2024,
                "category": "nature",
                "duration": 30,
                "resolution": "4K"
            }
        },
        {
            "id": "template-square-005",
            "metadata": {
                "wbmType": "template",
                "orientation": "square",
                "istransparent": True,
                "liveyear": 2024,
                "category": "social-media",
                "format": "Instagram Post"
            }
        }
    ]

    for test_case in test_cases:
        payload = {
            "operation": "insert",
            "vector_bucket_name": VECTOR_BUCKET,
            "index_name": INDEX_NAME,
            "id": test_case["id"],
            "vector": generate_test_vector(),
            "metadata": test_case["metadata"]
        }

        response = requests.post(f"{BASE_URL}/vectors", json=payload)
        print_response(f"Insert: {test_case['id']}", response)


def test_insert_without_metadata():
    """Test 2: Insert vector without metadata."""
    print("\n🔵 TEST 2: Insert Vector WITHOUT Metadata")
    print("-" * 60)

    payload = {
        "operation": "insert",
        "vector_bucket_name": VECTOR_BUCKET,
        "index_name": INDEX_NAME,
        "id": "no-metadata-006",
        "vector": generate_test_vector()
    }

    response = requests.post(f"{BASE_URL}/vectors", json=payload)
    print_response("Insert without metadata", response)


def test_query_with_single_helper_filter():
    """Test 3: Query with single helper filter."""
    print("\n🔵 TEST 3: Query with Single Helper Filters")
    print("-" * 60)

    test_cases = [
        {"wbmType": "image", "description": "Filter by wbmType=image"},
        {"orientation": "landscape", "description": "Filter by orientation=landscape"},
        {"istransparent": True, "description": "Filter by istransparent=True"},
        {"liveyear": 2024, "description": "Filter by liveyear=2024"},
    ]

    for test_case in test_cases:
        payload = {
            "operation": "query",
            "vector_bucket_name": VECTOR_BUCKET,
            "index_name": INDEX_NAME,
            "vector": generate_test_vector(),
            "top_k": 5,
            **{k: v for k, v in test_case.items() if k != "description"}
        }

        response = requests.post(f"{BASE_URL}/vectors", json=payload)
        print_response(test_case["description"], response)


def test_query_with_combined_helper_filters():
    """Test 4: Query with multiple helper filters combined."""
    print("\n🔵 TEST 4: Query with Combined Helper Filters")
    print("-" * 60)

    test_cases = [
        {
            "wbmType": "image",
            "orientation": "landscape",
            "description": "Images + Landscape"
        },
        {
            "wbmType": "image",
            "orientation": "landscape",
            "liveyear": 2024,
            "description": "Images + Landscape + 2024"
        },
        {
            "wbmType": "image",
            "orientation": "square",
            "istransparent": True,
            "liveyear": 2024,
            "description": "Images + Square + Transparent + 2024"
        }
    ]

    for test_case in test_cases:
        payload = {
            "operation": "query",
            "vector_bucket_name": VECTOR_BUCKET,
            "index_name": INDEX_NAME,
            "vector": generate_test_vector(),
            "top_k": 5,
            **{k: v for k, v in test_case.items() if k != "description"}
        }

        response = requests.post(f"{BASE_URL}/vectors", json=payload)
        print_response(test_case["description"], response)


def test_query_with_raw_filter():
    """Test 5: Query with raw metadata filter."""
    print("\n🔵 TEST 5: Query with Raw Metadata Filter")
    print("-" * 60)

    test_cases = [
        {
            "filter": {"category": {"$eq": "fashion"}},
            "description": "Raw filter: category=fashion"
        },
        {
            "filter": {
                "$and": [
                    {"category": {"$eq": "fashion"}},
                    {"liveyear": {"$eq": 2024}}
                ]
            },
            "description": "Raw filter: category=fashion AND liveyear=2024"
        },
        {
            "filter": {
                "$or": [
                    {"category": {"$eq": "fashion"}},
                    {"category": {"$eq": "lifestyle"}}
                ]
            },
            "description": "Raw filter: category IN (fashion, lifestyle)"
        }
    ]

    for test_case in test_cases:
        payload = {
            "operation": "query",
            "vector_bucket_name": VECTOR_BUCKET,
            "index_name": INDEX_NAME,
            "vector": generate_test_vector(),
            "top_k": 5,
            "filter": test_case["filter"]
        }

        response = requests.post(f"{BASE_URL}/vectors", json=payload)
        print_response(test_case["description"], response)


def test_query_with_mixed_filters():
    """Test 6: Query with both raw filter and helper filters."""
    print("\n🔵 TEST 6: Query with Mixed Filters (Raw + Helpers)")
    print("-" * 60)

    payload = {
        "operation": "query",
        "vector_bucket_name": VECTOR_BUCKET,
        "index_name": INDEX_NAME,
        "vector": generate_test_vector(),
        "top_k": 5,
        "filter": {"category": {"$eq": "fashion"}},
        "wbmType": "image",
        "orientation": "landscape",
        "liveyear": 2024
    }

    response = requests.post(f"{BASE_URL}/vectors", json=payload)
    print_response("Mixed: Raw filter + Helper filters", response)


def test_query_without_filters():
    """Test 7: Query without any filters (baseline)."""
    print("\n🔵 TEST 7: Query WITHOUT Filters (Baseline)")
    print("-" * 60)

    payload = {
        "operation": "query",
        "vector_bucket_name": VECTOR_BUCKET,
        "index_name": INDEX_NAME,
        "vector": generate_test_vector(),
        "top_k": 10
    }

    response = requests.post(f"{BASE_URL}/vectors", json=payload)
    print_response("Query without filters", response)


def test_query_return_metadata_flag():
    """Test 8: Query with return_metadata flag variations."""
    print("\n🔵 TEST 8: Query with return_metadata Flag")
    print("-" * 60)

    # Test with return_metadata=True
    payload_with_meta = {
        "operation": "query",
        "vector_bucket_name": VECTOR_BUCKET,
        "index_name": INDEX_NAME,
        "vector": generate_test_vector(),
        "top_k": 3,
        "return_metadata": True,
        "return_distance": True
    }

    response = requests.post(f"{BASE_URL}/vectors", json=payload_with_meta)
    print_response("return_metadata=True (should include metadata)", response)

    # Test with return_metadata=False
    payload_without_meta = {
        "operation": "query",
        "vector_bucket_name": VECTOR_BUCKET,
        "index_name": INDEX_NAME,
        "vector": generate_test_vector(),
        "top_k": 3,
        "return_metadata": False,
        "return_distance": True
    }

    response = requests.post(f"{BASE_URL}/vectors", json=payload_without_meta)
    print_response("return_metadata=False (should NOT include metadata)", response)


def test_edge_cases():
    """Test 9: Edge cases with special metadata."""
    print("\n🔵 TEST 9: Edge Cases with Special Metadata")
    print("-" * 60)

    # Test with unicode and special characters
    payload_unicode = {
        "operation": "insert",
        "vector_bucket_name": VECTOR_BUCKET,
        "index_name": INDEX_NAME,
        "id": "unicode-test-007",
        "vector": generate_test_vector(),
        "metadata": {
            "description": "Summer collection 2024 ☀️ 🌊",
            "tags": ["été", "verano", "夏"],
            "category": "test-unicode"
        }
    }

    response = requests.post(f"{BASE_URL}/vectors", json=payload_unicode)
    print_response("Insert with Unicode metadata", response)

    # Test with nested metadata
    payload_nested = {
        "operation": "insert",
        "vector_bucket_name": VECTOR_BUCKET,
        "index_name": INDEX_NAME,
        "id": "nested-test-008",
        "vector": generate_test_vector(),
        "metadata": {
            "product": {
                "id": "P123",
                "name": "Summer Dress"
            },
            "dimensions": {
                "width": 1920,
                "height": 1080
            },
            "tags": ["fashion", "summer"],
            "score": 0.95,
            "active": True
        }
    }

    response = requests.post(f"{BASE_URL}/vectors", json=payload_nested)
    print_response("Insert with Nested metadata", response)


def test_delete_test_vectors():
    """Test 10: Clean up test vectors."""
    print("\n🔵 TEST 10: Delete Test Vectors (Cleanup)")
    print("-" * 60)

    test_ids = [
        "img-landscape-001",
        "img-portrait-002",
        "img-square-003",
        "video-landscape-004",
        "template-square-005",
        "no-metadata-006",
        "unicode-test-007",
        "nested-test-008"
    ]

    payload = {
        "operation": "delete",
        "vector_bucket_name": VECTOR_BUCKET,
        "index_name": INDEX_NAME,
        "delete_ids": test_ids
    }

    response = requests.post(f"{BASE_URL}/vectors", json=payload)
    print_response("Delete test vectors", response)


def run_all_tests():
    """Run all metadata tests in sequence."""
    print("\n" + "="*60)
    print("🚀 S3 Vector API - Metadata Functionality Tests")
    print("="*60)

    try:
        # Test server connectivity
        response = requests.get(f"{BASE_URL.replace('/api', '')}/health")
        if response.status_code != 200:
            print("❌ API server is not responding. Please start the server first.")
            return
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API server at http://localhost:8000")
        print("   Please start the server: uvicorn src.main:app --reload")
        return

    print("✅ Connected to API server\n")

    # Run all test functions
    try:
        test_insert_with_metadata()
        test_insert_without_metadata()
        test_query_with_single_helper_filter()
        test_query_with_combined_helper_filters()
        test_query_with_raw_filter()
        test_query_with_mixed_filters()
        test_query_without_filters()
        test_query_return_metadata_flag()
        test_edge_cases()

        # Uncomment to clean up test data
        # test_delete_test_vectors()

        print("\n" + "="*60)
        print("✅ All metadata tests completed!")
        print("="*60)

    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_tests()
