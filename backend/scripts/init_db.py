#!/usr/bin/env python3
"""
Initialize the database by creating all tables.

Usage:
    python backend/scripts/init_db.py
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.db import create_models


async def main():
    print("Creating database tables...")
    try:
        await create_models()
        print("Database tables created successfully!")
        return 0
    except Exception as e:
        print(f"Error creating tables: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
