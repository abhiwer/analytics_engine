#!/bin/bash

# Install Python dependencies
python -m pip install --upgrade pip
python -m pip install flake8 pytest pytest-cov
python -m pip install -r requirements.txt

# Install PostgreSQL
sudo apt-get update
sudo apt-get install -y postgresql postgresql-contrib

# Create PostgreSQL database and user
sudo -u postgres psql -c "CREATE USER postgre_user WITH PASSWORD postgre_pass;"
sudo -u postgres psql -c "ALTER USER postgre_user CREATEDB;"
