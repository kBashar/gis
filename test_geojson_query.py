#!/usr/bin/env python3
"""
Test script for polygon queries using standard GeoJSON format.
Supports both EPSG:3857 (Web Mercator) and EPSG:4326 (WGS84).
"""

import requests
import json

BASE_URL = "http://localhost:9000"

# Standard GeoJSON with EPSG:3857 coordinates
geojson_3857 = {
    "geometry": {
        "type": "Polygon",
        "coordinates": [[
            [1853669.1785626523, 8910687.251703842],
            [1853806.4251051089, 8910698.174439056],
            [1853883.8340546603, 8910595.12080683],
            [1853715.7189126895, 8910556.65378282],
            [1853637.3601600758, 8910631.213323185],
            [1853669.1785626523, 8910687.251703842]
        ]]
    },
    "srid": 3857
}

# Standard GeoJSON with EPSG:4326 coordinates (WGS84)
geojson_4326 = {
    "geometry": {
        "type": "Polygon",
        "coordinates": [[
            [16.64, 62.21],
            [16.67, 62.21],
            [16.67, 62.23],
            [16.64, 62.23],
            [16.64, 62.21]
        ]]
    },
    "srid": 4326  # Optional - this is the default
}


def test_query(endpoint, payload, description):
    """Test a query endpoint with given payload."""
    print("\n" + "="*70)
    print(f"Testing: {description}")
    print("="*70)

    response = requests.post(
        f"{BASE_URL}{endpoint}",
        json=payload
    )

    if response.status_code == 200:
        data = response.json()
        print(f"Query Type: {data['query_type']}")
        print(f"SRID: {data['srid']}")
        print(f"Plots Found: {data['count']}")
        if data['count'] > 0:
            print("\nResults:")
            for plot in data['plots']:
                print(f"  - Plot ID: {plot['plot_id']}, File: {plot['filename']}")
    else:
        print(f"Error: {response.status_code}")
        print(response.text)


if __name__ == "__main__":
    print("\n" + "="*70)
    print("GeoJSON Polygon Query Test")
    print("="*70)

    # Test with EPSG:3857 coordinates
    print("\n\n1. EPSG:3857 (Web Mercator) TESTS")
    test_query(
        "/plots/query/within",
        geojson_3857,
        "WITHIN query - EPSG:3857"
    )
    test_query(
        "/plots/query/intersects",
        geojson_3857,
        "INTERSECTS query - EPSG:3857"
    )

    # Test with EPSG:4326 coordinates
    print("\n\n2. EPSG:4326 (WGS84) TESTS")
    test_query(
        "/plots/query/within",
        geojson_4326,
        "WITHIN query - EPSG:4326"
    )
    test_query(
        "/plots/query/intersects",
        geojson_4326,
        "INTERSECTS query - EPSG:4326"
    )

    print("\n" + "="*70)
    print("Tests completed!")
    print("="*70 + "\n")
