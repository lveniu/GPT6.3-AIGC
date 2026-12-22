@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>&1
if errorlevel 1 goto fallback
py -3 -m venv .venv || exit /b 1
goto install
:fallback
python -m venv .venv || exit /b 1
:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt || exit /b 1
".venv\Scripts\python.exe" scripts\build.py || exit /b 1
echo Ready: dist\MediaDownloader-DLL.exe
