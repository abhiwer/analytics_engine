import pandas as pd
import yfinance as yf
import json
from datetime import datetime, timedelta

if __name__ == "__main__":
    # Read stock tickers from file
    try:
        with open('jupyter/10_200B.csv', 'r') as file:
            stock_tickers = [line.strip() for line in file]
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON: {e}")
        stock_tickers = []
    except Exception as e:
        print(f"Error reading file: {e}")
        stock_tickers = []
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=3)
    
    # Create empty list to store successful downloads
    successful_data = []
    failed_downloads = []

    df = yf.download(tickers=stock_tickers, start=start_date, end=end_date, progress=False, period='1d', interval='1m', group_by='ticker', show_errors=False)
    # df.to_csv('stock_data.csv')
    df.to_json('stock_data_10_200B.json')

    # Log failed downloads
    if failed_downloads:
        print(f"\nFailed downloads: {len(failed_downloads)}")
        with open('failed_downloads.txt', 'w') as f:
            for ticker, error in failed_downloads:
                f.write(f"{ticker}: {error}\n")
