@echo off
cd /d "%~dp0"

net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Run as Administrator.
    pause
    exit /b 1
)

REM NOTE:
REM Do not launch legacy dashboard here. The functional launcher below
REM starts winsec_dashboard_ultimate.py with full sidebar/settings support.
echo.
echo ========================================
echo    WinSec-Agent Launcher v1.0
echo    FUNCTIONAL SECURITY SCANNER
echo ========================================
echo.

REM Check for Administrator privileges
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Not running as Administrator!
    echo.
    echo This application requires Administrator privileges for:
    echo   - Running security scans
    echo   - Applying security fixes
    echo   - Modifying system settings
    echo.
    echo Please right-click this file and select "Run as administrator"
    echo.
    pause
    exit /b 1
)

echo [OK] Running with Administrator privileges
echo.

REM Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.13+ from https://www.python.org/
    pause
    exit /b 1
)

echo [OK] Python detected
python --version
echo.

REM Check Python version compatibility
if exist "check_python.py" (
    python check_python.py
    if errorlevel 1 (
        pause
        exit /b 1
    )
)

REM Check if PowerShell scripts exist
if not exist "scan.ps1" (
    echo [ERROR] scan.ps1 not found!
    echo Please ensure all files are in the same directory.
    pause
    exit /b 1
)

if not exist "fix.ps1" (
    echo [ERROR] fix.ps1 not found!
    echo Please ensure all files are in the same directory.
    pause
    exit /b 1
)

echo [OK] PowerShell scripts found
echo.

REM Set PowerShell execution policy for current process
echo [INFO] Setting PowerShell execution policy...
powershell.exe -Command "Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force"
echo.

REM Create virtual environment if it doesn't exist
if not exist "venv\" (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created
)

REM Activate virtual environment
echo [INFO] Activating virtual environment...
call venv\Scripts\activate.bat

REM Check and install dependencies
pip show streamlit >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing dependencies...
    echo This may take a few minutes...
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies
        pause
        exit /b 1
    )
    echo [OK] Dependencies installed
) else (
    echo [OK] Dependencies already installed
)

echo.
echo ========================================
echo    Starting WinSec-Agent Dashboard
echo ========================================
echo.
echo [IMPORTANT] Running Functional Security Scanner
echo.
echo Features available:
echo   ✓ Real Windows security scanning
echo   ✓ PowerShell-based detection
echo   ✓ Automated security fixes
echo   ✓ Live system analysis
echo.
echo Dashboard URL: http://localhost:8501
echo.
echo Press Ctrl+C to stop the dashboard
echo.
echo ========================================
echo.

REM Launch Streamlit with functional dashboard
streamlit run winsec_dashboard_ultimate.py --server.headless true --server.port 8501

REM Handle exit
if errorlevel 1 (
    echo.
    echo [ERROR] Dashboard encountered an error
    echo Check the error message above for details
    pause
)
