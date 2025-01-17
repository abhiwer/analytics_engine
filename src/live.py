from flask import Blueprint, jsonify, render_template, request
import pandas as pd
import yfinance as yf
from sqlalchemy import create_engine
import sqlite3
import utils  # Import the utils module
<<<<<<< HEAD
import csv  # Import csv module
=======
>>>>>>> c59f462d7c84d3920cc7a13e2998b6e05ff25cb2

bp = Blueprint('live', __name__)

conn_live = sqlite3.connect('live_database.db', check_same_thread=False)
curs_live = conn_live.cursor()
engine_live = create_engine('sqlite:///live_database.db')

def table_exists_live(conn_live, table_name):
    curs_live = conn_live.cursor()
    curs_live.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
    return curs_live.fetchone() is not None

def get_hist_data_live(table_name):
    if not table_exists_live(conn_live, table_name):
        return [], []
    curs_live.execute('SELECT * FROM "{}" ORDER BY Date DESC LIMIT 10'.format(table_name))
    data_live = curs_live.fetchall()
    dates_live = []
    close_live = []
    for row in reversed(data_live):
        dates_live.append(row[0])
        close_live.append(row[4])
    return dates_live, close_live

def create_table_if_not_exists_live(conn_live, table_name):
    curs_live = conn_live.cursor()
    curs_live.execute(f'''
        CREATE TABLE IF NOT EXISTS "{table_name}" (
            Date TEXT PRIMARY KEY,
            Open REAL NOT NULL,
            High REAL NOT NULL,
            Low REAL NOT NULL,
            Close REAL NOT NULL,
            Volume INTEGER NOT NULL,
            Dividends REAL NOT NULL,
            "Stock Splits" REAL NOT NULL
        )
    ''')
    conn_live.commit()

def insert_to_db_update_live(table_name, currency_name):
    try:
        create_table_if_not_exists_live(conn_live, table_name)
        
        stock = yf.Ticker(currency_name).history(period="1d", interval="1m")
        stock = stock.reset_index()
        
        # Ensure the Date column is of datetime type with the correct format
        if 'Datetime' in stock.columns:
            stock.rename(columns={'Datetime': 'Date'}, inplace=True)
        if 'Date' in stock.columns:
            stock['Date'] = pd.to_datetime(stock['Date'])
            stock['Date'] = stock['Date'].dt.strftime('%Y-%m-%d %H:%M:%S')
        
        # Exclude empty or all-NA entries before concatenation
        stock = stock.dropna(how='all')
        
        # Fetch existing dates from the database
        existing_dates = pd.read_sql_query(f'SELECT Date FROM "{table_name}"', conn_live)
        existing_dates['Date'] = pd.to_datetime(existing_dates['Date']).dt.strftime('%Y-%m-%d %H:%M:%S')
        
        # Filter out rows with dates that already exist in the database
        new_data = stock[~stock['Date'].isin(existing_dates['Date'])]
        
        # Log the stock data for debugging
        print(f"Stock data before insertion: {new_data}")
        
        if not new_data.empty:
            new_data.to_sql(table_name, engine_live, if_exists='append', index=False)
    except KeyError as e:
        print(f"Error: {e}. Ticker {currency_name} not found.")
        return jsonify({'status': 'error', 'message': f'Ticker {currency_name} not found.'})

def updater():
    while True:
<<<<<<< HEAD
        with open('currency_list/us.csv', newline='') as csvfile:
            reader = csv.reader(csvfile)
            for row in reader:
                table = row[0].replace('-', '_').replace('1', '_')
                currency = row[0]
=======
        with open('currency_list/1.txt') as f:
            for line in f:
                table = line.strip().replace('-', '_').replace('1', '_')
                currency = line.strip()
>>>>>>> c59f462d7c84d3920cc7a13e2998b6e05ff25cb2
                insert_to_db_update_live(table_name=table, currency_name=currency)
        return False

def live_price(table_name, currency_name):
    create_table_if_not_exists_live(conn_live, table_name)
    x = yf.Ticker(currency_name).history(period="1d", interval="1m")
    x.reset_index(inplace=True)
    if 'Datetime' in x.columns:
        x.rename(columns={'Datetime': 'Date'}, inplace=True)
    if 'Date' in x.columns:
        x['Date'] = pd.to_datetime(x['Date'])  # Ensure 'Date' is datetime
        x['Date'] = x['Date'].dt.strftime('%Y-%m-%d %H:%M:%S')
    
    # Fetch existing dates from the database
    existing_dates = pd.read_sql_query(f'SELECT Date FROM "{table_name}"', conn_live)
    existing_dates['Date'] = pd.to_datetime(existing_dates['Date']).dt.strftime('%Y-%m-%d %H:%M:%S')
    
    # Log the dates for debugging
    print(f"Existing dates in the database: {existing_dates['Date'].tolist()}")
    print(f"New data dates: {x['Date'].tolist()}")
    
    # Filter out rows with dates that already exist in the database
    new_data = x[~x['Date'].isin(existing_dates['Date'])]
    
    if not new_data.empty:
        try:
            new_data.to_sql(table_name, engine_live, if_exists='append', index=False, chunksize=1)
        except sqlite3.IntegrityError as e:
            print(f"IntegrityError: {e}. Duplicate entry found.")

def live_click(table, currency):
    return live_price(table_name=table, currency_name=currency)

@bp.route("/live", methods=["GET", "POST"])
def live():
    if request.method == "GET":
        dates_live, close_live = get_hist_data_live('BTC_GBP')
        return render_template('chart.html', data=close_live, labels=dates_live, table_name='BTC_GBP', title='Live Data', header='Live Data Chart', form_action='/live', currencies=utils.get_currencies().json['currencies'])
    elif request.method == "POST":
        table_live = request.form.get('currency')
        table_live = table_live.replace('-', '_')
        dates_live, close_live = get_hist_data_live(table_live)
        live_click(table_live, table_live.replace('_', '-')) # Live_click will fetch the live data and insert into the database
        return render_template('chart.html', data=close_live, labels=dates_live, table_name=table_live, title='Live Data', header='Live Data Chart', form_action='/live', currencies=utils.get_currencies().json['currencies'])

@bp.route('/get_updatetheliveDB')
def get_updatetheliveDB():
    updater()
    return jsonify({'status': 'success', 'redirect': '/'})
