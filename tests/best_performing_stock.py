import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta

def analyze_stock_performance(tickers):
    # Get today and yesterday's dates
    end_date = datetime.now()
    start_date = end_date - timedelta(days=2)  # Get 2 days to ensure we have last trading day
    
    # Create empty dataframe for results
    results = pd.DataFrame(columns=['Ticker', 'Previous_Close', 'Current_Close', 'Percent_Change'])
    
    for ticker in tickers:
        try:
            # Download stock data
            stock = yf.download(ticker, start=start_date, end=end_date, progress=False)
            
            if stock.empty:
                print(f"No data available for {ticker}")
                continue
                
            if len(stock) >= 2:
                # Get last two closing prices
                previous_close = stock['Close'].iloc[-2]
                current_close = stock['Close'].iloc[-1]
                
                # Calculate percent change
                percent_change = ((current_close - previous_close) / previous_close) * 100
                
                # Add to results
                new_row = {
                    'Ticker': ticker,
                    'Previous_Close': round(previous_close, 2),
                    'Current_Close': round(current_close, 2),
                    'Percent_Change': round(percent_change, 2)
                }
                results = pd.concat([results, pd.DataFrame([new_row])], ignore_index=True)
                
        except Exception as e:
            print(f"Error processing {ticker}: {str(e)}")
    
    # Sort by percent change in descending order
    results = results.sort_values('Percent_Change', ascending=False)
    return results

# Example usage
if __name__ == "__main__":
    # Example list of stock tickers
    # stock_tickers = ['BTC-GBP', 'ETH-GBP']
    # Read stock tickers from file
    with open('currency_list/1.txt', 'r') as file:
        stock_tickers = [line.strip() for line in file]
        print(stock_tickers)
    
    # Get performance table
    performance_table = analyze_stock_performance(stock_tickers)
    
    # Display results
    print("\nStock Performance Analysis:")
    print(performance_table.to_string(index=False))