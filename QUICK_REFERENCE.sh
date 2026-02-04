#!/bin/bash
# Quick reference commands for Stock Historic Data Backend

echo "
╔═══════════════════════════════════════════════════════════════════════════╗
║       Stock Historic Data API - Backend Quick Reference Commands          ║
╚═══════════════════════════════════════════════════════════════════════════╝
"

# Common commands
cat << 'EOF'

📦 SETUP COMMANDS
════════════════════════════════════════════════════════════════════════════

1. Install dependencies:
   pip install -r requirements.txt

2. Initialize database:
   python -m app.database.init_db init

3. Show database info:
   python -m app.database.init_db info

4. Drop all tables (⚠️ Caution!):
   python -m app.database.init_db drop


🚀 RUNNING THE BACKEND
════════════════════════════════════════════════════════════════════════════

Start with automatic checks:
   python start_backend.py

Or manual startup:
   python -m uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload


🌐 API ACCESS
════════════════════════════════════════════════════════════════════════════

Swagger UI (Interactive):
   http://localhost:5000/docs

ReDoc (Documentation):
   http://localhost:5000/redoc

Health Check:
   http://localhost:5000/health


🧪 TESTING ENDPOINTS
════════════════════════════════════════════════════════════════════════════

Fetch AAPL data:
   curl -X POST "http://localhost:5000/api/historic/fetch?symbol=AAPL"

Get stored AAPL data:
   curl "http://localhost:5000/api/historic/data?symbol=AAPL&limit=10"

List all symbols:
   curl "http://localhost:5000/api/historic/symbols"

Get AAPL date range:
   curl "http://localhost:5000/api/historic/date-range/AAPL"

Get AAPL stats:
   curl "http://localhost:5000/api/historic/stats/AAPL"

Get overall stats:
   curl "http://localhost:5000/api/historic/stats"


🐘 POSTGRESQL COMMANDS
════════════════════════════════════════════════════════════════════════════

Connect to database:
   psql -h localhost -U stock_user -d stock_data

List tables:
   \dt

View table structure:
   \d historic_prices

Run query:
   SELECT COUNT(*) FROM historic_prices;

Exit:
   \q


🔧 DEVELOPMENT COMMANDS
════════════════════════════════════════════════════════════════════════════

Format code with Black:
   black app/

Check with Pylint:
   pylint app/

Run tests:
   pytest tests/ -v

Run tests with coverage:
   pytest tests/ --cov=app


📝 PYTHON QUICK TEST
════════════════════════════════════════════════════════════════════════════

import requests

# Fetch AAPL data
r = requests.post("http://localhost:5000/api/historic/fetch",
                  params={"symbol": "AAPL", "period": "1y"})
print(r.json())

# Get stored data
r = requests.get("http://localhost:5000/api/historic/data",
                 params={"symbol": "AAPL", "limit": 5})
print(r.json())

# Get all symbols
r = requests.get("http://localhost:5000/api/historic/symbols")
print(r.json())


🛑 STOPPING THE SERVER
════════════════════════════════════════════════════════════════════════════

Press Ctrl+C in terminal


❌ TROUBLESHOOTING
════════════════════════════════════════════════════════════════════════════

PostgreSQL not running?
   brew services start postgresql  # macOS
   sudo systemctl start postgresql  # Linux

Port 5000 already in use?
   python -m uvicorn app.main:app --port 8000

Database not initialized?
   python -m app.database.init_db init

Import errors?
   pip install -r requirements.txt


📊 DATABASE STRUCTURE
════════════════════════════════════════════════════════════════════════════

historic_prices     - OHLCV data for symbols
historic_metadata   - Metadata about data updates
live_prices         - Current real-time prices
live_snapshots      - Historical price snapshots
live_errors         - Error logs
news_articles       - News articles
news_symbol_mappings - News to symbol relationships
news_sector_mappings - News to sector relationships
sectors             - Stock sectors
industries          - Stock industries
symbol_sector_mappings - Symbol to sector relationships
news_updates        - News update history


📂 PROJECT STRUCTURE
════════════════════════════════════════════════════════════════════════════

stock_historic_data/
├── app/
│   ├── main.py                  # FastAPI entry point
│   ├── config/settings.py       # Configuration
│   ├── database/
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── init_db.py           # DB initialization
│   │   └── connection.py        # PostgreSQL connection
│   └── features/
│       ├── historic/            # Historic data feature
│       ├── live/                # Live data feature
│       ├── analytics/           # Analytics feature
│       ├── by_category/         # Sector mapping
│       └── utils/               # Utilities
├── requirements.txt             # Dependencies
├── start_backend.py             # Startup script
└── BACKEND_SETUP.md             # Complete guide


✨ FILES CREATED
════════════════════════════════════════════════════════════════════════════

• app/database/models.py          (15 SQLAlchemy models)
• app/database/init_db.py         (Database initialization)
• app/features/historic/api.py    (6 API endpoints)
• app/features/historic/services.py (Business logic)
• app/features/historic/repository.py (Database operations)
• app/features/historic/schema.py (Request/Response schemas)
• start_backend.py                (Automated startup)
• BACKEND_SETUP.md                (Setup guide)


═══════════════════════════════════════════════════════════════════════════════

💡 TIP: Save this guide for quick reference!

═══════════════════════════════════════════════════════════════════════════════
EOF

