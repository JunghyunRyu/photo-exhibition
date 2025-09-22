# 이미지 파일명 규정화 스크립트 (자동 실행)
$imagePath = "C:\jhryu\father_picture\images"
$counter = 1

# 파일명 매핑 테이블 생성
$fileMapping = @{}

# 파일명을 카테고리별로 분류하고 새로운 이름 생성
Get-ChildItem -Path $imagePath -Filter "*.jpg" | Sort-Object Name | ForEach-Object {
    $originalName = $_.Name
    $extension = $_.Extension
    $newName = ""
    
    # 카메라 타입별 분류
    if ($originalName -match "^IMG_") {
        $newName = "IMG_20240101_{0:D3}{1}" -f $counter, $extension
    }
    elseif ($originalName -match "^_DSC") {
        $newName = "DSC_20240101_{0:D3}{1}" -f $counter, $extension
    }
    elseif ($originalName -match "^_MG_") {
        $newName = "MG_20240101_{0:D3}{1}" -f $counter, $extension
    }
    elseif ($originalName -match "^_C1A") {
        $newName = "C1A_20240101_{0:D3}{1}" -f $counter, $extension
    }
    elseif ($originalName -match "^4W2B") {
        $newName = "4W2B_20240101_{0:D3}{1}" -f $counter, $extension
    }
    elseif ($originalName -match "^__MG_") {
        $newName = "MG_20240101_{0:D3}{1}" -f $counter, $extension
    }
    else {
        # 숫자로만 시작하는 파일들
        if ($originalName -match "^\d+") {
            $newName = "IMG_20240101_{0:D3}{1}" -f $counter, $extension
        }
        else {
            $newName = "IMG_20240101_{0:D3}{1}" -f $counter, $extension
        }
    }
    
    $fileMapping[$originalName] = $newName
    $counter++
}

Write-Host "=== 파일명 변경 시작 ===" -ForegroundColor Yellow
Write-Host "총 $($fileMapping.Count)개의 파일을 변경합니다." -ForegroundColor Cyan

$successCount = 0
$errorCount = 0

$fileMapping.GetEnumerator() | ForEach-Object {
    $oldPath = Join-Path $imagePath $_.Key
    $newPath = Join-Path $imagePath $_.Value
    
    if (Test-Path $oldPath) {
        try {
            Rename-Item -Path $oldPath -NewName $_.Value
            Write-Host "✓ $($_.Key) -> $($_.Value)" -ForegroundColor Green
            $successCount++
        }
        catch {
            Write-Host "✗ 오류: $($_.Key) - $($_.Exception.Message)" -ForegroundColor Red
            $errorCount++
        }
    }
}

Write-Host "`n=== 변경 완료 ===" -ForegroundColor Yellow
Write-Host "성공: $successCount 개" -ForegroundColor Green
Write-Host "실패: $errorCount 개" -ForegroundColor Red
