#!/usr/bin/env powershell

# Smart Factory Lite - Automated GitHub Publishing Script
# Run this AFTER creating the repository on GitHub.com

Write-Host ""
Write-Host "🚀 Smart Factory Lite - GitHub Publishing" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# Check if we're in a git repository
if (-not (Test-Path ".git")) {
    Write-Host "❌ Error: Not in a git repository!" -ForegroundColor Red
    Write-Host "Please run this script from the smart-factory-lite directory." -ForegroundColor Yellow
    exit 1
}

# Check git status
Write-Host "📋 Checking git status..." -ForegroundColor Yellow
$gitStatus = git status --porcelain
if ($gitStatus) {
    Write-Host "📝 Committing latest changes..." -ForegroundColor Yellow
    git add .
    git commit -m "Final updates before GitHub publication"
}

# Push to GitHub
Write-Host "🚀 Pushing to GitHub..." -ForegroundColor Yellow
Write-Host ""

try {
    $pushResult = git push -u origin main 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ SUCCESS! Smart Factory Lite published to GitHub!" -ForegroundColor Green
        Write-Host ""
        Write-Host "🌐 Repository URL: https://github.com/BeGoodAde/Smart-Factory-Lite" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "📊 What you published:" -ForegroundColor White
        Write-Host "  ✅ Complete Industrial IoT Platform" -ForegroundColor Green
        Write-Host "  ✅ PLC Simulator (Modbus TCP)" -ForegroundColor Green
        Write-Host "  ✅ Edge Gateway (MQTT)" -ForegroundColor Green
        Write-Host "  ✅ MCP Server (FastAPI + AI)" -ForegroundColor Green
        Write-Host "  ✅ Integration Testing Suite" -ForegroundColor Green
        Write-Host "  ✅ Docker Deployment" -ForegroundColor Green
        Write-Host "  ✅ Complete Documentation" -ForegroundColor Green
        Write-Host ""
        Write-Host "🎯 Next steps:" -ForegroundColor Yellow
        Write-Host "  1. Add repository topics on GitHub" -ForegroundColor White
        Write-Host "  2. Update README with screenshots" -ForegroundColor White
        Write-Host "  3. Share your professional IoT platform!" -ForegroundColor White
        Write-Host ""
    } else {
        Write-Host "❌ Push failed. Error details:" -ForegroundColor Red
        Write-Host $pushResult -ForegroundColor Red
        Write-Host ""
        Write-Host "💡 Make sure you created the repository on GitHub first:" -ForegroundColor Yellow
        Write-Host "   https://github.com/new" -ForegroundColor Cyan
        Write-Host "   Repository name: Smart-Factory-Lite" -ForegroundColor Cyan
    }
} catch {
    Write-Host "❌ Error pushing to GitHub: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "Press any key to continue..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
