"""
원본 데이터를 복원하여 모든 케이스가 같은 이미지를 분석하도록 하는 스크립트
"""
import json
import os
from pathlib import Path

# 파일 패턴 정의 (새로운 계층적 구조)
FILE_PATTERNS = [
    ("openai/v1/result.json", "v1", "OpenAI"),
    ("anthropic/v1/result.json", "v1", "Anthropic"),
    ("gemini/v1/result.json", "v1", "Gemini"),
    ("openai/v2/result.json", "v2", "OpenAI"),
    ("anthropic/v2/result.json", "v2", "Anthropic"),
    ("gemini/v2/result.json", "v2", "Gemini"),
    ("openai/v3/result.json", "v3", "OpenAI"),
    ("anthropic/v3/result.json", "v3", "Anthropic"),
    ("gemini/v3/result.json", "v3", "Gemini"),
]

def normalize_scores(scores_data):
    """점수 데이터를 정규화 (Gemini의 경우 총점이 다를 수 있음)"""
    # 총점을 100점 기준으로 정규화
    total = scores_data.get('total', 0)
    
    # Gemini v2의 경우 총점이 320점
    if total > 100:
        # 각 점수를 100점 만점 기준으로 변환
        normalized = {}
        for key, value in scores_data.items():
            if key != 'total' and isinstance(value, (int, float)):
                normalized[key] = round((value / total) * 100, 2)
        normalized['total'] = 100
        return normalized
    
    return scores_data

def extract_image_data(json_data, prompt_version, model_name):
    """JSON 데이터에서 이미지 정보 추출"""
    images = []
    
    per_image = json_data.get('per_image', [])
    
    for img in per_image:
        file_name = img.get('file', '')
        if not file_name:
            continue
        
        scores = img.get('scores', {})
        normalized_scores = normalize_scores(scores)
        
        total_score = normalized_scores.get('total', 0)
        
        # verdict 추출 (여러 형식 대응)
        verdict = img.get('verdict', '')
        if not verdict and total_score > 0:
            if total_score >= 88:
                verdict = '추천(≥88)'
            elif total_score >= 80:
                verdict = '검토(80–87)'
            else:
                verdict = '비추천(<80)'
        
        image_data = {
            'file': file_name,  # 원본 파일명 유지
            'prompt_version': prompt_version,
            'model': model_name,
            'verdict': verdict,
            'scores': normalized_scores,
            'total_score': total_score,
            'title_kr': img.get('title_kr', ''),
            'title_en': img.get('title_en', ''),
            'caption_kr': img.get('caption_kr', ''),
            'evidence': img.get('evidence', {}),
            'evaluation': img.get('evaluation', {}),
            'ps_actions': img.get('ps_actions', {}),
            'competition_flags': img.get('competition_flags', []),
            'photographer_todo': img.get('photographer_todo', []),
            'improvement_suggestions': img.get('improvement_suggestions', []),
        }
        
        images.append(image_data)
    
    return images

def main():
    """메인 실행 함수"""
    base_dir = Path(__file__).parent / 'results_9cases'
    all_images = []
    
    print("JSON 파일 읽기 시작...")
    
    for file_name, prompt_version, model_name in FILE_PATTERNS:
        file_path = base_dir / file_name
        
        if not file_path.exists():
            print(f"⚠️  파일을 찾을 수 없습니다: {file_name}")
            continue
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                json_data = json.load(f)
            
            images = extract_image_data(json_data, prompt_version, model_name)
            all_images.extend(images)
            
            print(f"✓  {file_name}: {len(images)}개 이미지 처리됨")
        
        except Exception as e:
            print(f"✗  {file_name} 처리 중 오류: {str(e)}")
    
    # 통합 데이터 저장
    output_data = {
        'total_count': len(all_images),
        'images': all_images,
        'metadata': {
            'prompt_versions': ['v1', 'v2', 'v3'],
            'models': ['OpenAI', 'Anthropic', 'Gemini'],
            'generated_at': 'restored_original'
        }
    }
    
    output_file = Path(__file__).parent / 'web' / 'merged_9cases_data.json'
    output_file.parent.mkdir(exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n✓  원본 데이터 복원 완료: {len(all_images)}개의 이미지 데이터가 생성되었습니다.")
    print(f"   출력 파일: {output_file}")
    
    # 통계 출력
    print("\n=== 통계 ===")
    for version in ['v1', 'v2', 'v3']:
        count = len([img for img in all_images if img['prompt_version'] == version])
        print(f"  {version}: {count}개")
    
    for model in ['OpenAI', 'Anthropic', 'Gemini']:
        count = len([img for img in all_images if img['model'] == model])
        print(f"  {model}: {count}개")
    
    # 사진별 통계
    photo_stats = {}
    for img in all_images:
        photo = img['file']
        if photo not in photo_stats:
            photo_stats[photo] = 0
        photo_stats[photo] += 1
    
    print("\n=== 사진별 분석 개수 ===")
    for photo, count in photo_stats.items():
        print(f"  {photo}: {count}개")

if __name__ == '__main__':
    main()
