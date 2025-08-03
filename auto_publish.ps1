Write-Host "Monitoring for GitHub repository creation..." -ForegroundColor Cyan
Write-Host "Repository: https://github.com/BeGoodAde/smart-factory-lite" -ForegroundColor Yellow
Write-Host ""

$attempt = 1
$maxAttempts = 10
$repoFound = $false

while ($attempt -le $maxAttempts -and -not $repoFound) {
    Write-Host "Attempt $attempt/$maxAttempts - Checking if repository exists..." -ForegroundColor Blue
    
    try {
        $result = git ls-remote origin 2>&1
        if ($LASTEXITCODE -eq 0) {
            $repoFound = $true
            Write-Host "Repository found! Publishing Smart Factory Lite..." -ForegroundColor Green
            Write-Host ""
            
            # Push the code
            git push -u origin main
            
            if ($LASTEXITCODE -eq 0) {
                Write-Host ""
                Write-Host "SUCCESS! Smart Factory Lite published to GitHub!" -ForegroundColor Green
                Write-Host "Repository URL: https://github.com/BeGoodAde/smart-factory-lite" -ForegroundColor Cyan
                Write-Host ""
                Write-Host "Your complete Industrial IoT platform is now live!" -ForegroundColor Green
            } else {
                Write-Host "Push failed. Please check authentication." -ForegroundColor Red
            }
        } else {
            Write-Host "Repository not found yet. Waiting 5 seconds..." -ForegroundColor Yellow
            Start-Sleep -Seconds 5
        }
    } catch {
        Write-Host "Repository not ready yet. Waiting..." -ForegroundColor Yellow
        Start-Sleep -Seconds 5
    }
    
    $attempt++
}

if (-not $repoFound) {
    Write-Host ""
    Write-Host "Repository not detected after monitoring period." -ForegroundColor Yellow
    Write-Host "Please create the repository manually at: https://github.com/new" -ForegroundColor Cyan
    Write-Host "Repository name: smart-factory-lite" -ForegroundColor White
    Write-Host "Then run: git push -u origin main" -ForegroundColor Green
}
