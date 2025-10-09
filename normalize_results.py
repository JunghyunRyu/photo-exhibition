"""
9가지 케이스의 결과를 통합 구조로 변환
- 3개 Provider (OpenAI, Anthropic, Gemini)
- 3개 프롬프트 버전 (V1, V2, V3)
- 총 9가지 조합의 결과를 웹에서 표시할 수 있는 통합 형식으로 변환
"""

import json
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

def normalize_v1_v3_scores(scores: Dict) -> Dict:
    """V1/V3 점수를 통합 구조로 변환 (5개 항목 × 20점)"""
    주제 = scores.get("주제", 0)
    시각언어 = scores.get("시각언어", 0)
    표현력 = scores.get("표현력", 0)
    현대성 = scores.get("현대성", 0)
    표면의진실 = scores.get("표면의진실", 0)
    
    return {
        "conceptual_depth": round((주제 + 시각언어) / 2, 1),  # 주제+시각언어 평균
        "aesthetics": 표현력,
        "originality": 현대성,
        "technical": 표면의진실,
        "total": scores.get("total", 주제 + 시각언어 + 표현력 + 현대성 + 표면의진실)
    }

def normalize_v2_scores(scores: Dict) -> Dict:
    """V2 점수를 통합 구조로 변환 (4개 항목: 30+30+25+15)"""
    개념과주제 = scores.get("개념과주제", 0)
    미학과구성 = scores.get("미학과구성", 0)
    독창성 = scores.get("독창성", 0)
    기술완성도 = scores.get("기술완성도", 0)
    
    # 원본 total (정규화되지 않은 경우 대비)
    raw_total = scores.get("total", 개념과주제 + 미학과구성 + 독창성 + 기술완성도)
    
    # total이 100보다 크면 100점 만점으로 정규화
    if raw_total > 100:
        normalized_total = 100
        scale_factor = 100 / raw_total
        개념과주제 = round(개념과주제 * scale_factor, 1)
        미학과구성 = round(미학과구성 * scale_factor, 1)
        독창성 = round(독창성 * scale_factor, 1)
        기술완성도 = round(기술완성도 * scale_factor, 1)
    else:
        normalized_total = raw_total
    
    # 20점 스케일로 정규화 (항목별) - 모든 항목을 20점 만점으로 통일
    # 원본 만점: 개념과주제(30), 미학과구성(30), 독창성(25), 기술완성도(15)
    return {
        "conceptual_depth": round(개념과주제 * (20/30), 1),  # 30점 -> 20점
        "aesthetics": round(미학과구성 * (20/30), 1),      # 30점 -> 20점
        "originality": round(독창성 * (20/25), 1),         # 25점 -> 20점
        "technical": round(min(기술완성도 * (20/15), 20), 1),  # 15점 -> 20점, 최대 20점으로 제한
        "total": normalized_total
    }

def extract_analysis(item: Dict, version: str) -> Dict:
    """버전별 분석 내용 추출 및 요약"""
    analysis = {
        "summary": "",
        "strengths": [],
        "improvements": [],
        "keywords": []
    }
    
    if version in ["v1", "v3"]:
        # V1/V3: evidence를 strengths로 변환
        evidence = item.get("evidence", {})
        for key, values in evidence.items():
            if isinstance(values, list) and values:
                # 각 항목의 상위 2개 근거만 추출
                analysis["strengths"].extend(values[:2])
        
        # photographer_todo를 improvements로
        analysis["improvements"] = item.get("photographer_todo", [])[:3]
        
        # verdict를 summary에 포함
        verdict = item.get("verdict", "")
        total = item.get("scores", {}).get("total", 0)
        analysis["summary"] = f"{verdict} ({total}점)"
        
    elif version == "v2":
        # V2: evaluation을 summary로
        evaluation = item.get("evaluation", {})
        if evaluation:
            # 각 평가 항목을 요약
            eval_texts = []
            for key, value in evaluation.items():
                if value:
                    # 첫 100자만 추출
                    eval_texts.append(f"{key}: {value[:100]}...")
            analysis["summary"] = " | ".join(eval_texts[:2])
        
        # improvement_suggestions를 improvements로
        analysis["improvements"] = item.get("improvement_suggestions", [])[:3]
        
        # evaluation에서 키워드 추출 (간단한 방식)
        for value in evaluation.values():
            if value and isinstance(value, str):
                # 간단한 키워드 추출 (실제로는 더 정교한 NLP 필요)
                words = value.split()[:5]
                analysis["keywords"].extend(words)
    
    # 중복 제거
    analysis["strengths"] = list(set(analysis["strengths"]))[:5]
    analysis["keywords"] = list(set(analysis["keywords"]))[:10]
    
    return analysis

