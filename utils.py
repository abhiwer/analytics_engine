from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
import csv

bp = Blueprint('utils', __name__)

@bp.route('/get_dates')
def get_dates():
    days = request.args.get('days', type=int)
    if days is None:
        days = 30  # Default value if 'days' parameter is not provided
    dates = []
    for i in range(days):
        date = datetime.now() - timedelta(days=i)
        dates.append(date.strftime("%Y-%m-%d"))
    return jsonify({'date_range': dates})

@bp.route('/get_currencies')
def get_currencies():
    currencies = []
    with open('currency_list/us.csv', newline='') as csvfile:
        reader = csv.reader(csvfile)
        for row in reader:
            currencies.append(row[0])
    return jsonify(currencies=currencies)

