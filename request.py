#!/usr/bin/env python3
"""
Interactive Test Script for S3 Vector API

This script demonstrates how to:
1. Create vector buckets and indexes (admin operations)
2. Insert vectors with metadata into specific indexes
3. Query vectors with various metadata filtering options

Prerequisites:
    - Start the FastAPI server: uvicorn src.main:app --reload
    - Set ADMIN_TOKEN environment variable if admin endpoints are protected

Usage:
    python request.py
"""

import requests
import json
import random
from typing import List, Dict, Any

# =============================================================================
# CONFIGURATION
# =============================================================================
BASE_URL = "http://localhost:8000"
ADMIN_TOKEN = "your-admin-token"  # Set this to your actual admin token if configured

# Bucket and Index Names
BUCKET_NAME = "wbm-prod-vectors"
INDEX_FACES = "faces_512_cosine"
INDEX_PRODUCTS = "products_1024_cosine"


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def generate_random_vector(dimension: int) -> List[float]:
    """Generate a random normalized vector."""
    vector = [random.uniform(-1, 1) for _ in range(dimension)]
    # Normalize for cosine similarity
    magnitude = sum(x**2 for x in vector) ** 0.5
    return [x / magnitude for x in vector]


def print_response(response: requests.Response, test_name: str):
    """Pretty print API response."""
    print(f"\n{'='*70}")
    print(f"TEST: {test_name}")
    print(f"{'='*70}")
    print(f"Status Code: {response.status_code}")
    try:
        print(f"Response:\n{json.dumps(response.json(), indent=2)}")
    except:
        print(f"Response Text: {response.text}")
    print(f"{'='*70}\n")


# =============================================================================
# STEP 1: CREATE VECTOR BUCKET (ADMIN OPERATION)
# =============================================================================

