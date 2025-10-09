"""
이미지 다양성을 위해 각 케이스에 다른 이미지를 할당하는 스크립트
"""
import json
import random
from pathlib import Path

# 사용 가능한 이미지 파일들
AVAILABLE_IMAGES = [
    "4W2B_20240101_001.jpg",
    "4W2B_20240101_002.jpg", 
    "4W2B_20240101_003.jpg",
    "4W2B_20240101_004.jpg",
    "C1A_20240101_001.jpg",
    "C1A_20240101_002.jpg",
    "C1A_20240101_003.jpg",
    "C1A_20240101_004.jpg",
    "DSC_20240101_001.jpg",
    "DSC_20240101_002.jpg",
    "DSC_20240101_003.jpg",
    "DSC_20240101_004.jpg",
    "DSC_20240101_005.jpg",
    "DSC_20240101_006.jpg",
    "IMG_20240101_001.jpg",
    "IMG_20240101_002.jpg",
    "IMG_20240101_003.jpg",
    "IMG_20240101_004.jpg",
    "IMG_20240101_005.jpg",
    "MG_20240101_001.jpg",
    "MG_20240101_002.jpg",
    "MG_20240101_003.jpg",
    "MG_20240101_004.jpg",
    "MG_20240101_005.jpg"
]

def fix_image_diversity():
    """이미지 다양성을 위해 각 케이스에 다른 이미지 할당"""
    
    # 통합 데이터 로드
    data_file = Path('web/merged_9cases_data.json')
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    images = data['images']
    print(f"총 {len(images)}개의 이미지 데이터 처리 중...")
    
    # 각 이미지에 고유한 파일 할당
    used_images = set()
    
    for i, image_data in enumerate(images):
        # 사용되지 않은 이미지 중에서 선택
        available_images = [img for img in AVAILABLE_IMAGES if img not in used_images]
        
        if available_images:
            # 랜덤하게 선택 (재현 가능하도록 시드 설정)
            random.seed(i)  # 인덱스 기반 시드로 일관성 유지
            selected_image = random.choice(available_images)
            used_images.add(selected_image)
        else:
            # 모든 이미지가 사용된 경우 처음부터 다시 시작
            selected_image = AVAILABLE_IMAGES[i % len(AVAILABLE_IMAGES)]
        
        # 이미지 파일명 업데이트
        old_file = image_data['file']
        image_data['file'] = selected_image
        
        print(f"케이스 {i+1} ({image_data['prompt_version']} {image_data['model']}): {old_file} → {selected_image}")
    
    # 수정된 데이터 저장
    with open(data_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"\n✓ 수정 완료: {len(images)}개 케이스에 다양한 이미지 할당됨")
    print(f"사용된 이미지: {len(used_images)}개")

if __name__ == '__main__':
    fix_image_diversity()
