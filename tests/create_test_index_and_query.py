#!/usr/bin/env python3
"""
Script to create a test S3 Vector bucket and index with sample data.

This script:
1. Creates a vector bucket called 'vectortest'
2. Creates an index called 'testing' (1024-dim, cosine)
3. Inserts 100 random test vectors with metadata
4. Waits 30 seconds for indexing
5. Performs 3 different query tests

Prerequisites:
    - Start the FastAPI server: uvicorn src.main:app --reload

Usage:
    python tests/create_test_index_and_query.py
"""

import requests
import json
import random
import time
from typing import List, Dict, Any

# =============================================================================
# CONFIGURATION
# =============================================================================
BASE_URL = "http://localhost:8000"

# Test Configuration
BUCKET_NAME = "vectortest"
INDEX_NAME = "testing"
VECTOR_DIMENSION = 1024
NUM_SAMPLES = 50000

# Metadata options
WBM_TYPES = ["image", "video"]
YEARS = list(range(2018, 2025))  # 2018-2024


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def generate_random_vector(dimension: int) -> List[float]:
    """Generate a random normalized vector."""
    vector = [random.uniform(-1, 1) for _ in range(dimension)]
    # Normalize for cosine similarity
    magnitude = sum(x**2 for x in vector) ** 0.5
    return [x / magnitude for x in vector]


def generate_random_metadata() -> Dict[str, Any]:
    """Generate random metadata for test vectors."""
    return {
        "wbmType": random.choice(WBM_TYPES),
        "liveyear": random.choice(YEARS),
        "istransparent": random.choice([True, False])
    }


def print_section(title: str, elapsed_time: float = None):
    """Print a section header with optional timing."""
    print("\n" + "="*70)
    if elapsed_time is not None:
        print(f"  {title} - ⏱️  {elapsed_time:.2f}s")
    else:
        print(f"  {title}")
    print("="*70)


def print_response(response: requests.Response, prefix: str = ""):
    """Print API response status."""
    status_icon = "✅" if response.status_code < 300 else "❌"
    print(f"{status_icon} {prefix} Status: {response.status_code}")
    if response.status_code >= 400:
        try:
            print(f"   Error: {response.json()}")
        except:
            print(f"   Error: {response.text}")


# =============================================================================
# STEP 1: CREATE VECTOR BUCKET
# =============================================================================

def create_bucket():
    """Create the test vector bucket."""
    start_time = time.time()
    print_section("STEP 1: Create Vector Bucket")
    print(f"Creating bucket: {BUCKET_NAME}")

    url = f"{BASE_URL}/api/admin/vector-bucket"
    headers = {
        "Content-Type": "application/json"
    }
    payload = {
        "bucket_name": BUCKET_NAME
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        print_response(response, "Create Bucket")

        elapsed = time.time() - start_time
        if response.status_code < 300:
            result = response.json()
            print(f"📝 {result.get('message', 'Success')}")
            print(f"⏱️  Time taken: {elapsed:.2f}s")
            return True, elapsed
        return False, elapsed
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"❌ Error creating bucket: {e}")
        return False, elapsed


# =============================================================================
# STEP 2: CREATE INDEX
# =============================================================================

def create_index():
    """Create the test index within the bucket."""
    start_time = time.time()
    print_section("STEP 2: Create Index")
    print(f"Creating index: {INDEX_NAME}")
    print(f"  - Dimension: {VECTOR_DIMENSION}")
    print(f"  - Metric: cosine")

    url = f"{BASE_URL}/api/admin/vector-index"
    headers = {
        "Content-Type": "application/json"
    }
    payload = {
        "bucket_name": BUCKET_NAME,
        "index_name": INDEX_NAME,
        "dimension": VECTOR_DIMENSION,
        "distance_metric": "cosine"
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        print_response(response, "Create Index")

        elapsed = time.time() - start_time
        if response.status_code < 300:
            result = response.json()
            print(f"📝 {result.get('message', 'Success')}")
            print(f"⏱️  Time taken: {elapsed:.2f}s")
            return True, elapsed
        return False, elapsed
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"❌ Error creating index: {e}")
        return False, elapsed


