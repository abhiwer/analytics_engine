# Stock Historic Data - Backend Setup Guide

## Overview
Complete guide to set up and run the Stock Historic Data API backend with PostgreSQL.

## Prerequisites

### Required Software
- **Python 3.11+** - https://www.python.org/downloads/
- **PostgreSQL 12+** - https://www.postgresql.org/download/
- **Git** - https://git-scm.com/

### System Requirements
- RAM: 2GB minimum, 4GB recommended
- Disk Space: 2GB for PostgreSQL, 500MB for application
- Network: Internet connection for Yahoo Finance API access

## Installation Steps

### 1. Set Up PostgreSQL Database

#### On Linux/macOS:
```bash
# Install PostgreSQL (if not already installed)
brew install postgresql  # macOS
sudo apt-get install postgresql postgresql-contrib  # Ubuntu/Debian

# Start PostgreSQL service
brew services start postgresql  # macOS
sudo systemctl start postgresql  # Linux

# Create database and user
psql -U postgres
CREATE USER stock_user WITH PASSWORD 'stock_password';
CREATE DATABASE stock_data OWNER stock_user;
GRANT ALL PRIVILEGES ON DATABASE stock_data TO stock_user;
ALTER ROLE stock_user CREATEDB;
\q
```

#### On Windows:
```bash
# PostgreSQL GUI installer will handle user/database creation
# Or use pgAdmin from the installer

# Create database using pgAdmin:
# 1. Open pgAdmin
# 2. Create new user: stock_user / stock_password
# 3. Create new database: stock_data
# 4. Grant privileges to stock_user
```

### 2. Verify PostgreSQL Connection

```bash
# Test connection
psql -h localhost -U stock_user -d stock_data -c "SELECT version();"

# You should see PostgreSQL version information
```

### 3. Install Python Dependencies

```bash
# Navigate to project directory
cd /path/to/stock_historic_data

# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### 4. Configure Environment Variables (Optional)

Create `.env` file in project root:

```env
# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=stock_data
DB_USER=stock_user
DB_PASSWORD=stock_password

# API Configuration
DEBUG=True
HOST=0.0.0.0
PORT=5000

# CORS Settings
CORS_ORIGINS=["*"]
```

## Running the Backend

### Quick Start

```bash
# Using startup script (recommended)
python start_backend.py

# Or manually with all steps
python -m app.database.init_db init
python -m uvicorn app.main:app --host 0.0.0.0 --port 5000 --reload
```

### What the Startup Script Does
1. ✅ Checks Python version
2. ✅ Verifies PostgreSQL connection
3. ✅ Installs Python dependencies
4. ✅ Creates database tables
5. ✅ Starts FastAPI server

### Access the API

Once the server is running, open your browser:

- **Swagger UI (Interactive Documentation)**
  - URL: http://localhost:5000/docs
  - Best for testing endpoints interactively

- **ReDoc (API Documentation)**
  - URL: http://localhost:5000/redoc
  - Best for reading API specifications

- **Health Check**
  - URL: http://localhost:5000/health
  - Returns: `{"status": "healthy"}`

## API Endpoints

### Historic Data Module (`/api/historic/`)

#### Fetch Historic Data
```bash
POST /api/historic/fetch?symbol=AAPL&period=1y
```
Fetches historic data from Yahoo Finance and stores in PostgreSQL.

#### Get Historic Data
```bash
GET /api/historic/data?symbol=AAPL&limit=100&offset=0
```
Retrieves stored historic data with pagination.

#### Get Available Symbols
```bash
GET /api/historic/symbols
```
Lists all symbols in database with metadata.

#### Get Symbol Date Range
```bash
GET /api/historic/date-range/AAPL
```
Shows first and last available dates for a symbol.

#### Get Symbol Statistics
```bash
GET /api/historic/stats/AAPL
```
Returns statistics about a symbol's data.

#### Get Overall Statistics
```bash
GET /api/historic/stats
```
Returns statistics about entire database.

## Database Management

### Initialize Database
```bash
python -m app.database.init_db init
```
Creates all required PostgreSQL tables.

### View Database Schema
```bash
python -m app.database.init_db info
```
Shows information about all tables.

### Drop All Tables (Caution!)
```bash
python -m app.database.init_db drop
```
Removes all tables (requires confirmation).

### Direct PostgreSQL Access
```bash
# Connect to database
psql -h localhost -U stock_user -d stock_data

