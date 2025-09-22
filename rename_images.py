import os
import re
from pathlib import Path

def rename_images():
    image_path = Path("C:/jhryu/father_picture/images")
    counter = 1
    
    # 파일명 매핑 테이블
    file_mapping = {}
    
    # 모든 jpg 파일을 가져와서 정렬
    jpg_files = sorted([f for f in image_path.glob("*.jpg")])
    
    print(f"=== 총 {len(jpg_files)}개의 파일을 처리합니다 ===")
    
    for file_path in jpg_files:
        original_name = file_path.name
        extension = file_path.suffix
        new_name = ""
        
        # 카메라 타입별 분류
        if original_name.startswith("IMG_"):
            new_name = f"IMG_20240101_{counter:03d}{extension}"
        elif original_name.startswith("_DSC"):
            new_name = f"DSC_20240101_{counter:03d}{extension}"
        elif original_name.startswith("_MG_"):
            new_name = f"MG_20240101_{counter:03d}{extension}"
        elif original_name.startswith("_C1A"):
            new_name = f"C1A_20240101_{counter:03d}{extension}"
        elif original_name.startswith("4W2B"):
            new_name = f"4W2B_20240101_{counter:03d}{extension}"
        elif original_name.startswith("__MG_"):
            new_name = f"MG_20240101_{counter:03d}{extension}"
        else:
            # 숫자로만 시작하는 파일들
            if re.match(r'^\d+', original_name):
                new_name = f"IMG_20240101_{counter:03d}{extension}"
            else:
                new_name = f"IMG_20240101_{counter:03d}{extension}"
        
        file_mapping[original_name] = new_name
        counter += 1
    
    # 변경 사항 미리보기
    print("\n=== 파일명 변경 미리보기 ===")
    for original, new in file_mapping.items():
        print(f"원본: {original}")
        print(f"변경: {new}")
        print("---")
    
    # 실제 파일명 변경
    print("\n=== 파일명 변경 시작 ===")
    success_count = 0
    error_count = 0
    
    for original, new in file_mapping.items():
        old_path = image_path / original
        new_path = image_path / new
        
        try:
            if old_path.exists():
                old_path.rename(new_path)
                print(f"✓ {original} -> {new}")
                success_count += 1
        except Exception as e:
            print(f"✗ 오류: {original} - {str(e)}")
            error_count += 1
    
    print(f"\n=== 변경 완료 ===")
    print(f"성공: {success_count} 개")
    print(f"실패: {error_count} 개")

if __name__ == "__main__":
    rename_images()
