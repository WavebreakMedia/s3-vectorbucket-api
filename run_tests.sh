#!/bin/bash
# Test runner script for S3 Vector API

set -e

echo "=================================="
echo "S3 Vector API Test Suite"
echo "=================================="

# Check if pytest is installed
if ! command -v pytest &> /dev/null; then
    echo "pytest not found. Installing test dependencies..."
    pip install -r requirements.txt
fi

# Run tests based on argument
case "$1" in
    "unit")
        echo "Running unit tests..."
        pytest tests/test_service.py tests/test_schemas.py tests/test_config.py -v
        ;;
    "integration")
        echo "Running integration tests..."
        pytest tests/test_api.py -v
        ;;
    "coverage")
        echo "Running tests with coverage..."
        pytest tests/ --cov=src --cov-report=html --cov-report=term-missing
        echo ""
        echo "Coverage report generated in htmlcov/index.html"
        ;;
    "quick")
        echo "Running quick tests (no coverage)..."
        pytest tests/ -v
        ;;
    *)
        echo "Running all tests with coverage..."
        pytest tests/ --cov=src --cov-report=html --cov-report=term-missing
        echo ""
        echo "Coverage report generated in htmlcov/index.html"
        ;;
esac

echo ""
echo "=================================="
echo "Test run complete!"
echo "=================================="
