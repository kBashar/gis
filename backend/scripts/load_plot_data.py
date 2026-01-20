#!/usr/bin/env python3
"""
Management script to load plot data from JSON file into the database.

Usage:
    python backend/scripts/load_plot_data.py
    python backend/scripts/load_plot_data.py --file path/to/data.json
    python backend/scripts/load_plot_data.py --mode replace
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.db import SessionLocal
from app.loaders import load_plot_data_from_file


async def main():
    parser = argparse.ArgumentParser(
        description="Load digital sampling plot data into the database"
    )
    parser.add_argument(
        "--file",
        type=str,
        default="digital_sampling_plot_default.json",
        help="Path to JSON file (default: digital_sampling_plot_default.json)"
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="replace",
        choices=["replace"],
        help="Loading mode (default: replace)"
    )

    args = parser.parse_args()

    file_path = Path(args.file)

    # Check if file exists
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        return 1

    print(f"Loading plot data from: {file_path}")
    print(f"Mode: {args.mode}")
    print("-" * 50)

    try:
        # Create async database session
        async with SessionLocal() as db:
            # Load data
            result = await load_plot_data_from_file(
                str(file_path),
                db,
                mode=args.mode
            )

            print("\nLoad complete!")
            print(f"Plots loaded: {result['plots_loaded']}")
            print(f"Detections loaded: {result['detections_loaded']}")
            print("-" * 50)

            return 0

    except Exception as e:
        print(f"\nError loading data: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
