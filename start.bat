@echo off
REM Speed Reader - quick start (Windows)
setlocal

REM Move to the directory this script lives in
cd /d "%~dp0"

echo Checking dependencies...
pip install -q -r requirements.txt
if errorlevel 1 (
    echo.
    echo Failed to install dependencies. Make sure Python and pip are installed
    echo and available on your PATH, then run this script again.
    pause
    exit /b 1
)

echo Opening http://localhost:5050 ...
REM Open the browser after a short delay so the server has time to start
start "" /b cmd /c "timeout /t 2 /nobreak >nul && start http://localhost:5050"

python SpeedReader.py

endlocal
