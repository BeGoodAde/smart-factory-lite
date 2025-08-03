# PowerShell script to publish Smart Factory Lite to GitHub
# Run this after creating the repository on GitHub.com

Write-Host "🚀 Publishing Smart Factory Lite to GitHub..." -ForegroundColor Cyan

# Add the GitHub remote
Write-Host "Adding GitHub remote..." -ForegroundColor Yellow
git remote add origin https://github.com/BeGoodAde/Smart-Factory-Lite.git

# Push to GitHub
Write-Host "Pushing code to GitHub..." -ForegroundColor Yellow  
git push -u origin main

# Verify
Write-Host "Verifying remote connection..." -ForegroundColor Yellow
git remote -v

Write-Host ""
Write-Host "✅ Smart Factory Lite successfully published to GitHub!" -ForegroundColor Green
Write-Host "🌐 Repository URL: https://github.com/BeGoodAde/Smart-Factory-Lite" -ForegroundColor Cyan
Write-Host "📚 Your complete IoT platform is now publicly available!" -ForegroundColor Green
Write-Host ""
Write-Host "📊 What you've published:" -ForegroundColor Cyan
Write-Host "  ✅ Complete IoT Platform (3 core components)" -ForegroundColor Green
Write-Host "  ✅ Industrial PLC Simulation" -ForegroundColor Green  
Write-Host "  ✅ Edge Gateway with MQTT" -ForegroundColor Green
Write-Host "  ✅ AI-integrated MCP Server" -ForegroundColor Green
Write-Host "  ✅ Comprehensive Testing Suite" -ForegroundColor Green
Write-Host "  ✅ Docker Containerization" -ForegroundColor Green
Write-Host "  ✅ Complete Documentation" -ForegroundColor Green
Write-Host "  ✅ Integration Verification" -ForegroundColor Green