# List tables
\dt

# Exit
\q
```

## Development Workflow

### 1. Virtual Environment
```bash
# Activate virtual environment before each session
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
```

### 2. Install New Dependencies
```bash
pip install package_name
pip freeze > requirements.txt
```

### 3. Code Quality
```bash
# Format code with Black
black app/

# Check with Pylint
pylint app/

# Run tests
pytest tests/
```

### 4. Database Migrations
```bash
# After changing models, reinitialize
python -m app.database.init_db drop  # Caution!
python -m app.database.init_db init
```

## Testing the API

### Using curl
```bash
# Fetch AAPL data from Yahoo Finance
curl -X POST "http://localhost:5000/api/historic/fetch?symbol=AAPL&period=1y"

# Get stored AAPL data
curl "http://localhost:5000/api/historic/data?symbol=AAPL&limit=10"

# Get all symbols
curl "http://localhost:5000/api/historic/symbols"
```

### Using Python
```python
import requests

# Fetch data
response = requests.post(
    "http://localhost:5000/api/historic/fetch",
    params={"symbol": "AAPL", "period": "1y"}
)
print(response.json())

# Get data
response = requests.get(
    "http://localhost:5000/api/historic/data",
    params={"symbol": "AAPL", "limit": 10}
)
print(response.json())
```

### Using Swagger UI
1. Open http://localhost:5000/docs
2. Click on any endpoint (e.g., "POST /api/historic/fetch")
3. Click "Try it out"
4. Enter parameters
5. Click "Execute"

## Troubleshooting

### PostgreSQL Connection Error
```
Error: could not connect to server: Connection refused
```
**Solution:**
```bash
# Check if PostgreSQL is running
pg_isready -h localhost

# Restart PostgreSQL
sudo systemctl restart postgresql  # Linux
brew services restart postgresql   # macOS
```

### Port 5000 Already in Use
```
Address already in use
```
**Solution:**
```bash
# Use different port
python -m uvicorn app.main:app --port 8000

# Or kill process using port 5000
lsof -ti:5000 | xargs kill -9  # Linux/macOS
netstat -ano | findstr :5000   # Windows
```

### Module Import Errors
```
ModuleNotFoundError: No module named 'app'
```
**Solution:**
```bash
# Make sure you're in project root
cd /path/to/stock_historic_data

# Install dependencies
pip install -r requirements.txt

# Check Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

### Database Not Initialized
```
ProgrammingError: relation "historic_prices" does not exist
```
**Solution:**
```bash
python -m app.database.init_db init
```

## Performance Tips

1. **Database Indexes**: Automatically created for common queries
2. **Connection Pooling**: SQLAlchemy handles connection pooling
3. **Pagination**: Always use limit/offset for large datasets
4. **Caching**: Can be added to YFinanceClient for frequent requests

## Next Steps

1. **Fetch Data**: Use `/api/historic/fetch` endpoint to load symbol data
2. **Explore Data**: Query with `/api/historic/data` endpoint
3. **View API Docs**: Open http://localhost:5000/docs
4. **Implement Features**: Add more endpoints (Live Data, Analytics, etc.)

## Project Structure

```
stock_historic_data/
├── app/
│   ├── main.py                 # FastAPI application entry point
│   ├── config/
│   │   └── settings.py        # Configuration settings
│   ├── database/
│   │   ├── models.py          # SQLAlchemy models
│   │   ├── init_db.py         # Database initialization
│   │   └── connection.py      # PostgreSQL connection
│   └── features/
│       └── historic/
│           ├── api.py         # API routes
│           ├── services.py    # Business logic
│           ├── repository.py  # Database operations
│           └── schema.py      # Pydantic schemas
├── requirements.txt           # Python dependencies
└── start_backend.py          # Startup script
```

## Resources

- **FastAPI Docs**: https://fastapi.tiangolo.com
- **SQLAlchemy Docs**: https://docs.sqlalchemy.org
- **PostgreSQL Docs**: https://www.postgresql.org/docs/
- **Uvicorn**: https://www.uvicorn.org
- **Pydantic**: https://docs.pydantic.dev

## Support

For issues or questions:
1. Check the Troubleshooting section above
2. Review API documentation at http://localhost:5000/docs
3. Check application logs in terminal output
4. Review PostgreSQL logs for database errors

---

**Backend Setup Complete!** 🎉

Your Stock Historic Data API is ready for development!