def step1_create_vector_bucket():
    """
    STEP 1: Create a vector bucket (container for indexes)

    A vector bucket is like a database that can contain multiple indexes.
    Each bucket can have its own encryption settings.
    """
    print("\n" + "🔵 STEP 1: CREATE VECTOR BUCKET" + "\n" + "="*70)

    url = f"{BASE_URL}/api/admin/vector-bucket"
    headers = {
        "Content-Type": "application/json",
        "X-Admin-Token": ADMIN_TOKEN
    }
    payload = {
        "bucket_name": BUCKET_NAME
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Create Vector Bucket")

    print("📝 Note: If bucket already exists, you'll get a success message.")
    return response


def step1b_create_bucket_with_encryption():
    """
    STEP 1B (Optional): Create a vector bucket with KMS encryption
    """
    url = f"{BASE_URL}/api/admin/vector-bucket"
    headers = {
        "Content-Type": "application/json",
        "X-Admin-Token": ADMIN_TOKEN
    }
    payload = {
        "bucket_name": f"{BUCKET_NAME}-encrypted",
        "kms_key_arn": "arn:aws:kms:eu-west-1:123456789012:key/12345678-1234-1234-1234-123456789012"
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Create Encrypted Vector Bucket")
    return response


# =============================================================================
# STEP 2: CREATE INDEXES (ADMIN OPERATION)
# =============================================================================

def step2_create_index_faces():
    """
    STEP 2: Create an index within the bucket

    An index stores vectors of a specific dimension and distance metric.
    This example creates a 512-dimensional index using cosine similarity.

    Parameters:
    - dimension: Vector size (e.g., 512 for face embeddings)
    - distance_metric: "cosine" or "euclidean"
    - non_filterable_metadata_keys: Keys that shouldn't be indexed for filtering
    """
    print("\n" + "🔵 STEP 2A: CREATE INDEX FOR FACES (512-dim)" + "\n" + "="*70)

    url = f"{BASE_URL}/api/admin/vector-index"
    headers = {
        "Content-Type": "application/json",
        "X-Admin-Token": ADMIN_TOKEN
    }
    payload = {
        "bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "dimension": 512,
        "distance_metric": "cosine"
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Create Faces Index (512-dim cosine)")
    return response


def step2b_create_index_products():
    """
    STEP 2B: Create another index for products (1024-dim)

    Multiple indexes can exist in the same bucket with different dimensions.
    """
    print("\n" + "🔵 STEP 2B: CREATE INDEX FOR PRODUCTS (1024-dim)" + "\n" + "="*70)

    url = f"{BASE_URL}/api/admin/vector-index"
    headers = {
        "Content-Type": "application/json",
        "X-Admin-Token": ADMIN_TOKEN
    }
    payload = {
        "bucket_name": BUCKET_NAME,
        "index_name": INDEX_PRODUCTS,
        "dimension": 1024,
        "distance_metric": "cosine",
        # Optional: Specify metadata keys that should NOT be filterable
        # (use this for large text fields to save index space)
        "non_filterable_metadata_keys": ["description", "long_text"]
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Create Products Index (1024-dim cosine)")
    return response


# =============================================================================
# STEP 3: INSERT VECTORS WITH METADATA
# =============================================================================

def step3_insert_vectors_with_metadata():
    """
    STEP 3: Insert vectors with metadata into a specific index

    Metadata can include any JSON-serializable data:
    - Strings, numbers, booleans
    - Arrays, nested objects
    - Special helper fields: wbmType, orientation, istransparent, liveyear
    """
    print("\n" + "🔵 STEP 3: INSERT VECTORS WITH METADATA" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    # Example vectors with rich metadata
    vectors_to_insert = [
        {
            "id": "img-landscape-001",
            "vector": generate_random_vector(512),
            "metadata": {
                # Helper fields (can be used for quick filtering)
                "wbmType": "image",
                "orientation": "landscape",
                "istransparent": False,
                "liveyear": 2024,

                # Custom fields
                "category": "fashion",
                "tags": ["summer", "beach", "sunset"],
                "rating": 4.5,
                "product_id": "P12345"
            }
        },
        {
            "id": "img-portrait-002",
            "vector": generate_random_vector(512),
            "metadata": {
                "wbmType": "image",
                "orientation": "portrait",
                "istransparent": False,
                "liveyear": 2024,
                "category": "lifestyle",
                "tags": ["people", "urban"],
                "rating": 4.8,
                "product_id": "P12346"
            }
        },
        {
            "id": "img-square-003",
            "vector": generate_random_vector(512),
            "metadata": {
                "wbmType": "image",
                "orientation": "square",
                "istransparent": True,
                "liveyear": 2023,
                "category": "design",
                "tags": ["logo", "branding"],
                "rating": 4.0,
                "product_id": "P12347"
            }
        },
        {
            "id": "video-landscape-004",
            "vector": generate_random_vector(512),
            "metadata": {
                "wbmType": "video",
                "orientation": "landscape",
                "istransparent": False,
                "liveyear": 2024,
                "category": "nature",
                "duration": 30,
                "resolution": "4K",
                "product_id": "P12348"
            }
        },
        {
            "id": "template-005",
            "vector": generate_random_vector(512),
            "metadata": {
                "wbmType": "template",
                "orientation": "square",
                "istransparent": True,
                "liveyear": 2024,
                "category": "social-media",
                "format": "Instagram Post",
                "product_id": "P12349"
            }
        }
    ]

    for vec_data in vectors_to_insert:
        payload = {
            "operation": "insert",
            "vector_bucket_name": BUCKET_NAME,
            "index_name": INDEX_FACES,
            "id": vec_data["id"],
            "vector": vec_data["vector"],
            "metadata": vec_data["metadata"]
        }

        response = requests.post(url, headers=headers, json=payload)
        print_response(response, f"Insert: {vec_data['id']}")

    print("\n✅ Inserted 5 vectors with rich metadata into the index!")


def step3b_insert_without_metadata():
    """
    STEP 3B: Insert a vector WITHOUT metadata (optional)
    """
    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "insert",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "id": "no-metadata-006",
        "vector": generate_random_vector(512)
        # No metadata field - this is optional
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Insert Vector WITHOUT Metadata")


# =============================================================================
# STEP 4: QUERY WITHOUT FILTERS (BASELINE)
# =============================================================================

def step4_query_without_filters():
    """
    STEP 4: Query vectors WITHOUT any filters

    This returns the top-K nearest neighbors based on vector similarity alone.
    """
    print("\n" + "🔵 STEP 4: QUERY WITHOUT FILTERS (BASELINE)" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "vector": generate_random_vector(512),
        "top_k": 10,
        "return_metadata": True,
        "return_distance": True
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Query WITHOUT Filters - Top 10 Matches")

    print("📝 Note: Results are sorted by vector similarity (lowest distance = most similar)")


# =============================================================================
# STEP 5: QUERY WITH HELPER FIELD FILTERS
# =============================================================================

def step5a_query_with_single_helper_filter():
    """
    STEP 5A: Query with a single helper field filter

    Helper fields are convenience filters for common use cases:
    - wbmType: Filter by content type (image, video, template)
    - orientation: Filter by orientation (landscape, portrait, square)
    - istransparent: Filter by transparency (true/false)
    - liveyear: Filter by year (integer)
    """
    print("\n" + "🔵 STEP 5A: QUERY WITH SINGLE HELPER FILTER" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    # Example 1: Filter by wbmType
    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "vector": generate_random_vector(512),
        "top_k": 5,
        "wbmType": "image",  # Only return images
        "return_metadata": True,
        "return_distance": True
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Query: wbmType=image")


def step5b_query_with_multiple_helper_filters():
    """
    STEP 5B: Query with multiple helper filters (AND logic)

    Multiple helper filters are automatically combined with AND logic.
    """
    print("\n" + "🔵 STEP 5B: QUERY WITH MULTIPLE HELPER FILTERS" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    # Example: Filter by type AND orientation AND year
    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "vector": generate_random_vector(512),
        "top_k": 5,
        "wbmType": "image",
        "orientation": "landscape",
        "liveyear": 2024,
        "return_metadata": True,
        "return_distance": True
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Query: wbmType=image AND orientation=landscape AND liveyear=2024")

    print("📝 Note: All helper filters are combined with AND logic")


def step5c_query_with_transparency_filter():
    """
    STEP 5C: Query with boolean helper filter
    """
    print("\n" + "🔵 STEP 5C: QUERY WITH BOOLEAN FILTER" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "vector": generate_random_vector(512),
        "top_k": 5,
        "istransparent": True,  # Only transparent images
        "return_metadata": True,
        "return_distance": True
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Query: istransparent=True")


# =============================================================================
# STEP 6: QUERY WITH RAW METADATA FILTERS
# =============================================================================

def step6a_query_with_simple_raw_filter():
    """
    STEP 6A: Query with raw metadata filter (simple equality)

    Raw filters use S3 Vectors filter syntax for custom metadata fields.
    Format: {"field": {"$operator": value}}
    """
    print("\n" + "🔵 STEP 6A: QUERY WITH SIMPLE RAW FILTER" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "vector": generate_random_vector(512),
        "top_k": 5,
        "filter": {
            "category": {"$eq": "fashion"}  # Filter by custom metadata
        },
        "return_metadata": True,
        "return_distance": True
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Query: category='fashion' (raw filter)")


def step6b_query_with_range_filter():
    """
    STEP 6B: Query with range filter

    Use $gte (>=) and $lte (<=) for range queries.
    """
    print("\n" + "🔵 STEP 6B: QUERY WITH RANGE FILTER" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "vector": generate_random_vector(512),
        "top_k": 5,
        "filter": {
            "$and": [
                {"rating": {"$gte": 4.0}},  # Rating >= 4.0
                {"rating": {"$lte": 5.0}}   # Rating <= 5.0
            ]
        },
        "return_metadata": True,
        "return_distance": True
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Query: rating between 4.0 and 5.0")


def step6c_query_with_or_filter():
    """
    STEP 6C: Query with OR logic

    Use $or to match any of multiple conditions.
    """
    print("\n" + "🔵 STEP 6C: QUERY WITH OR LOGIC" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "vector": generate_random_vector(512),
        "top_k": 5,
        "filter": {
            "$or": [
                {"category": {"$eq": "fashion"}},
                {"category": {"$eq": "lifestyle"}}
            ]
        },
        "return_metadata": True,
        "return_distance": True
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Query: category IN ('fashion', 'lifestyle')")


def step6d_query_with_complex_filter():
    """
    STEP 6D: Query with complex nested filter

    Combine $and, $or, and comparison operators for advanced filtering.
    """
    print("\n" + "🔵 STEP 6D: QUERY WITH COMPLEX NESTED FILTER" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "vector": generate_random_vector(512),
        "top_k": 5,
        "filter": {
            "$and": [
                {
                    "$or": [
                        {"category": {"$eq": "fashion"}},
                        {"category": {"$eq": "lifestyle"}}
                    ]
                },
                {"rating": {"$gte": 4.5}},
                {"liveyear": {"$eq": 2024}}
            ]
        },
        "return_metadata": True,
        "return_distance": True
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Query: (category='fashion' OR 'lifestyle') AND rating>=4.5 AND liveyear=2024")


# =============================================================================
# STEP 7: QUERY WITH MIXED FILTERS (HELPER + RAW)
# =============================================================================

def step7_query_with_mixed_filters():
    """
    STEP 7: Query with both helper fields AND raw filters

    Helper filters and raw filters are automatically combined with AND logic.
    This is the most powerful filtering option!
    """
    print("\n" + "🔵 STEP 7: QUERY WITH MIXED FILTERS (HELPER + RAW)" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "vector": generate_random_vector(512),
        "top_k": 5,

        # Helper filters
        "wbmType": "image",
        "orientation": "landscape",
        "liveyear": 2024,

        # Raw filter (combined with helpers using AND)
        "filter": {
            "$and": [
                {"category": {"$eq": "fashion"}},
                {"rating": {"$gte": 4.0}}
            ]
        },

        "return_metadata": True,
        "return_distance": True
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Mixed: wbmType=image AND orientation=landscape AND liveyear=2024 AND category=fashion AND rating>=4.0")

    print("📝 Note: This combines 3 helper filters + 2 raw filters = 5 total conditions (all AND-ed)")


# =============================================================================
# STEP 8: DELETE VECTORS
# =============================================================================

def step8_delete_vectors():
    """
    STEP 8: Delete vectors (cleanup)

    Can delete single or multiple vectors by ID.
    """
    print("\n" + "🔵 STEP 8: DELETE VECTORS (CLEANUP)" + "\n" + "="*70)

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    # Delete multiple vectors at once
    payload = {
        "operation": "delete",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_FACES,
        "delete_ids": [
            "img-landscape-001",
            "img-portrait-002",
            "img-square-003",
            "video-landscape-004",
            "template-005",
            "no-metadata-006"
        ]
    }

    response = requests.post(url, headers=headers, json=payload)
    print_response(response, "Delete Test Vectors (Cleanup)")


# =============================================================================
# MAIN MENU
# =============================================================================

def print_menu():
    """Display interactive menu."""
    print("\n" + "="*70)
    print("S3 VECTOR API - INTERACTIVE TEST MENU")
    print("="*70)
    print(f"Base URL: {BASE_URL}")
    print(f"Bucket: {BUCKET_NAME}")
    print(f"Indexes: {INDEX_FACES}, {INDEX_PRODUCTS}")
    print("="*70)
    print("\nADMIN OPERATIONS (requires ADMIN_TOKEN):")
    print("  1  - Step 1: Create Vector Bucket")
    print("  1b - Step 1B: Create Encrypted Vector Bucket")
    print("  2  - Step 2A: Create Index (Faces, 512-dim)")
    print("  2b - Step 2B: Create Index (Products, 1024-dim)")
    print("\nINSERT OPERATIONS:")
    print("  3  - Step 3: Insert Vectors WITH Metadata")
    print("  3b - Step 3B: Insert Vector WITHOUT Metadata")
    print("\nQUERY OPERATIONS:")
    print("  4  - Step 4: Query WITHOUT Filters (baseline)")
    print("  5a - Step 5A: Query with Single Helper Filter")
    print("  5b - Step 5B: Query with Multiple Helper Filters")
    print("  5c - Step 5C: Query with Boolean Filter (istransparent)")
    print("  6a - Step 6A: Query with Simple Raw Filter")
    print("  6b - Step 6B: Query with Range Filter")
    print("  6c - Step 6C: Query with OR Logic")
    print("  6d - Step 6D: Query with Complex Nested Filter")
    print("  7  - Step 7: Query with Mixed Filters (Helper + Raw)")
    print("\nCLEANUP:")
    print("  8  - Step 8: Delete Test Vectors")
    print("\nQUICK OPTIONS:")
    print("  all   - Run all steps (1 -> 8)")
    print("  admin - Run admin steps (1, 2)")
    print("  demo  - Run demo (3 -> 7, skip cleanup)")
    print("  q     - Quit")
    print("="*70)


def main():
    """Main interactive loop."""
    # Check server connection
    try:
        response = requests.get(f"{BASE_URL}/docs")
        if response.status_code != 200:
            print("\n⚠️  WARNING: Server may not be running properly")
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to server!")
        print("Start the server with: uvicorn src.main:app --reload")
        return

    print("\n✅ Connected to S3 Vector API server")

    while True:
        print_menu()
        choice = input("\nEnter choice: ").strip().lower()

        if choice == "q":
            print("\nExiting... Goodbye!")
            break
        elif choice == "1":
            step1_create_vector_bucket()
        elif choice == "1b":
            step1b_create_bucket_with_encryption()
        elif choice == "2":
            step2_create_index_faces()
        elif choice == "2b":
            step2b_create_index_products()
        elif choice == "3":
            step3_insert_vectors_with_metadata()
        elif choice == "3b":
            step3b_insert_without_metadata()
        elif choice == "4":
            step4_query_without_filters()
        elif choice == "5a":
            step5a_query_with_single_helper_filter()
        elif choice == "5b":
            step5b_query_with_multiple_helper_filters()
        elif choice == "5c":
            step5c_query_with_transparency_filter()
        elif choice == "6a":
            step6a_query_with_simple_raw_filter()
        elif choice == "6b":
            step6b_query_with_range_filter()
        elif choice == "6c":
            step6c_query_with_or_filter()
        elif choice == "6d":
            step6d_query_with_complex_filter()
        elif choice == "7":
            step7_query_with_mixed_filters()
        elif choice == "8":
            step8_delete_vectors()
        elif choice == "all":
            step1_create_vector_bucket()
            step2_create_index_faces()
            step3_insert_vectors_with_metadata()
            step4_query_without_filters()
            step5a_query_with_single_helper_filter()
            step5b_query_with_multiple_helper_filters()
            step6a_query_with_simple_raw_filter()
            step7_query_with_mixed_filters()
            step8_delete_vectors()
        elif choice == "admin":
            step1_create_vector_bucket()
            step2_create_index_faces()
            step2b_create_index_products()
        elif choice == "demo":
            step3_insert_vectors_with_metadata()
            step4_query_without_filters()
            step5a_query_with_single_helper_filter()
            step5b_query_with_multiple_helper_filters()
            step6a_query_with_simple_raw_filter()
            step7_query_with_mixed_filters()
        else:
            print(f"\n❌ Invalid choice: {choice}")

        input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()
