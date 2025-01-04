import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta

def analyze_stock_performance(tickers):
    # Get end date (now) and calculate start date for 1 minute
    end_date = datetime.now()
    start_date = end_date - timedelta(minutes=5)
    
    # Create empty dataframe for results
    results = pd.DataFrame(columns=['Ticker', 'Start_Price', 'Current_Price', 'Percent_Change'])
    
    for ticker in tickers:
        try:
            # Download stock data with 1-minute intervals
            stock = yf.download(ticker, start=start_date, end=end_date, interval='1m')
            
            if stock.empty:
                print(f"No data available for {ticker}")
                continue
            
            if len(stock) >= 2:
                # Get first and last prices in the period
                start_price = stock['Close'].iloc[0]
                current_price = stock['Close'].iloc[-1]
                
                # Calculate percent change
                percent_change = ((current_price - start_price) / start_price) * 100
                
                # Add to results
                new_row = {
                    'Ticker': ticker,
                    'Start_Price': round(start_price, 2),
                    'Current_Price': round(current_price, 2),
                    'Percent_Change': round(percent_change, 2)
                }
                results = pd.concat([results, pd.DataFrame([new_row])], ignore_index=True)
                
        except Exception as e:
            print(f"Error processing {ticker}: {str(e)}")
    
    # Sort by percent change in descending order
    return results.sort_values('Percent_Change', ascending=False)

# Example usage
if __name__ == "__main__":
    # Read stock tickers from file
    with open('currency_list/1.txt', 'r') as file:
        stock_tickers = [line.strip() for line in file]
    
    print("\nStock Performance Analysis for the past 1 minute:")
    performance_table = analyze_stock_performance(stock_tickers)
    print(performance_table.to_string(index=False))
