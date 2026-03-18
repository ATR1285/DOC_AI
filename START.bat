@echo off
title DocAI — Setup Check
color 0A

echo.
echo  ============================================================
echo    DocAI — Pre-Flight Check
echo  ============================================================
echo.

set "PYTHON=backend\venv\Scripts\python.exe"

REM Check if venv exists, if so use it
if exist "%PYTHON%" (
    echo   ✓ Found local virtual environment (Python 3.12)
) else (
    REM ── Check Real Python (not Microsoft Store stub) ───────────────
    echo Checking Python...
    py -3.12 --version >nul 2>&1
    if %errorlevel% equ 0 (
        for /f "tokens=*" %%v in ('py -3.12 --version 2^>^&1') do echo   ✓ %%v  [found via py launcher]
        set "PYTHON=py -3.12"
    ) else (
        py -3 --version >nul 2>&1
        if %errorlevel% equ 0 (
            for /f "tokens=*" %%v in ('py -3 --version 2^>^&1') do echo   ✓ %%v  [found via py launcher]
            set "PYTHON=py -3"
        ) else (
            python3 --version >nul 2>&1
            if %errorlevel% equ 0 (
                for /f "tokens=*" %%v in ('python3 --version 2^>^&1') do echo   ✓ %%v
                set "PYTHON=python3"
            ) else (
                echo   ✗ Python NOT installed ^(Windows Store stub doesn't count^)
                echo     → Download: https://www.python.org/downloads/
                echo     → Install for All Users, check "Add to PATH"
                set "MISSING=1"
            )
        )
    )
)


REM ── Check Node.js ──────────────────────────────────────────────
echo Checking Node.js...
node --version >nul 2>&1
if %errorlevel% equ 0 (
    for /f "tokens=*" %%v in ('node --version 2^>^&1') do echo   ✓ Node.js %%v
) else (
    echo   ✗ Node.js NOT installed
    echo     → Download: https://nodejs.org  ^(LTS version^)
    set "MISSING=1"
)

if "%MISSING%"=="1" (
    echo.
    echo  ┌─────────────────────────────────────────────────────┐
    echo  │  INSTALL REQUIRED TOOLS FIRST — see above links     │
    echo  │  After installing, RESTART this terminal and retry  │
    echo  └─────────────────────────────────────────────────────┘
    echo.
    pause
    exit /b 1
)

echo.
echo  All prerequisites found! Proceeding with setup...
echo.

REM ── Check for Groq API key ─────────────────────────────────────
findstr /i "GROQ_API_KEY=your_groq_key_here" "%~dp0.env" >nul 2>&1
if %errorlevel% equ 0 (
    echo  ┌─────────────────────────────────────────────────────┐
    echo  │  ACTION NEEDED: Set your GROQ_API_KEY in .env       │
    echo  │  1. Open: %~dp0.env
    echo  │  2. Replace  your_groq_key_here  with your key      │
    echo  │  3. Get free key: https://console.groq.com          │
    echo  └─────────────────────────────────────────────────────┘
    echo.
    pause
)

REM ── Install Python backend ─────────────────────────────────────
echo [1/3] Installing Python packages (first run takes ~2 min)...
cd /d "%~dp0backend"
%PYTHON% -m pip install --upgrade pip --quiet
%PYTHON% -m pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo [ERROR] pip install failed.
    pause
    exit /b 1
)
echo       Done.

REM ── Install Node frontend ──────────────────────────────────────
echo [2/3] Installing frontend packages (first run takes ~1 min)...
cd /d "%~dp0frontend"
call npm install --silent
if %errorlevel% neq 0 (
    echo [ERROR] npm install failed.
    pause
    exit /b 1
)
echo       Done.

REM ── Start both services ────────────────────────────────────────
echo [3/3] Starting services...
echo.
echo  ┌─────────────────────────────────────────────────────┐
echo  │  Backend API  :  http://localhost:8000/docs         │
echo  │  Frontend     :  http://localhost:5173              │
echo  │                                                     │
echo  │  Login: admin@agentic.ai / admin123                 │
echo  └─────────────────────────────────────────────────────┘
echo.

cd /d "%~dp0backend"
start "DocAI Backend (API)" cmd /k "%PYTHON% run_local.py"

timeout /t 3 /nobreak >nul

cd /d "%~dp0frontend"
start "DocAI Frontend (UI)" cmd /k "npm.cmd run dev"


echo  Both windows started. Wait ~10 seconds then open:
echo  http://localhost:5173
echo.
pause
