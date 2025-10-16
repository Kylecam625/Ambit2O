@echo off
REM Ambit 2.0 Run Script for Windows

echo Starting Ambit 2.0...

REM Check if virtual environment exists
if not exist "venv" (
    echo Virtual environment not found. Creating...
    python -m venv venv
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check if .env exists
if not exist ".env" (
    echo Error: .env file not found!
    echo Please copy .env.example to .env and fill in your API keys.
    exit /b 1
)

REM Install/update dependencies
echo Checking dependencies...
pip install -q -r requirements.txt

REM Create data directories
if not exist "data\users" mkdir data\users
if not exist "data\models" mkdir data\models

REM Run application
echo Launching Ambit 2.0...
python main.py

REM Deactivate virtual environment on exit
deactivate

