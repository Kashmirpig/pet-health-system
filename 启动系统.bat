@echo off
title Pet Health System

echo ============================================
echo   Pet Health Management System
echo ============================================
echo.

echo [1/3] Starting MySQL...
if exist "C:\Users\zhang\mysql-data\*.pid" del /f "C:\Users\zhang\mysql-data\*.pid" >nul 2>&1

:: Check if MySQL is already running
tasklist /fi "imagename eq mysqld.exe" 2>nul | find /i "mysqld.exe" >nul
if %errorlevel% equ 0 (
    echo        MySQL already running.
) else (
    powershell -Command "Start-Process -FilePath 'C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe' -ArgumentList '--defaults-file=C:\Users\zhang\mysql.ini' -WindowStyle Hidden" 2>nul
    echo        Waiting for MySQL port...
    python wait_mysql.py
    if %errorlevel% neq 0 (
        echo        ERROR: MySQL failed to start!
        pause
        exit /b 1
    )
)
echo        MySQL ready.

echo [2/3] Checking dependencies...
pip install -r requirements.txt -q 2>nul
echo        Done.

echo [3/3] Starting Flask...
start http://127.0.0.1:5000
cd /d C:\Users\zhang\Desktop\pet-health-system
python app.py
pause
