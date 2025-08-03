@echo off
echo.
echo ========================================
echo   Smart Factory Lite - GitHub Publisher
echo ========================================
echo.

echo Creating repository "smart-factory-lite" on GitHub...
echo.
echo Please fill in the GitHub form with:
echo   Repository name: smart-factory-lite
echo   Description: Complete Industrial IoT Platform with PLC Simulation, Edge Gateway, and AI-Integrated MCP Server
echo   Visibility: Public
echo   Initialize: Leave all unchecked
echo.

pause
echo.
echo Pushing Smart Factory Lite to GitHub...
git push -u origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo   SUCCESS! Smart Factory Lite Published!
    echo ========================================
    echo.
    echo Repository URL: https://github.com/BeGoodAde/smart-factory-lite
    echo.
    echo What you published:
    echo   - Complete Industrial IoT Platform
    echo   - PLC Simulator (Modbus TCP)
    echo   - Edge Gateway (MQTT)
    echo   - MCP Server (FastAPI + AI)
    echo   - Integration Testing Suite
    echo   - Docker Deployment
    echo   - Complete Documentation
    echo.
    echo Your professional IoT platform is now live!
) else (
    echo.
    echo Error: Push failed. Please ensure:
    echo   1. Repository was created on GitHub
    echo   2. Repository name is exactly "smart-factory-lite"
    echo   3. Repository is public and empty
)

echo.
pause
