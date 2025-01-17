from flask import Blueprint, jsonify, request
import pandas as pd
import yfinance as yf
from sqlalchemy import create_engine
import sqlite3
<<<<<<< HEAD
import csv
from concurrent.futures import ThreadPoolExecutor

bp = Blueprint('historic', __name__)

# Database connection setup
=======

bp = Blueprint('historic', __name__)

>>>>>>> c59f462d7c84d3920cc7a13e2998b6e05ff25cb2
conn_historic = sqlite3.connect('historic_database.db', check_same_thread=False)
curs_historic = conn_historic.cursor()
engine_historic = create_engine('sqlite:///historic_database.db')

def table_exists_historic(conn_historic, table_name):
<<<<<<< HEAD
    """Check if a table exists in the database."""
=======
>>>>>>> c59f462d7c84d3920cc7a13e2998b6e05ff25cb2
    curs_historic = conn_historic.cursor()
    curs_historic.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
    return curs_historic.fetchone() is not None

def get_hist_data(table_name):
<<<<<<< HEAD
    """Fetch the latest 10 records from a table."""
=======
>>>>>>> c59f462d7c84d3920cc7a13e2998b6e05ff25cb2
    if not table_exists_historic(conn_historic, table_name):
        return [], []
    curs_historic.execute('SELECT * FROM "{}" ORDER BY Date DESC LIMIT 10'.format(table_name))
    data = curs_historic.fetchall()
    dates = []
    close = []
    for row in reversed(data):
        dates.append(row[0])
        close.append(row[4])
    return dates, close

def create_table_if_not_exists_historic(conn_historic, table_name):
<<<<<<< HEAD
    """Create a table if it doesn't already exist."""
=======
>>>>>>> c59f462d7c84d3920cc7a13e2998b6e05ff25cb2
    curs_historic = conn_historic.cursor()
    curs_historic.execute(f'''
        CREATE TABLE IF NOT EXISTS "{table_name}" (
            Date TEXT PRIMARY KEY,
            Open REAL NOT NULL,
            High REAL NOT NULL,
            Low REAL NOT NULL,
            Close REAL NOT NULL,
            "Adj Close" REAL NOT NULL,
            Volume INTEGER NOT NULL
        )
    ''')
    conn_historic.commit()

def insert_to_db_update_historic(table_name, currency_name):
<<<<<<< HEAD
    """Fetch and insert stock data into the database."""
    try:
        create_table_if_not_exists_historic(conn_historic, table_name)
        
        existing_data = pd.read_sql_query(f'SELECT * FROM "{table_name}"', conn_historic)
        stock_data = yf.download(tickers=currency_name, period="max")
        if stock_data.empty:
            print(f"No data found for {currency_name}")
            return
        
        stock_data = stock_data.reset_index()
        existing_data['Date'] = pd.to_datetime(existing_data['Date'], errors='coerce')
        stock_data['Date'] = pd.to_datetime(stock_data['Date'])
        
        merged_data = pd.concat([existing_data, stock_data], axis=0).drop_duplicates(subset=['Date']).sort_values(by='Date', ascending=False)
        merged_data.to_sql(table_name, engine_historic, if_exists='replace', index=False)
        print(f"Updated table {table_name} for currency {currency_name}")
    except Exception as e:
        print(f"Error updating {currency_name}: {e}")

@bp.route("/check_historic_update", methods=["GET"])
def check_historic_update():
    """Check the last update date for a specific table."""
=======
    try:
        create_table_if_not_exists_historic(conn_historic, table_name)
        
        data = pd.read_sql_query(f'SELECT * FROM "{table_name}"', conn_historic)
        stock = yf.download(tickers=currency_name, period="max")
        stock = stock.reset_index()
        
        # Ensure the Date column is of datetime type with the correct format
        data['Date'] = pd.to_datetime(data['Date'], errors='coerce')
        if 'Date' in stock.columns:
            stock['Date'] = pd.to_datetime(stock['Date'])
        
        # Exclude empty or all-NA entries before concatenation
        data = data.dropna(how='all')
        stock = stock.dropna(how='all')
        
        # Log the data before concatenation for debugging
        print(f"Data before concatenation: {data}")
        print(f"Stock before concatenation: {stock}")
        
        new_data = pd.concat([data, stock], axis=0)
        new_data.dropna(subset=['Date'], inplace=True)  # Drop rows where Date conversion failed
        new_data.drop_duplicates(subset=['Date'], inplace=True)
        new_data.sort_values(by=['Date'], ascending=False, inplace=True)
        
        # Log the new data for debugging
        print(f"Inserting new data into table {table_name}: {new_data}")
        
        new_data.to_sql(table_name, engine_historic, if_exists='replace', index=False)
    except KeyError as e:
        print(f"Error: {e}. Ticker {currency_name} not found.")
        return jsonify({'status': 'error', 'message': f'Ticker {currency_name} not found.'})

@bp.route("/check_historic_update", methods=["GET"])
def check_historic_update():
>>>>>>> c59f462d7c84d3920cc7a13e2998b6e05ff25cb2
    table_name = request.args.get('table_name', 'BTC_GBP')
    if not table_exists_historic(conn_historic, table_name):
        return jsonify({'last_update': None})
    curs_historic.execute('SELECT MAX(Date) FROM "{}"'.format(table_name))
    last_update = curs_historic.fetchone()[0]
    return jsonify({'last_update': last_update})

@bp.route('/get_updatethehistoricDB')
def get_updatethehistoricDB():
<<<<<<< HEAD
    """Update the historic database for all stocks listed in a CSV file."""
    try:
        with open('currency_list/us.csv', newline='') as csvfile:
            reader = csv.reader(csvfile)
            stock_list = [(row[0].replace('-', '_').replace('1', '_'), row[0]) for row in reader]
        
        with ThreadPoolExecutor(max_workers=7149) as executor:  # Adjust max_workers as needed
            executor.map(lambda stock: insert_to_db_update_historic(stock[0], stock[1]), stock_list)
        
        return jsonify({'status': 'success', 'redirect': '/'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

=======
    with open('currency_list/1.txt') as f:
        for line in f:
            table = line.strip().replace('-', '_').replace('1', '_')
            currency = line.strip()
            insert_to_db_update_historic(table_name=table, currency_name=currency)
    return jsonify({'status': 'success', 'redirect': '/'})
>>>>>>> c59f462d7c84d3920cc7a13e2998b6e05ff25cb2
