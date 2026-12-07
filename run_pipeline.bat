@echo off

cd /d "%~dp0"

".venv\Scripts\python.exe" scripts\pipeline.py

exit /b %errorlevel%