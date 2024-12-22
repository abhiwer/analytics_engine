import sqlite3
from sqlalchemy import create_engine

conn_historic = sqlite3.connect('historic_database.db', check_same_thread=False)
conn_live = sqlite3.connect('live_database.db', check_same_thread=False)
engine_historic = create_engine('sqlite:///historic_database.db')
engine_live = create_engine('sqlite:///live_database.db')

def table_exists(conn, table_name):
    curs = conn.cursor()
    curs.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
    return curs.fetchone() is not None

def create_table_if_not_exists_historic(conn, table_name):
    curs = conn.cursor()
    curs.execute(f'''
        CREATE TABLE IF NOT EXISTS "{table_name}" (
            Date TEXT PRIMARY KEY,
            Open REAL NOT NULL,
            High REAL NOT NULL,
            Low REAL NOT NULL,
            Close REAL NOT NULL,
            Adj_Close REAL NOT NULL,
            Volume INTEGER NOT NULL
        )
    ''')
    conn.commit()

def create_table_if_not_exists_live(conn, table_name):
    curs = conn.cursor()
    curs.execute(f'''
        CREATE TABLE IF NOT EXISTS "{table_name}" (
            Date TEXT PRIMARY KEY,
            Open REAL NOT NULL,
            High REAL NOT NULL,
            Low REAL NOT NULL,
            Close REAL NOT NULL,
            Volume INTEGER NOT NULL,
            Dividends REAL NOT NULL,
            Stock_Splits REAL NOT NULL
        )
    ''')
    conn.commit()