# =============================================================================
# STEP 3: INSERT TEST VECTORS
# =============================================================================

def insert_test_vectors():
    """Insert random test vectors with metadata."""
    start_time = time.time()
    print_section("STEP 3: Insert Test Vectors")
    print(f"Inserting {NUM_SAMPLES} test vectors with random metadata...")

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    successful_inserts = 0
    failed_inserts = 0

    # Track metadata distribution
    metadata_stats = {
        "wbmType": {"image": 0, "video": 0},
        "liveyear": {year: 0 for year in YEARS},
        "istransparent": {True: 0, False: 0}
    }

    # Adjust progress reporting based on sample size
    report_interval = 1000 if NUM_SAMPLES >= 10000 else 100 if NUM_SAMPLES >= 1000 else 10

    print(f"\nInserting vectors (reporting every {report_interval}):")
    for i in range(NUM_SAMPLES):
        # Generate random data
        vector = generate_random_vector(VECTOR_DIMENSION)
        metadata = generate_random_metadata()

        # Track statistics
        metadata_stats["wbmType"][metadata["wbmType"]] += 1
        metadata_stats["liveyear"][metadata["liveyear"]] += 1
        metadata_stats["istransparent"][metadata["istransparent"]] += 1

        # Create payload
        payload = {
            "operation": "insert",
            "vector_bucket_name": BUCKET_NAME,
            "index_name": INDEX_NAME,
            "id": f"test_vector_{i:05d}",
            "vector": vector,
            "metadata": metadata
        }

        try:
            response = requests.post(url, headers=headers, json=payload)
            if response.status_code < 300:
                successful_inserts += 1
                if (i + 1) % report_interval == 0:
                    elapsed = time.time() - start_time
                    rate = (i + 1) / elapsed
                    print(f"  ✅ Inserted {i + 1:,}/{NUM_SAMPLES:,} vectors... ({rate:.1f} vec/sec, {elapsed:.1f}s elapsed)")
            else:
                failed_inserts += 1
                if failed_inserts <= 5:  # Only print first 5 failures
                    print(f"  ❌ Failed to insert vector {i}: {response.status_code}")
        except Exception as e:
            failed_inserts += 1
            if failed_inserts <= 5:
                print(f"  ❌ Error inserting vector {i}: {e}")

    elapsed = time.time() - start_time
    rate = NUM_SAMPLES / elapsed if elapsed > 0 else 0

    # Print summary
    print(f"\n{'─'*70}")
    print(f"Insert Summary:")
    print(f"  ✅ Successful: {successful_inserts:,}/{NUM_SAMPLES:,}")
    print(f"  ❌ Failed: {failed_inserts:,}/{NUM_SAMPLES:,}")
    print(f"  ⏱️  Total time: {elapsed:.2f}s")
    print(f"  📊 Average rate: {rate:.1f} vectors/second")
    print(f"\nMetadata Distribution:")
    print(f"  wbmType:")
    for wbm_type, count in metadata_stats["wbmType"].items():
        print(f"    - {wbm_type}: {count:,} ({count/NUM_SAMPLES*100:.1f}%)")
    print(f"  liveyear:")
    for year, count in metadata_stats["liveyear"].items():
        print(f"    - {year}: {count:,} ({count/NUM_SAMPLES*100:.1f}%)")
    print(f"  istransparent:")
    for trans, count in metadata_stats["istransparent"].items():
        print(f"    - {trans}: {count:,} ({count/NUM_SAMPLES*100:.1f}%)")

    return successful_inserts > 0, elapsed


# =============================================================================
# STEP 4: WAIT FOR INDEXING
# =============================================================================