def extract_visual_elements(item: Dict, version: str) -> Dict:
    """V3의 시각적 요소 정보 추출"""
    if version == "v3":
        return item.get("step1_visual_elements", {})
    return {}

def extract_reasoning(item: Dict, version: str) -> Dict:
    """V3의 추론 정보 추출"""
    if version == "v3":
        return item.get("step2_reasoning", {})
    return {}

def normalize_single_result(file_path: Path, provider: str, prompt_version: str, model: str) -> Dict:
    """단일 결과 파일을 정규화된 구조로 변환"""
    print(f"  - 파일 읽기: {file_path.name}")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"    [오류] 파일 읽기 실패: {e}")
        return None
    
    normalized_images = []
    per_image_data = data.get("per_image", [])
    
    print(f"    처리할 이미지: {len(per_image_data)}장")
    
    for idx, item in enumerate(per_image_data):
        raw_scores = item.get("scores", {})
        
        # 버전에 따라 점수 정규화
        if prompt_version in ["v1", "v3"]:
            normalized_scores = normalize_v1_v3_scores(raw_scores)
        else:  # v2
            normalized_scores = normalize_v2_scores(raw_scores)
        
        # 분석 내용 추출
        analysis = extract_analysis(item, prompt_version)
        
        # 이미지 데이터 구성
        normalized_image = {
            "file": item.get("file", f"unknown_{idx+1}.jpg"),
            "normalized_scores": normalized_scores,
            "raw_scores": raw_scores,
            "verdict": item.get("verdict", ""),
            "title_kr": item.get("title_kr", ""),
            "title_en": item.get("title_en", ""),
            "caption": item.get("caption_kr", ""),
            "analysis": analysis
        }
        
        # V3의 추가 정보
        if prompt_version == "v3":
            normalized_image["visual_elements"] = extract_visual_elements(item, prompt_version)
            normalized_image["reasoning"] = extract_reasoning(item, prompt_version)
        
        # V2의 추가 정보
        if prompt_version == "v2":
            normalized_image["evaluation"] = item.get("evaluation", {})
        
        # V1의 추가 정보
        if prompt_version == "v1":
            normalized_image["ps_actions"] = item.get("ps_actions", {})
            normalized_image["competition_flags"] = item.get("competition_flags", [])
        
        # 원본 데이터 보존 (필요 시 참조)
        normalized_image["details"] = item
        
        normalized_images.append(normalized_image)
    
    # 통계 계산
    scores = [img["normalized_scores"]["total"] for img in normalized_images if img["normalized_scores"]["total"]]
    
    if not scores:
        print(f"    [경고] 유효한 점수가 없습니다.")
        avg_score = 0
        max_score = 0
        min_score = 0
    else:
        avg_score = sum(scores) / len(scores)
        max_score = max(scores)
        min_score = min(scores)
    
    score_dist = {
        "90-100": len([s for s in scores if s >= 90]),
        "80-89": len([s for s in scores if 80 <= s < 90]),
        "70-79": len([s for s in scores if 70 <= s < 80]),
        "60-69": len([s for s in scores if 60 <= s < 70]),
        "<60": len([s for s in scores if s < 60])
    }
    
    # 파일 메타데이터
    file_stat = file_path.stat()
    
    result = {
        "metadata": {
            "provider": provider,
            "prompt_version": prompt_version,
            "model": model,
            "total_images": len(normalized_images),
            "execution_time": datetime.fromtimestamp(file_stat.st_mtime).isoformat(),
            "file_size_kb": round(file_stat.st_size / 1024, 2)
        },
        "images": normalized_images,
        "portfolio": data.get("portfolio", {}),
        "statistics": {
            "average_score": round(avg_score, 1),
            "max_score": max_score,
            "min_score": min_score,
            "score_distribution": score_dist,
            "median_score": round(sorted(scores)[len(scores)//2], 1) if scores else 0
        }
    }
    
    print(f"    평균 점수: {result['statistics']['average_score']}점")
    
    return result

def generate_comparison_matrix(cases: List[Dict]) -> Dict:
    """9가지 케이스의 비교 매트릭스 생성"""
    matrix = {}
    provider_totals = {}
    prompt_totals = {}
    
    for case in cases:
        if not case:  # None 케이스 건너뛰기
            continue
            
        provider = case["metadata"]["provider"]
        version = case["metadata"]["prompt_version"]
        avg_score = case["statistics"]["average_score"]
        total_images = case["metadata"]["total_images"]
        
        # Provider별 매트릭스
        if provider not in matrix:
            matrix[provider] = {}
            provider_totals[provider] = []
        
        matrix[provider][version] = {
            "average_score": avg_score,
            "total_images": total_images,
            "max_score": case["statistics"]["max_score"],
            "min_score": case["statistics"]["min_score"]
        }
        
        provider_totals[provider].append(avg_score)
        
        # 프롬프트별 집계
        if version not in prompt_totals:
            prompt_totals[version] = []
        prompt_totals[version].append(avg_score)
    
    # Provider별 평균 계산
    provider_averages = {}
    for provider, scores in provider_totals.items():
        provider_averages[provider] = round(sum(scores) / len(scores), 1) if scores else 0
    
    # 프롬프트별 평균 계산
    prompt_averages = {}
    for version, scores in prompt_totals.items():
        prompt_averages[version] = round(sum(scores) / len(scores), 1) if scores else 0
    
    return {
        "matrix": matrix,
        "provider_averages": provider_averages,
        "prompt_averages": prompt_averages
    }

def generate_image_comparison(cases: List[Dict]) -> Dict:
    """이미지별 9가지 케이스 비교 데이터 생성"""
    image_comparison = {}
    
    for case in cases:
        if not case:
            continue
            
        provider = case["metadata"]["provider"]
        version = case["metadata"]["prompt_version"]
        case_id = f"{provider}_{version}"
        
        for img in case["images"]:
            file_name = img["file"]
            
            if file_name not in image_comparison:
                image_comparison[file_name] = {
                    "file": file_name,
                    "cases": {},
                    "avg_total": 0,
                    "scores": []
                }
            
            image_comparison[file_name]["cases"][case_id] = {
                "provider": provider,
                "prompt_version": version,
                "normalized_scores": img["normalized_scores"],
                "raw_scores": img["raw_scores"],
                "verdict": img["verdict"],
                "title_kr": img["title_kr"],
                "analysis_summary": img["analysis"]["summary"]
            }
            
            image_comparison[file_name]["scores"].append(img["normalized_scores"]["total"])
    
    # 각 이미지의 평균 점수 계산
    for file_name, data in image_comparison.items():
        scores = data["scores"]
        data["avg_total"] = round(sum(scores) / len(scores), 1) if scores else 0
        data["max_total"] = max(scores) if scores else 0
        data["min_total"] = min(scores) if scores else 0
        data["std_dev"] = round(
            (sum((x - data["avg_total"]) ** 2 for x in scores) / len(scores)) ** 0.5,
            1
        ) if scores else 0
    
    # 평균 점수로 정렬
    sorted_images = sorted(
        image_comparison.values(),
        key=lambda x: x["avg_total"],
        reverse=True
    )
    
    return {
        "by_image": image_comparison,
        "sorted_by_avg": sorted_images
    }

def main():
    print("=" * 60)
    print("  9가지 케이스 결과 정규화")
    print("=" * 60)
    print()
    
    results_dir = Path("./results_9cases")
    output_dir = Path("./web/data")
    
    # 디렉토리 확인
    if not results_dir.exists():
        print(f"[오류] 결과 디렉토리를 찾을 수 없습니다: {results_dir}")
        print("먼저 run_all_9_cases.ps1을 실행하세요.")
        return
    
    # 출력 디렉토리 생성
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"[생성] 출력 디렉토리: {output_dir}")
    print()
    
    # 모델 매핑
    models = {
        "openai": "gpt-4.1",
        "anthropic": "claude-sonnet-4-5",
        "gemini": "gemini-2.5-flash-exp"
    }
    
    providers = ["openai", "anthropic", "gemini"]
    versions = ["v1", "v2", "v3"]
    
    cases = []
    case_num = 1
    
    # 새로운 구조에서 케이스 파일 찾기
    print("[탐색] 계층적 구조에서 결과 파일 찾기...")
    print()
    
    for provider in providers:
        for version in versions:
            case_file = results_dir / provider / version / "result.json"
            
            if not case_file.exists():
                print(f"[건너뜀] {provider}/{version}: 파일 없음")
                continue
            
            print(f"Case {case_num}: {provider.upper()} + {version.upper()}")
            
            normalized = normalize_single_result(
                case_file,
                provider,
                version,
                models.get(provider, "unknown")
            )
            
            if normalized:
                # 개별 케이스 저장
                output_file = output_dir / f"case_{case_num}_{provider}_{version}.json"
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(normalized, f, ensure_ascii=False, indent=2)
                
                cases.append(normalized)
                print(f"  ✓ 저장 완료: {output_file.name}")
            else:
                print(f"  ✗ 정규화 실패")
            
            case_num += 1
            print()
    
    if not cases:
        print("[오류] 정규화된 케이스가 없습니다.")
        return
    
    # 비교 매트릭스 생성
    print("비교 매트릭스 생성 중...")
    comparison_matrix = generate_comparison_matrix(cases)
    
    # 이미지별 비교 데이터 생성
    print("이미지별 비교 데이터 생성 중...")
    image_comparison = generate_image_comparison(cases)
    
    # 통합 데이터 생성
    combined = {
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "total_cases": len(cases),
            "providers": ["openai", "anthropic", "gemini"],
            "prompt_versions": ["v1", "v2", "v3"]
        },
        "cases": cases,
        "comparison_matrix": comparison_matrix,
        "image_comparison": image_comparison
    }
    
    # 통합 데이터 저장
    combined_file = output_dir / "all_cases_combined.json"
    print(f"통합 데이터 저장 중: {combined_file.name}")
    with open(combined_file, 'w', encoding='utf-8') as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)
    
    print()
    print("=" * 60)
    print("  정규화 완료")
    print("=" * 60)
    print(f"처리된 케이스: {len(cases)}")
    print(f"출력 디렉토리: {output_dir}")
    print(f"통합 파일: {combined_file}")
    print()
    
    # 비교 매트릭스 출력
    print("비교 매트릭스 (평균 점수):")
    print("-" * 60)
    print(f"{'Provider':<12} {'V1':<8} {'V2':<8} {'V3':<8} {'평균':<8}")
    print("-" * 60)
    
    matrix = comparison_matrix["matrix"]
    provider_avgs = comparison_matrix["provider_averages"]
    
    for provider in ["openai", "anthropic", "gemini"]:
        if provider in matrix:
            v1 = matrix[provider].get("v1", {}).get("average_score", "-")
            v2 = matrix[provider].get("v2", {}).get("average_score", "-")
            v3 = matrix[provider].get("v3", {}).get("average_score", "-")
            avg = provider_avgs.get(provider, "-")
            print(f"{provider.upper():<12} {str(v1):<8} {str(v2):<8} {str(v3):<8} {str(avg):<8}")
    
    print("-" * 60)
    prompt_avgs = comparison_matrix["prompt_averages"]
    v1_avg = prompt_avgs.get("v1", "-")
    v2_avg = prompt_avgs.get("v2", "-")
    v3_avg = prompt_avgs.get("v3", "-")
    print(f"{'평균':<12} {str(v1_avg):<8} {str(v2_avg):<8} {str(v3_avg):<8}")
    print("-" * 60)
    print()
    
    # 다음 단계 안내
    print("[다음 단계]")
    print("웹 대시보드를 시작하세요:")
    print("  cd web")
    print("  python -m http.server 8000")
    print()
    print("브라우저에서 열기:")
    print("  http://localhost:8000/comparison.html")

if __name__ == "__main__":
    main()

