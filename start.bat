@echo off
setlocal
cd /d "%~dp0"
if "%PORT%"=="" set PORT=8770
set URL=http://127.0.0.1:%PORT%/

if not exist ".venv\Scripts\python.exe" (
    echo Setting up Python environment...
    where uv >nul 2>nul
    if %errorlevel%==0 (
        uv venv .venv --python 3.12 || exit /b 1
        uv pip install --python .venv\Scripts\python.exe -r requirements.txt || exit /b 1
    ) else (
        where python >nul 2>nul
        if %errorlevel%==0 (
            python -m venv .venv || exit /b 1
        ) else (
            py -3 -m venv .venv || (
                echo Error: Python 3.10+ or uv is required. Install Python from https://python.org
                pause
                exit /b 1
            )
        )
        .venv\Scripts\python.exe -m pip install --upgrade pip || exit /b 1
        .venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
    )
)

start "" "%URL%"
set PYTHONUTF8=1
.venv\Scripts\python.exe app\server.py
