#!/usr/bin/env python3
"""
Test script for polygon spatial queries.
Demonstrates how to query plots using GeoJSON polygons.
"""

import requests
import json

# API base URL
BASE_URL = "http://localhost:9000"

# Example 1: Large polygon that encompasses multiple plots
# This is a bounding box around some of the plot locations
large_polygon = {
    "type": "Polygon",
    "coordinates": [[
        [16.64, 62.21],  # Southwest corner
        [16.67, 62.21],  # Southeast corner
        [16.67, 62.23],  # Northeast corner
        [16.64, 62.23],  # Northwest corner
        [16.64, 62.21]   # Close the polygon
    ]]
}

# Example 2: Smaller polygon that might contain only a few plots
small_polygon = {
    "type": "Polygon",
    "coordinates": [[
        [16.651, 62.216],
        [16.654, 62.216],
        [16.654, 62.218],
        [16.651, 62.218],
        [16.651, 62.216]
    ]]
}


def test_within_query(polygon, name="test"):
    """Test the /plots/query/within endpoint."""
    print(f"\n{'='*60}")
    print(f"Testing WITHIN query: {name}")
    print(f"{'='*60}")

    response = requests.post(
        f"{BASE_URL}/plots/query/within",
        json=polygon
    )

    if response.status_code == 200:
        data = response.json()
        print(f"Query Type: {data['query_type']}")
        print(f"Plots Found: {data['count']}")
        print("\nResults:")
        for plot in data['plots']:
            print(f"  - Plot ID: {plot['plot_id']}, File: {plot['filename']}")
    else:
        print(f"Error: {response.status_code}")
        print(response.text)


def test_intersects_query(polygon, name="test"):
    """Test the /plots/query/intersects endpoint."""
    print(f"\n{'='*60}")
    print(f"Testing INTERSECTS query: {name}")
    print(f"{'='*60}")

    response = requests.post(
        f"{BASE_URL}/plots/query/intersects",
        json=polygon
    )

    if response.status_code == 200:
        data = response.json()
        print(f"Query Type: {data['query_type']}")
        print(f"Plots Found: {data['count']}")
        print("\nResults:")
        for plot in data['plots']:
            print(f"  - Plot ID: {plot['plot_id']}, File: {plot['filename']}")
    else:
        print(f"Error: {response.status_code}")
        print(response.text)


if __name__ == "__main__":
    print("Polygon Spatial Query Test")
    print("=" * 60)

    # Test with large polygon
    print("\n\n1. LARGE POLYGON TESTS")
    test_within_query(large_polygon, "Large Bounding Box - Within")
    test_intersects_query(large_polygon, "Large Bounding Box - Intersects")

    # Test with small polygon
    print("\n\n2. SMALL POLYGON TESTS")
    test_within_query(small_polygon, "Small Area - Within")
    test_intersects_query(small_polygon, "Small Area - Intersects")

    print("\n" + "="*60)
    print("Tests completed!")
    print("="*60 + "\n")
