@echo off
title HireDesk - AI Agent HR System
cd /d "%~dp0"

echo.
echo ==========================================
echo   HireDesk - AI Agent HR System
echo ==========================================
echo.
echo Starting FastAPI backend on port 8000...
start "HireDesk Backend" cmd /c "cd backend && python -m uvicorn mcp.server:app --host 127.0.0.1 --port 8000"

echo Starting React UI on port 3000...
cd frontend
start "HireDesk UI" cmd /c "npm run dev"
cd ..

echo.
echo ==========================================
echo   Backend: http://localhost:8000/docs
echo   UI:      http://localhost:3000
echo ==========================================
echo.
echo Press any key to open the UI in browser...
pause >nul
start http://localhost:3000
