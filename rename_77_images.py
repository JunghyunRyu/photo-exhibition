import os
import re
from pathlib import Path

def rename_77_images():
    image_path = Path("C:/jhryu/father_picture/images")
    
    # 파일명 매핑 테이블
    file_mapping = {}
    
    # 모든 jpg 파일을 가져와서 정렬 (hwp 파일 제외)
    jpg_files = sorted([f for f in image_path.glob("*.jpg")])
    
    print(f"=== 총 {len(jpg_files)}개의 파일을 처리합니다 ===")
    
    # 카테고리별 카운터
    img_counter = 1
    dsc_counter = 1
    mg_counter = 1
    c1a_counter = 1
    w2b_counter = 1
    
    for file_path in jpg_files:
        original_name = file_path.name
        extension = file_path.suffix
        new_name = ""
        
        # 카메라 타입별 분류
        if original_name.startswith("IMG_"):
            new_name = f"IMG_20240101_{img_counter:03d}{extension}"
            img_counter += 1
        elif original_name.startswith("_DSC") or original_name.startswith("1-_DSC"):
            new_name = f"DSC_20240101_{dsc_counter:03d}{extension}"
            dsc_counter += 1
        elif original_name.startswith("_MG_") or original_name.startswith("__MG_"):
            new_name = f"MG_20240101_{mg_counter:03d}{extension}"
            mg_counter += 1
        elif original_name.startswith("_C1A"):
            new_name = f"C1A_20240101_{c1a_counter:03d}{extension}"
            c1a_counter += 1
        elif original_name.startswith("4W2B"):
            new_name = f"4W2B_20240101_{w2b_counter:03d}{extension}"
            w2b_counter += 1
        else:
            # 숫자로만 시작하는 파일들 (1.jpg, 2.jpg 등)
            if re.match(r'^\d+', original_name):
                new_name = f"IMG_20240101_{img_counter:03d}{extension}"
                img_counter += 1
            else:
                new_name = f"IMG_20240101_{img_counter:03d}{extension}"
                img_counter += 1
        
        file_mapping[original_name] = new_name
    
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
    
    # 카테고리별 통계
    print(f"\n=== 카테고리별 통계 ===")
    print(f"IMG: {img_counter-1} 개")
    print(f"DSC: {dsc_counter-1} 개") 
    print(f"MG: {mg_counter-1} 개")
    print(f"C1A: {c1a_counter-1} 개")
    print(f"4W2B: {w2b_counter-1} 개")

if __name__ == "__main__":
    rename_77_images()