def wait_for_indexing():
    """Wait 30 seconds for S3 Vectors to index the data."""
    print_section("STEP 4: Wait for Indexing")
    print("Waiting 30 seconds for S3 Vectors to index the data...")

    for remaining in range(30, 0, -5):
        print(f"  ⏳ {remaining} seconds remaining...")
        time.sleep(5)

    print("  ✅ Wait complete!")


# =============================================================================
# STEP 5: QUERY TESTS
# =============================================================================

def query_test_1():
    """Test Query 1: Find similar vectors to a random query (no filters)."""
    start_time = time.time()
    print_section("TEST QUERY 1: Baseline Query (No Filters)")
    print("Query for top 10 most similar vectors (no metadata filters)")

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    query_vector = generate_random_vector(VECTOR_DIMENSION)

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_NAME,
        "vector": query_vector,
        "top_k": 10,
        "return_metadata": True,
        "return_distance": True
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        print_response(response, "Query")

        if response.status_code == 200:
            result = response.json()
            matches = result.get("results", [])
            print(f"\n✅ Found {len(matches)} matches")

            if matches:
                print("\nTop 5 matches:")
                for i, match in enumerate(matches[:5], 1):
                    metadata = match.get("metadata", {})
                    print(f"  {i}. {match['key']}")
                    print(f"     Distance: {match.get('distance', 'N/A'):.4f}")
                    print(f"     Type: {metadata.get('wbmType', 'N/A')}")
                    print(f"     Year: {metadata.get('liveyear', 'N/A')}")
                    print(f"     Transparent: {metadata.get('istransparent', 'N/A')}")
            return True
        return False
    except Exception as e:
        print(f"❌ Error during query: {e}")
        return False


def query_test_2():
    """Test Query 2: Filter by wbmType and year."""
    print_section("TEST QUERY 2: Filter by Type and Year")

    # Pick random values for the filter
    filter_type = random.choice(WBM_TYPES)
    filter_year = random.choice(YEARS)

    print(f"Query for vectors with:")
    print(f"  - wbmType = '{filter_type}'")
    print(f"  - liveyear = {filter_year}")

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    query_vector = generate_random_vector(VECTOR_DIMENSION)

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_NAME,
        "vector": query_vector,
        "top_k": 10,
        "wbmType": filter_type,
        "liveyear": filter_year,
        "return_metadata": True,
        "return_distance": True
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        print_response(response, "Query")

        if response.status_code == 200:
            result = response.json()
            matches = result.get("results", [])
            print(f"\n✅ Found {len(matches)} matches")

            if matches:
                print("\nTop 3 matches:")
                for i, match in enumerate(matches[:3], 1):
                    metadata = match.get("metadata", {})
                    print(f"  {i}. {match['key']}")
                    print(f"     Distance: {match.get('distance', 'N/A'):.4f}")
                    print(f"     Type: {metadata.get('wbmType', 'N/A')}")
                    print(f"     Year: {metadata.get('liveyear', 'N/A')}")
                    print(f"     Transparent: {metadata.get('istransparent', 'N/A')}")
            else:
                print("  ⚠️  No matches found with these filters")
            return True
        return False
    except Exception as e:
        print(f"❌ Error during query: {e}")
        return False


