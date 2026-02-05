#!/usr/bin/env python
"""
Backend startup script for Stock Historic Data API.
Initializes database and starts the FastAPI server.
"""

import sys
import os
import subprocess
from pathlib import Path

# Get project root
PROJECT_ROOT = Path(__file__).parent

def run_command(cmd, description=""):
    """Run a shell command."""
    if description:
        print(f"\n{'='*60}")
        print(f"🔧 {description}")
        print(f"{'='*60}")

    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=PROJECT_ROOT)
    return result.returncode == 0


def main():
    """Main startup routine."""
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║         Stock Historic Data - Backend Startup Script         ║
    ╚══════════════════════════════════════════════════════════════╝
    """)

    # Step 1: Check Python version
    print(f"✅ Python version: {sys.version.split()[0]}")

    # Step 2: Load and validate settings
    print("\n📊 Loading configuration...")
    try:
        from app.config import settings
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        print("\n⚠️  Make sure you have a .env file with required settings:")
        print("   1. Copy .env.example to .env")
        print("   2. Set DB_USER and DB_PASSWORD in .env")
        print("\n   Example:")
        print("   cp .env.example .env")
        print("   # Then edit .env with your database credentials")
        return False

    # Step 3: Check PostgreSQL connection
    print("\n📊 Checking PostgreSQL connection...")
    try:
        import psycopg2

        conn = psycopg2.connect(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            database=settings.DB_NAME,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD
        )
        conn.close()
        print(f"✅ PostgreSQL connected: {settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")
    except Exception as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        print("\n⚠️  Make sure PostgreSQL is running with these credentials:")
        print(f"   Host: {settings.DB_HOST}:{settings.DB_PORT}")
        print(f"   Database: {settings.DB_NAME}")
        print(f"   User: {settings.DB_USER}")
        return False

    # Step 4: Install/update dependencies
    if "--skip-deps" not in sys.argv:
        if not run_command(
            [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
            "Installing Python dependencies"
        ):
            print("⚠️  Warning: Some dependencies may not have been installed")

    # Step 5: Initialize database
    if "--skip-db" not in sys.argv:
        if not run_command(
            [sys.executable, "-m", "app.database.init_db", "init"],
            "Initializing PostgreSQL database"
        ):
            print("❌ Database initialization failed")
            return False

    # Step 6: Show database info
    print("\n📋 Database tables created:")
    os.system(f"{sys.executable} -m app.database.init_db info 2>/dev/null || echo '   (Tables info unavailable)'")

    # Step 7: Start the server
    print("\n" + "="*60)
    print("🚀 Starting FastAPI server...")
    print("="*60)
    print("\n✨ API Documentation available at:")
    print("   🔗 http://localhost:5000/docs (Swagger UI)")
    print("   🔗 http://localhost:5000/redoc (ReDoc)")
    print("\n⏹️  Press Ctrl+C to stop the server\n")

    os.system(f"{sys.executable} -m uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload")


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n❌ Server stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Startup failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

