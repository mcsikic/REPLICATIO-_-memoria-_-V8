@echo off
REM REPLICATIO memoria V7 - Windows Launch Script

echo ===============================================================
echo          REPLICATIO memoria V7 - Museum Protocol
echo ===============================================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python not found. Please install Python 3.8+
    pause
    exit /b 1
)

REM Check/create virtual environment
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies if needed
python -c "import flask" >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing dependencies...
    pip install -r requirements.txt
)

REM Create directories
if not exist "uploads" mkdir uploads
if not exist "outputs" mkdir outputs

REM Launch server
echo.
echo Starting server...
echo ---------------------------------------------------------------
echo   Access the interface at: http://localhost:8001
echo   Press Ctrl+C to stop
echo ---------------------------------------------------------------
echo.

python api\api_server.py