#!/usr/bin/env python3
"""
Test script for polygon queries using EPSG:3857 (Web Mercator) coordinates.
"""

import requests
import json

BASE_URL = "http://localhost:9000"

# Your polygon in EPSG:3857 format
polygon_3857 = {
    "polygon": [
        [1853669.1785626523, 8910687.251703842],
        [1853806.4251051089, 8910698.174439056],
        [1853883.8340546603, 8910595.12080683],
        [1853715.7189126895, 8910556.65378282],
        [1853637.3601600758, 8910631.213323185],
        [1853669.1785626523, 8910687.251703842]
    ],
    "srid": 3857
}


def test_search_within():
    """Test /plots/search/within endpoint."""
    print("\n" + "="*60)
    print("Testing: Plots WITHIN polygon (EPSG:3857)")
    print("="*60)

    response = requests.post(
        f"{BASE_URL}/plots/search/within",
        json=polygon_3857
    )

    if response.status_code == 200:
        data = response.json()
        print(f"Query Type: {data['query_type']}")
        print(f"Input SRID: {data['input_srid']}")
        print(f"Plots Found: {data['count']}")
        print("\nResults:")
        for plot in data['plots']:
            print(f"  - Plot ID: {plot['plot_id']}, File: {plot['filename']}")
    else:
        print(f"Error: {response.status_code}")
        print(response.text)


def test_search_intersects():
    """Test /plots/search/intersects endpoint."""
    print("\n" + "="*60)
    print("Testing: Plots INTERSECTING polygon (EPSG:3857)")
    print("="*60)

    response = requests.post(
        f"{BASE_URL}/plots/search/intersects",
        json=polygon_3857
    )

    if response.status_code == 200:
        data = response.json()
        print(f"Query Type: {data['query_type']}")
        print(f"Input SRID: {data['input_srid']}")
        print(f"Plots Found: {data['count']}")
        print("\nResults:")
        for plot in data['plots']:
            print(f"  - Plot ID: {plot['plot_id']}, File: {plot['filename']}")
    else:
        print(f"Error: {response.status_code}")
        print(response.text)


if __name__ == "__main__":
    print("\n" + "="*60)
    print("EPSG:3857 Polygon Query Test")
    print("="*60)

    test_search_within()
    test_search_intersects()

    print("\n" + "="*60)
    print("Tests completed!")
    print("="*60 + "\n")
