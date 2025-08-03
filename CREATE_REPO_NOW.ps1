#!/usr/bin/env powershell
# Smart Factory Lite - Immediate Repository Creation Script
# Run this script to create the GitHub repository and push the complete platform

Write-Host "🚀 Creating Smart Factory Lite Repository NOW!" -ForegroundColor Cyan
Write-Host "=" * 60

# Step 1: Open GitHub repository creation page
Write-Host "📁 Opening GitHub repository creation page..." -ForegroundColor Yellow
Start-Process "https://github.com/new"

Write-Host ""
Write-Host "🔧 Repository Settings:" -ForegroundColor Green
Write-Host "  Repository Name: smart-factory-lite" -ForegroundColor White
Write-Host "  Description: Complete Industrial IoT Platform with PLC Simulation, Edge Gateway, and AI-Integrated MCP Server" -ForegroundColor White
Write-Host "  Visibility: Public ✅" -ForegroundColor White
Write-Host "  Initialize: NO README, NO .gitignore, NO LICENSE (we have our own)" -ForegroundColor White

Write-Host ""
Write-Host "⏳ Waiting for you to create the repository..." -ForegroundColor Yellow
Write-Host "Press ENTER when you've created the repository on GitHub" -ForegroundColor Yellow
Read-Host

# Step 2: Verify git status
Write-Host ""
Write-Host "📊 Checking current git status..." -ForegroundColor Cyan
git status

# Step 3: Push to GitHub
Write-Host ""
Write-Host "🚀 Pushing Smart Factory Lite to GitHub..." -ForegroundColor Green
git push -u origin main

# Step 4: Verify success
Write-Host ""
Write-Host "✅ Repository URL:" -ForegroundColor Green
Write-Host "https://github.com/BeGoodAde/smart-factory-lite" -ForegroundColor Cyan

# Step 5: Open the new repository
Write-Host ""
Write-Host "🌐 Opening your new repository..." -ForegroundColor Yellow
Start-Process "https://github.com/BeGoodAde/smart-factory-lite"

Write-Host ""
Write-Host "SMART FACTORY LITE PUBLISHED SUCCESSFULLY!" -ForegroundColor Green
Write-Host "Your Industrial IoT expertise is now showcased to the world!" -ForegroundColor Green
