from flask import Blueprint, render_template, request
import pandas as pd
import yfinance as yf
import utils  # Import the utils module

bp = Blueprint('onlylive', __name__)

def get_last_10_data(currency):
    table_name = currency.replace('-', '_')
    x = yf.Ticker(currency).history(period="1d", interval="1m")
    if x.empty:
        return [], []
    x.reset_index(inplace=True)
    if 'Datetime' in x.columns:
        x.rename(columns={'Datetime': 'Date'}, inplace=True)
    if 'Date' in x.columns:
        x['Date'] = pd.to_datetime(x['Date'])  # Ensure 'Date' is datetime
        x['Date'] = x['Date'].dt.strftime('%Y-%m-%d %H:%M:%S')
    dates = x['Date'].tolist()[-10:]
    close = x['Close'].tolist()[-10:]
    return dates, close

@bp.route("/onlylive", methods=["GET", "POST"])
def onlylive():
    if request.method == "GET":
        dates_live, close_live = get_last_10_data('BTC-GBP')
        return render_template('chart.html', data=close_live, labels=dates_live, table_name='BTC-GBP', title='Only Live Data', header='Only Live Data Chart', form_action='/onlylive', currencies=utils.get_currencies().json['currencies'])
    elif request.method == "POST":
        table_live = request.form.get('currency')
        dates_live, close_live = get_last_10_data(table_live)
        return render_template('chart.html', data=close_live, labels=dates_live, table_name=table_live, title='Only Live Data', header='Only Live Data Chart', form_action='/onlylive', currencies=utils.get_currencies().json['currencies'])
