# ============================================

# SRE Alert System - Test Inputs & Expected Outputs

# ============================================

# Run this file to test all services at once

# Command: python test_inputs.py

import requests

import json

BASE_URLS = {

    "observability": "http://127.0.0.1:8000",

    "slo":           "http://127.0.0.1:8001",

    "context":       "http://127.0.0.1:8002",

    "reasoning":     "http://127.0.0.1:8003"

}

# ============================================

# TEST CASES

# ============================================

TEST_CASES = [

    {

        "name": "Test 1 - P1 Critical (High CPU)",

        "service": "observability",

        "endpoint": "/observe",

        "input": {

            "service": "payment-api",

            "cpu": 95.0,

            "error_rate": 0.12,

            "latency_ms": 3500.0

        },

        "expected": {

            "severity": "P1",

        }

    },

    {

        "name": "Test 2 - P2 High (Medium CPU)",

        "service": "observability",

        "endpoint": "/observe",

        "input": {

            "service": "auth-service",

            "cpu": 78.0,

            "error_rate": 0.06,

            "latency_ms": 1600.0

        },

        "expected": {

            "severity": "P2",

        }

    },

    {

        "name": "Test 3 - P3 Normal",

        "service": "observability",

        "endpoint": "/observe",

        "input": {

            "service": "user-service",

            "cpu": 30.0,

            "error_rate": 0.01,

            "latency_ms": 200.0

        },

        "expected": {

            "severity": "P3",

        }

    },

    {

        "name": "Test 4 - Context Aggregation",

        "service": "context",

        "endpoint": "/aggregate",

        "input": {

            "service_name": "payment-api",

            "lookback_seconds": 3600

        },

        "expected": {

           "latest_severity": "P1",


        }

    },

    {

        "name": "Test 5 - LLM Reasoning",

        "service": "reasoning",

        "endpoint": "/reason",

        "input": {

            "service_name": "payment-api",

            "total_incidents": 11,

            "latest_severity": "P1",

            "latest_cpu": 96.0,

            "latest_error_rate": 0.15,

            "latest_latency_ms": 350.0,

            "slo_violations": 11,

            "slo_status": "violation",

            "slo_severity": "SEV-1",

            "summary": "Service payment-api has 11 incidents. Latest severity P1. CPU: 96.0%, Error Rate: 0.15, Latency: 350ms. SLO violations: 11 (SEV-1)."

        },

        "expected": {

            "severity": "P1",

            "slack_sent": False

        }

    }

]

# ============================================

# RUN TESTS

# ============================================

def run_tests():

    print("=" * 60)

    print("   SRE ALERT SYSTEM - RUNNING ALL TESTS")

    print("=" * 60)

    passed = 0

    failed = 0

    for test in TEST_CASES:

        print(f"\n{test['name']}")

        print(f"  Input  : {json.dumps(test['input'], indent=2)}")

        try:

            # Call the API

            url = BASE_URLS[test["service"]] + test["endpoint"]

            response = requests.post(url, json=test["input"], timeout=30)

            result = response.json()

            print(f"  Response : {json.dumps(result, indent=2)}")

            # Check expected values

            all_passed = True

            for key, expected_val in test["expected"].items():

                actual_val = result.get(key)

                if actual_val == expected_val:

                    print(f"  ✅ {key} = {actual_val}")

                else:

                    print(f"  ❌ {key} → expected {expected_val} got {actual_val}")

                    all_passed = False

            if all_passed:

                passed += 1

            else:

                failed += 1

        except Exception as e:

            print(f"  ❌ ERROR: {e}")

            failed += 1

    # Final summary

    print("\n" + "=" * 60)

    print(f"  RESULTS: {passed} passed ✅  |  {failed} failed ❌")

    print("=" * 60)

if __name__ == "__main__":

    run_tests()
 