# ===================================================================
# Run All 9 Cases Script
# 3 Providers (OpenAI, Anthropic, Gemini) x 3 Prompt Versions (V1, V2, V3)
# ===================================================================

# Configuration
$providers = @("openai", "anthropic", "gemini")
$prompts = @("v1", "v2", "v3")
$models = @{
    "openai" = "gpt-5-mini"
    "anthropic" = "claude-sonnet-4-5"
    "gemini" = "gemini-2.0-flash"
}

$imagesPath = "./images"
$outputDir = "./results_9cases"

# Create output directory
if (!(Test-Path $outputDir)) {
    New-Item -ItemType Directory -Path $outputDir -Force | Out-Null
    Write-Host "[CREATED] Output directory: $outputDir" -ForegroundColor Green
}

# Start time
$startTime = Get-Date
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "  Starting 9 Cases Batch Execution" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "Start Time: $($startTime.ToString('yyyy-MM-dd HH:mm:ss'))" -ForegroundColor Gray
Write-Host ""

# Check images folder
if (!(Test-Path $imagesPath)) {
    Write-Host "[ERROR] Images folder not found: $imagesPath" -ForegroundColor Red
    exit 1
}

$imageCount = (Get-ChildItem -Path $imagesPath -Filter "*.jpg" -File).Count
Write-Host "[INFO] Processing $imageCount images" -ForegroundColor Yellow
Write-Host ""

# Execute cases
$caseNumber = 1
$successCount = 0
$failCount = 0
$results = @()

foreach ($provider in $providers) {
    foreach ($prompt in $prompts) {
        $model = $models[$provider]
        $providerDir = Join-Path $outputDir $provider
        $versionDir = Join-Path $providerDir $prompt
        $outputFile = Join-Path $versionDir "result.json"
        $dumpDir = Join-Path $versionDir "raw"
        
        # Create directory if not exists
        if (!(Test-Path $versionDir)) {
            New-Item -ItemType Directory -Path $versionDir -Force | Out-Null
        }
        if (!(Test-Path $dumpDir)) {
            New-Item -ItemType Directory -Path $dumpDir -Force | Out-Null
        }
        
        Write-Host "=====================================" -ForegroundColor Yellow
        Write-Host "  Case $caseNumber / 9" -ForegroundColor Yellow
        Write-Host "=====================================" -ForegroundColor Yellow
        Write-Host "Provider      : $($provider.ToUpper())" -ForegroundColor Cyan
        Write-Host "Prompt Version: $($prompt.ToUpper())" -ForegroundColor Cyan
        Write-Host "Model         : $model" -ForegroundColor Cyan
        Write-Host "Output File   : $outputFile" -ForegroundColor Gray
        Write-Host ""
        
        $caseStartTime = Get-Date
        
        try {
            # Execute Python script
            python analyze_photos_async_cost_logging.py $imagesPath `
                --provider $provider `
                --model $model `
                --prompt-version $prompt `
                --preset med `
                --format jpg `
                --quality 85 `
                --concurrency 6 `
                --two-pass `
                --checkpoint-interval 10 `
                --dump-dir $dumpDir `
                --verbosity 1 `
                --out $outputFile
            
            $caseEndTime = Get-Date
            $duration = ($caseEndTime - $caseStartTime).TotalMinutes
            
            if ($LASTEXITCODE -eq 0 -and (Test-Path $outputFile)) {
                Write-Host ""
                Write-Host "[SUCCESS] Case $caseNumber completed (Duration: $([math]::Round($duration, 2)) min)" -ForegroundColor Green
                $successCount++
                
                # Check file size
                $fileSize = (Get-Item $outputFile).Length / 1KB
                Write-Host "[INFO] Result file size: $([math]::Round($fileSize, 2)) KB" -ForegroundColor Gray
                
                $results += @{
                    case = $caseNumber
                    provider = $provider
                    prompt = $prompt
                    status = "SUCCESS"
                    duration = $duration
                    fileSize = $fileSize
                }
            } else {
                throw "Execution failed or output file not created"
            }
        }
        catch {
            $caseEndTime = Get-Date
            $duration = ($caseEndTime - $caseStartTime).TotalMinutes
            
            Write-Host ""
            Write-Host "[FAILED] Case $caseNumber failed: $_" -ForegroundColor Red
            $failCount++
            
            $results += @{
                case = $caseNumber
                provider = $provider
                prompt = $prompt
                status = "FAILED"
                duration = $duration
                error = $_.Exception.Message
            }
        }
        
        Write-Host ""
        Write-Host "Progress: $caseNumber / 9 (Success: $successCount, Failed: $failCount)" -ForegroundColor Cyan
        Write-Host ""
        
        $caseNumber++
        
        # Wait to avoid API rate limits (except for last case)
        if ($caseNumber -le 9) {
            Write-Host "[WAITING] Pausing 5 seconds to avoid API rate limits..." -ForegroundColor Gray
            Start-Sleep -Seconds 5
        }
    }
}

# Final summary
$endTime = Get-Date
$totalDuration = ($endTime - $startTime).TotalMinutes

Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "  Execution Complete" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "End Time       : $($endTime.ToString('yyyy-MM-dd HH:mm:ss'))" -ForegroundColor Gray
Write-Host "Total Duration : $([math]::Round($totalDuration, 2)) min" -ForegroundColor Gray
Write-Host "Successful     : $successCount / 9" -ForegroundColor Green
Write-Host "Failed         : $failCount / 9" -ForegroundColor $(if ($failCount -eq 0) { "Green" } else { "Red" })
Write-Host ""

# Results table
Write-Host "Results Summary:" -ForegroundColor Yellow
Write-Host "----------------------------------------"
Write-Host ("Case".PadRight(6) + "Provider".PadRight(12) + "Prompt".PadRight(10) + "Status".PadRight(10) + "Duration(min)")
Write-Host "----------------------------------------"
foreach ($result in $results) {
    $statusColor = if ($result.status -eq "SUCCESS") { "Green" } else { "Red" }
    $line = "Case $($result.case)".PadRight(6) + 
            "$($result.provider)".PadRight(12) + 
            "$($result.prompt)".PadRight(10) + 
            "$($result.status)".PadRight(10) + 
            "$([math]::Round($result.duration, 2))"
    Write-Host $line -ForegroundColor $statusColor
}
Write-Host "----------------------------------------"
Write-Host ""

# Next steps
if ($successCount -eq 9) {
    Write-Host "[NEXT STEPS]" -ForegroundColor Green
    Write-Host "1. Normalize results:" -ForegroundColor Yellow
    Write-Host "   python normalize_results.py" -ForegroundColor White
    Write-Host ""
    Write-Host "2. Start web dashboard:" -ForegroundColor Yellow
    Write-Host "   cd web" -ForegroundColor White
    Write-Host "   python -m http.server 8000" -ForegroundColor White
    Write-Host ""
    Write-Host "3. Open in browser:" -ForegroundColor Yellow
    Write-Host "   http://localhost:8000/comparison.html" -ForegroundColor White
} else {
    Write-Host "[WARNING] Some cases failed." -ForegroundColor Yellow
    Write-Host "Check failed cases and re-run if needed." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Example - Re-run individual case:" -ForegroundColor Cyan
    Write-Host "python analyze_photos_async_cost_logging.py ./images --provider openai --model gpt-4.1 --prompt-version v1 --out ./results_9cases/openai/v1/result.json --dump-dir ./results_9cases/openai/v1/raw" -ForegroundColor White
}

Write-Host ""
Write-Host "Output Directory: $outputDir" -ForegroundColor Cyan
