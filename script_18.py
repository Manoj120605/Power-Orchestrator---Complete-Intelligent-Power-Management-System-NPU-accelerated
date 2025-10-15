# Create Windows batch file to run the orchestrator
batch_content = '''@echo off
REM Power Orchestrator - Windows Batch Launcher
REM Run with administrator privileges for full functionality

echo ================================================================
echo Power Orchestrator - Intelligent Power Management System
echo ================================================================
echo.

REM Check if running as administrator
net session >nul 2>&1
if %errorLevel% == 0 (
    echo Running with Administrator privileges - Full functionality enabled
    echo.
) else (
    echo WARNING: Not running as Administrator
    echo Some features may be limited. For full functionality:
    echo 1. Right-click this file
    echo 2. Select "Run as administrator"
    echo.
    pause
)

REM Check if Python is installed
python --version >nul 2>&1
if %errorLevel% == 0 (
    echo Python detected - Version:
    python --version
    echo.
) else (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://python.org
    echo.
    pause
    exit /b 1
)

REM Check if the main script exists
if exist "power_orchestrator\\main.py" (
    echo Power Orchestrator files found
    echo.
) else (
    echo ERROR: Power Orchestrator files not found
    echo Please ensure you are running this from the correct directory
    echo.
    pause
    exit /b 1
)

REM Try to install dependencies if requirements.txt exists
if exist "power_orchestrator\\requirements.txt" (
    echo Checking dependencies...
    python -m pip install -r power_orchestrator\\requirements.txt --quiet
    if %errorLevel% == 0 (
        echo Dependencies checked successfully
        echo.
    ) else (
        echo WARNING: Some dependencies may not be installed
        echo You can manually install them with:
        echo pip install -r power_orchestrator\\requirements.txt
        echo.
    )
)

REM Start Power Orchestrator
echo Starting Power Orchestrator...
echo Press Ctrl+C to stop
echo.

cd power_orchestrator
python main.py

REM Handle exit
echo.
echo Power Orchestrator has stopped.
echo.
pause
'''

with open("run_orchestrator.bat", "w") as f:
    f.write(batch_content)

print("Windows batch file created!")