#!/usr/bin/env python3
"""
Query Performance Benchmark Script for S3 Vector API

This script tests query performance with different:
- top_k values: 50, 100, 500, 1000
- Filter types: No filter, Type+Year, Recent+Transparent, Complex filter
- 5 queries per configuration

Usage:
    python tests/benchmark_queries.py
"""

import requests
import json
import random
import time
from typing import List, Dict, Any
from statistics import mean, stdev

# =============================================================================
# CONFIGURATION
# =============================================================================
BASE_URL = "http://localhost:8000"
BUCKET_NAME = "vectortest"
INDEX_NAME = "testing"
VECTOR_DIMENSION = 1024

# Test configuration
TOP_K_VALUES = [5, 10, 20, 30]  # AWS S3 Vectors max topK is 30
NUM_QUERIES_PER_CONFIG = 5

# Metadata options
WBM_TYPES = ["image", "video"]
YEARS = list(range(2018, 2025))


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def generate_random_vector(dimension: int) -> List[float]:
    """Generate a random normalized vector."""
    vector = [random.uniform(-1, 1) for _ in range(dimension)]
    magnitude = sum(x**2 for x in vector) ** 0.5
    return [x / magnitude for x in vector]


def print_section(title: str):
    """Print a section header."""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)


def format_stats(times: List[float]) -> Dict[str, float]:
    """Calculate statistics from timing data."""
    if not times:
        return {"min": 0, "max": 0, "mean": 0, "stdev": 0}

    return {
        "min": min(times),
        "max": max(times),
        "mean": mean(times),
        "stdev": stdev(times) if len(times) > 1 else 0
    }


# =============================================================================
# QUERY FUNCTIONS
# =============================================================================

def query_no_filter(top_k: int) -> float:
    """Query without any filters."""
    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_NAME,
        "vector": generate_random_vector(VECTOR_DIMENSION),
        "top_k": top_k,
        "return_metadata": True,
        "return_distance": True
    }

    start = time.time()
    response = requests.post(url, headers=headers, json=payload)
    elapsed = time.time() - start

    if response.status_code == 200:
        return elapsed
    else:
        print(f"  ⚠️  Query failed with status {response.status_code}")
        return -1


def query_type_and_year(top_k: int) -> float:
    """Query with type and year filters."""
    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    # Random type and year
    wbm_type = random.choice(WBM_TYPES)
    year = random.choice(YEARS)

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_NAME,
        "vector": generate_random_vector(VECTOR_DIMENSION),
        "top_k": top_k,
        "wbmType": wbm_type,
        "liveyear": year,
        "return_metadata": True,
        "return_distance": True
    }

    start = time.time()
    response = requests.post(url, headers=headers, json=payload)
    elapsed = time.time() - start

    if response.status_code == 200:
        return elapsed
    else:
        print(f"  ⚠️  Query failed with status {response.status_code}")
        return -1


def query_recent_transparent(top_k: int) -> float:
    """Query for recent transparent items."""
    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_NAME,
        "vector": generate_random_vector(VECTOR_DIMENSION),
        "top_k": top_k,
        "filter": {
            "$and": [
                {"liveyear": {"$gte": 2022}},
                {"istransparent": {"$eq": True}}
            ]
        },
        "return_metadata": True,
        "return_distance": True
    }

    start = time.time()
    response = requests.post(url, headers=headers, json=payload)
    elapsed = time.time() - start

    if response.status_code == 200:
        return elapsed
    else:
        print(f"  ⚠️  Query failed with status {response.status_code}")
        return -1


def query_complex_filter(top_k: int) -> float:
    """Query with complex filter: istransparent=False, type=video, year between 2021-2023."""
    url = f"{BASE_URL}/api/vectors"
    headers = {"Content-Type": "application/json"}

    payload = {
        "operation": "query",
        "vector_bucket_name": BUCKET_NAME,
        "index_name": INDEX_NAME,
        "vector": generate_random_vector(VECTOR_DIMENSION),
        "top_k": top_k,
        "wbmType": "video",
        "istransparent": False,
        "filter": {
            "$and": [
                {"liveyear": {"$gte": 2021}},
                {"liveyear": {"$lte": 2023}}
            ]
        },
        "return_metadata": True,
        "return_distance": True
    }

    start = time.time()
    response = requests.post(url, headers=headers, json=payload)
    elapsed = time.time() - start

    if response.status_code == 200:
        return elapsed
    else:
        print(f"  ⚠️  Query failed with status {response.status_code}")
        return -1


# =============================================================================
# BENCHMARK FUNCTIONS
# =============================================================================

def benchmark_query_type(query_func, query_name: str, top_k: int, num_queries: int) -> List[float]:
    """Run multiple queries and collect timing data."""
    times = []

    for i in range(num_queries):
        elapsed = query_func(top_k)
        if elapsed > 0:
            times.append(elapsed)
            print(f"    Query {i+1}/{num_queries}: {elapsed:.3f}s")
        else:
            print(f"    Query {i+1}/{num_queries}: FAILED")

    return times


