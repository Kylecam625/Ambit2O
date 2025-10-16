#!/bin/bash

# Ambit 2.0 Run Script

echo "Starting Ambit 2.0..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Creating..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "Error: .env file not found!"
    echo "Please copy .env.example to .env and fill in your API keys."
    exit 1
fi

# Install/update dependencies
echo "Checking dependencies..."
pip install -q -r requirements.txt

# Create data directories
mkdir -p data/users
mkdir -p data/models

# Run application
echo "Launching Ambit 2.0..."
python main.py

# Deactivate virtual environment on exit
deactivate

