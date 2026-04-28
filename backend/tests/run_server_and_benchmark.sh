#!/bin/bash
export PYTHONPATH=.

echo "Running benchmark script which will mock out ML models and test main directly via httpx."
python3 backend/tests/benchmark_testclient.py