def run_all_benchmarks():
    """Run all benchmark tests."""
    print_section("S3 VECTOR API - QUERY PERFORMANCE BENCHMARK")
    print(f"Configuration:")
    print(f"  - Bucket: {BUCKET_NAME}")
    print(f"  - Index: {INDEX_NAME}")
    print(f"  - Dimension: {VECTOR_DIMENSION}")
    print(f"  - Top-K values: {TOP_K_VALUES}")
    print(f"  - Queries per config: {NUM_QUERIES_PER_CONFIG}")
    print(f"  - Total queries: {len(TOP_K_VALUES) * 4 * NUM_QUERIES_PER_CONFIG}")

    # Check server connection
    print("\n🔍 Checking server connection...")
    try:
        response = requests.get(f"{BASE_URL}/docs")
        if response.status_code == 200:
            print("✅ Server is running!")
        else:
            print("⚠️  Server responded but may not be healthy")
            return
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server!")
        return

    # Store all results
    all_results = {}

    # Define query types
    query_types = [
        ("No Filter (Baseline)", query_no_filter),
        ("Type + Year Filter", query_type_and_year),
        ("Recent + Transparent Filter", query_recent_transparent),
        ("Complex Filter (Video, Not Transparent, 2021-2023)", query_complex_filter)
    ]

    total_start = time.time()

    # Run benchmarks for each top_k value
    for top_k in TOP_K_VALUES:
        print_section(f"BENCHMARK: top_k = {top_k}")

        for query_name, query_func in query_types:
            print(f"\n  📊 {query_name}")
            print(f"  Running {NUM_QUERIES_PER_CONFIG} queries...")

            times = benchmark_query_type(query_func, query_name, top_k, NUM_QUERIES_PER_CONFIG)

            if times:
                stats = format_stats(times)
                print(f"\n  Results:")
                print(f"    Min:    {stats['min']:.3f}s")
                print(f"    Max:    {stats['max']:.3f}s")
                print(f"    Mean:   {stats['mean']:.3f}s")
                if len(times) > 1:
                    print(f"    StdDev: {stats['stdev']:.3f}s")

                # Store results
                key = f"{query_name}|{top_k}"
                all_results[key] = {
                    "query_type": query_name,
                    "top_k": top_k,
                    "times": times,
                    "stats": stats
                }

    total_elapsed = time.time() - total_start

    # Print comprehensive summary
    print_section("COMPREHENSIVE PERFORMANCE SUMMARY")

    # Summary by top_k
    print("\n📈 RESULTS BY TOP-K VALUE:\n")
    for top_k in TOP_K_VALUES:
        print(f"  Top-K = {top_k}:")
        print(f"  {'Query Type':<50} {'Mean':<10} {'Min':<10} {'Max':<10}")
        print(f"  {'-'*78}")

        for query_name, _ in query_types:
            key = f"{query_name}|{top_k}"
            if key in all_results:
                stats = all_results[key]["stats"]
                print(f"  {query_name:<50} {stats['mean']:.3f}s    {stats['min']:.3f}s    {stats['max']:.3f}s")
        print()

    # Summary by query type
    print("\n📊 RESULTS BY QUERY TYPE:\n")
    for query_name, _ in query_types:
        print(f"  {query_name}:")
        print(f"  {'Top-K':<10} {'Mean':<10} {'Min':<10} {'Max':<10} {'StdDev':<10}")
        print(f"  {'-'*52}")

        for top_k in TOP_K_VALUES:
            key = f"{query_name}|{top_k}"
            if key in all_results:
                stats = all_results[key]["stats"]
                print(f"  {top_k:<10} {stats['mean']:.3f}s    {stats['min']:.3f}s    {stats['max']:.3f}s    {stats['stdev']:.3f}s")
        print()

    # Overall statistics
    print("\n⏱️  OVERALL STATISTICS:")
    print(f"  Total benchmark time: {total_elapsed:.2f}s")
    print(f"  Total queries run: {len(TOP_K_VALUES) * 4 * NUM_QUERIES_PER_CONFIG}")

    # Calculate overall averages
    all_times = []
    for result in all_results.values():
        all_times.extend(result["times"])

    if all_times:
        overall_stats = format_stats(all_times)
        print(f"  Overall mean query time: {overall_stats['mean']:.3f}s")
        print(f"  Overall min query time: {overall_stats['min']:.3f}s")
        print(f"  Overall max query time: {overall_stats['max']:.3f}s")

    # Key insights
    print("\n💡 KEY INSIGHTS:")

    if all_results:
        # Find fastest and slowest configurations
        fastest_key = min(all_results.keys(), key=lambda k: all_results[k]["stats"]["mean"])
        slowest_key = max(all_results.keys(), key=lambda k: all_results[k]["stats"]["mean"])

        fastest = all_results[fastest_key]
        slowest = all_results[slowest_key]

        print(f"  Fastest: {fastest['query_type']} (top_k={fastest['top_k']}) - {fastest['stats']['mean']:.3f}s avg")
        print(f"  Slowest: {slowest['query_type']} (top_k={slowest['top_k']}) - {slowest['stats']['mean']:.3f}s avg")
    else:
        print("  No successful queries to analyze")

    # Impact of top_k
    baseline_times = {}
    for top_k in TOP_K_VALUES:
        key = f"No Filter (Baseline)|{top_k}"
        if key in all_results:
            baseline_times[top_k] = all_results[key]["stats"]["mean"]

    if len(baseline_times) > 1:
        print(f"\n  Impact of top_k (baseline queries):")
        sorted_topk = sorted(baseline_times.keys())
        for tk in sorted_topk:
            print(f"    top_k={tk:4d}: {baseline_times[tk]:.3f}s")


if __name__ == "__main__":
    run_all_benchmarks()