def query_test_3():
    """Test Query 3: Complex filter with multiple conditions."""
    print_section("TEST QUERY 3: Complex Filter (Recent + Transparent)")

    print(f"Query for vectors with:")
    print(f"  - liveyear >= 2022 (recent)")
    print(f"  - istransparent = True")

    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    query_vector = generate_random_vector(VECTOR_DIMENSION)

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_NAME,
        "vector": query_vector,
        "top_k": 10,
        # Use raw filter for >= comparison
        "filter": {
            "$and": [
                {"liveyear": {"$gte": 2022}},
                {"istransparent": {"$eq": True}}
            ]
        },
        "return_metadata": True,
        "return_distance": True
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        print_response(response, "Query")

        if response.status_code == 200:
            result = response.json()
            matches = result.get("results", [])
            print(f"\n✅ Found {len(matches)} matches")

            if matches:
                print("\nAll matches:")
                for i, match in enumerate(matches, 1):
                    metadata = match.get("metadata", {})
                    print(f"  {i}. {match['key']}")
                    print(f"     Distance: {match.get('distance', 'N/A'):.4f}")
                    print(f"     Type: {metadata.get('wbmType', 'N/A')}")
                    print(f"     Year: {metadata.get('liveyear', 'N/A')}")
                    print(f"     Transparent: {metadata.get('istransparent', 'N/A')}")
            else:
                print("  ⚠️  No matches found with these filters")
            return True
        return False
    except Exception as e:
        print(f"❌ Error during query: {e}")
        return False


# =============================================================================
# MAIN EXECUTION
# =============================================================================

def main():
    """Main execution function."""
    total_start = time.time()
    timings = {}

    print("\n" + "="*70)
    print("  S3 VECTOR API - TEST BUCKET & INDEX SETUP")
    print("="*70)
    print(f"Configuration:")
    print(f"  - Base URL: {BASE_URL}")
    print(f"  - Bucket: {BUCKET_NAME}")
    print(f"  - Index: {INDEX_NAME}")
    print(f"  - Dimension: {VECTOR_DIMENSION}")
    print(f"  - Test Samples: {NUM_SAMPLES:,}")
    print("="*70)

    # Check server connection
    print("\n🔍 Checking server connection...")
    try:
        response = requests.get(f"{BASE_URL}/docs")
        if response.status_code == 200:
            print("✅ Server is running!")
        else:
            print("⚠️  Server responded but may not be healthy")
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server!")
        print("   Start the server with: uvicorn src.main:app --reload")
        return

    # Execute steps
    try:
        # Step 1: Create bucket
        success, elapsed = create_bucket()
        timings['create_bucket'] = elapsed
        if not success:
            print("\n❌ Failed to create bucket. Exiting.")
            return

        # Step 2: Create index
        success, elapsed = create_index()
        timings['create_index'] = elapsed
        if not success:
            print("\n❌ Failed to create index. Exiting.")
            return

        # Step 3: Insert test vectors
        success, elapsed = insert_test_vectors()
        timings['insert_vectors'] = elapsed
        if not success:
            print("\n❌ Failed to insert test vectors. Exiting.")
            return

        # Step 4: Wait for indexing
        wait_start = time.time()
        wait_for_indexing()
        timings['wait_for_indexing'] = time.time() - wait_start

        # Step 5: Run query tests
        query_test_1()
        query_test_2()
        query_test_3()

        total_elapsed = time.time() - total_start

        # Final summary with timing breakdown
        print_section("PERFORMANCE SUMMARY")
        print("✅ Test bucket and index created successfully!")
        print(f"✅ {NUM_SAMPLES:,} test vectors inserted")
        print("✅ 3 query tests completed")
        print(f"\n⏱️  TIMING BREAKDOWN:")
        print(f"  - Create Bucket:     {timings['create_bucket']:8.2f}s")
        print(f"  - Create Index:      {timings['create_index']:8.2f}s")
        print(f"  - Insert Vectors:    {timings['insert_vectors']:8.2f}s ({NUM_SAMPLES/timings['insert_vectors']:.1f} vec/sec)")
        print(f"  - Wait for Indexing: {timings['wait_for_indexing']:8.2f}s")
        print(f"  - Total Time:        {total_elapsed:8.2f}s")
        print(f"\nYou can now use this index for testing:")
        print(f"  Bucket: {BUCKET_NAME}")
        print(f"  Index: {INDEX_NAME}")
        print(f"  Dimension: {VECTOR_DIMENSION}")
        print(f"  Vectors: {NUM_SAMPLES:,}")

    except KeyboardInterrupt:
        print("\n\n⚠️  Script interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
