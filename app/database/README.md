# Database Module

Database connections and utility functions.

## Files

- `connection.py` - Database connections and engines
- `utils.py` - Database utility functions

## Usage

```python
from app.database import (
    get_historic_db,
    get_live_db,
    engine_historic,
    engine_live,
    table_exists,
    create_historic_table,
    create_live_table
)

# Use context manager for connections
with get_historic_db() as conn:
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM table")

# Use SQLAlchemy engine
df.to_sql("table", engine_historic, if_exists="replace")
```
