<<<<<<< HEAD
from flask import Flask, render_template, request, jsonify, send_from_directory, redirect, url_for
import os

app = Flask(__name__)

# Import routes and functions
import historic_old
import live
import onlylive
import utils

# Register blueprints or routes
app.register_blueprint(historic_old.bp)
app.register_blueprint(live.bp)
app.register_blueprint(onlylive.bp)
app.register_blueprint(utils.bp)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        dates, close = historic_old.get_hist_data(table_name='BTC_GBP')
        return render_template('chart.html', data=close, labels=dates, table_name='BTC_GBP', title='Historic Data', header='Historic Data Chart', form_action='/', currencies=utils.get_currencies().json['currencies'])
    elif request.method == "POST":
        currency = request.form.get('currency')
        return redirect(url_for('currency_data', currency=currency))

@app.route("/<currency>", methods=["GET"])
def currency_data(currency):
    table = currency.replace('-', '_')
    dates, close = historic_old.get_hist_data(table_name=table)
    return render_template('chart.html', data=close, labels=dates, table_name=table, title='Historic Data', header='Historic Data Chart', form_action='/', currencies=utils.get_currencies().json['currencies'])

@app.route('/favicon.ico')
def favicon():
    return send_from_directory(os.path.join(app.root_path, 'static'), 'favicon.ico', mimetype='image/vnd.microsoft.icon')

if __name__ == "__main__":
=======
from flask import Flask, render_template, request, jsonify, send_from_directory
import os

def create_app():
    app = Flask(__name__)

    # Import routes and functions
    import historic
    import live
    import onlylive
    import utils

    # Register blueprints or routes
    app.register_blueprint(historic.bp)
    app.register_blueprint(live.bp)
    app.register_blueprint(onlylive.bp)
    app.register_blueprint(utils.bp)

    @app.route("/", methods=["GET", "POST"])
    def index():
        if request.method == "GET":
            dates, close = historic.get_hist_data(table_name='BTC_GBP')
            return render_template('chart.html', data=close, labels=dates, table_name='BTC_GBP', title='Historic Data', header='Historic Data Chart', form_action='/', currencies=utils.get_currencies().json['currencies'])
        elif request.method == "POST":
            table = request.form.get('currency')
            if table:
                table = table.replace('-', '_')
                dates, close = historic.get_hist_data(table_name=table)
                return render_template('chart.html', data=close, labels=dates, table_name=table, title='Historic Data', header='Historic Data Chart', form_action='/', currencies=utils.get_currencies().json['currencies'])
            else:
                return jsonify({'status': 'error', 'message': 'Currency not provided'}), 400

    @app.route('/favicon.ico')
    def favicon():
        return send_from_directory(os.path.join(app.root_path, 'static'), 'favicon.ico', mimetype='image/vnd.microsoft.icon')

    return app

if __name__ == "__main__":
    app = create_app()
>>>>>>> c59f462d7c84d3920cc7a13e2998b6e05ff25cb2
    app.run(debug=True, host='0.0.0.0', port=5000)