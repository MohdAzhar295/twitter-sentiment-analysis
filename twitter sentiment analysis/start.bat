@echo off
setlocal enabledelayedexpansion

REM Start script for "twitter sentiment analysis"
REM - Default: launches Streamlit UI (app.py)
REM - Optional: run CLI via: start.bat cli "<topic>" [-n 100] [-s all|hackernews|lemmy|twitter]

cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python not found on PATH. Install Python 3.10+ and try again.
  exit /b 1
)

REM Create venv if missing
if not exist ".venv\Scripts\python.exe" (
  echo [INFO] Creating virtual environment in .venv ...
  python -m venv ".venv"
  if errorlevel 1 exit /b 1
)

REM Activate venv (cmd/batch activation)
call ".venv\Scripts\activate.bat"
if errorlevel 1 (
  echo [ERROR] Failed to activate .venv
  exit /b 1
)

REM Ensure dependencies are installed (quick check based on requirements timestamp)
set "REQ=requirements.txt"
set "STAMP=.venv\.requirements_installed.stamp"

if exist "%REQ%" (
  if not exist "%STAMP%" (
    set "NEED_INSTALL=1"
  ) else (
    set "NEED_INSTALL="
    for %%A in ("%REQ%") do set "REQ_TS=%%~tA"
    for %%A in ("%STAMP%") do set "STAMP_TS=%%~tA"
    if "!REQ_TS!" gtr "!STAMP_TS!" set "NEED_INSTALL=1"
  )

  if defined NEED_INSTALL (
    echo [INFO] Installing/updating dependencies from %REQ% ...
    python -m pip install --upgrade pip
    if errorlevel 1 exit /b 1
    pip install -r "%REQ%"
    if errorlevel 1 exit /b 1
    type nul > "%STAMP%"
  )
)

REM Choose what to run
if /i "%~1"=="cli" (
  shift
  if "%~1"=="" (
    echo Usage: start.bat cli "your topic" [-n 100] [-s all^|hackernews^|lemmy^|twitter]
    exit /b 2
  )
  python "main.py" %*
  exit /b %errorlevel%
)

REM Default: Streamlit UI on fixed port 8501 (avoids clashes with other apps)
echo [INFO] Starting Streamlit app on http://127.0.0.1:8501 ...
python -m streamlit run "app.py" --server.port 8501 --server.address 127.0.0.1

