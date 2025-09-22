# 이미지 파일명 규정화 스크립트
# 실행 전 백업을 권장합니다

$imagePath = "C:\jhryu\father_picture\images"
$counter = 1

# 파일명 매핑 테이블 생성
$fileMapping = @{}

# 파일명을 카테고리별로 분류하고 새로운 이름 생성
Get-ChildItem -Path $imagePath -Filter "*.jpg" | ForEach-Object {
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

# 변경 사항 미리보기
Write-Host "=== 파일명 변경 미리보기 ===" -ForegroundColor Yellow
$fileMapping.GetEnumerator() | Sort-Object Key | ForEach-Object {
    Write-Host "원본: $($_.Key)" -ForegroundColor Red
    Write-Host "변경: $($_.Value)" -ForegroundColor Green
    Write-Host "---"
}

# 사용자 확인
Write-Host "`n총 $($fileMapping.Count)개의 파일이 변경됩니다." -ForegroundColor Cyan
$confirm = Read-Host "위의 변경사항을 적용하시겠습니까? (y/N)"
if ($confirm -eq "y" -or $confirm -eq "Y") {
    Write-Host "파일명 변경을 시작합니다..." -ForegroundColor Yellow
    
    $fileMapping.GetEnumerator() | ForEach-Object {
        $oldPath = Join-Path $imagePath $_.Key
        $newPath = Join-Path $imagePath $_.Value
        
        if (Test-Path $oldPath) {
            try {
                Rename-Item -Path $oldPath -NewName $_.Value
                Write-Host "✓ $($_.Key) -> $($_.Value)" -ForegroundColor Green
            }
            catch {
                Write-Host "✗ 오류: $($_.Key) - $($_.Exception.Message)" -ForegroundColor Red
            }
        }
    }
    
    Write-Host "파일명 변경이 완료되었습니다!" -ForegroundColor Green
}
else {
    Write-Host "작업이 취소되었습니다." -ForegroundColor Yellow
}
