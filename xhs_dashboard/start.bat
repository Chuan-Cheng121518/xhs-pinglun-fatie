@echo off
cd /d "%~dp0backend"
echo ================================
echo   XHS Dashboard
echo   小红书自动化工具站
echo ================================
echo.
echo Starting server at http://127.0.0.1:8000
echo Press Ctrl+C to stop
echo.
uvicorn main:app --host 127.0.0.1 --port 8000
pause
