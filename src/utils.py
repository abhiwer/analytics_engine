from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta
import csv
import json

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
    try:
        with open('currency_list/us.csv', 'r') as file:
            currencies = [line.strip() for line in file]
        return jsonify({'currencies': currencies})
    except FileNotFoundError:
        return jsonify({'error': 'File not found'}), 404
    except json.JSONDecodeError as e:
        return jsonify({'error': f'JSON decode error: {e}'}), 400

