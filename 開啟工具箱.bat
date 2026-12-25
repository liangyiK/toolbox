@echo off
cd /d "%~dp0"
title Toolbox
where python >nul 2>nul || (echo Python is required: https://www.python.org/downloads/ & pause & exit /b 1)
python -I server.py
if errorlevel 1 pause
