# Results 9 Cases - 디렉토리 구조

## 📁 새로운 계층적 구조

```
results_9cases/
├── openai/
│   ├── v1/
│   │   ├── result.json          # 분석 결과
│   │   └── raw/                  # 원본 API 응답
│   ├── v2/
│   │   ├── result.json
│   │   └── raw/
│   └── v3/
│       ├── result.json
│       └── raw/
├── anthropic/
│   ├── v1/
│   │   ├── result.json
│   │   └── raw/
│   ├── v2/
│   │   ├── result.json
│   │   └── raw/
│   └── v3/
│       ├── result.json
│       └── raw/
├── gemini/
│   ├── v1/
│   │   ├── result.json
│   │   └── raw/
│   ├── v2/
│   │   ├── result.json
│   │   └── raw/
│   └── v3/
│       ├── result.json
│       └── raw/
└── _archive/                     # 실패/불완전 케이스
```

## 🎯 장점

**1. Provider별 비교 용이**
- 각 Provider의 모든 버전을 한 곳에서 확인

**2. 명확한 구조**
- `result.json`: 최종 분석 결과
- `raw/`: 디버깅용 원본 API 응답

**3. 확장성**
- 새로운 provider나 version 추가 용이
- 독립적인 디렉토리로 충돌 없음

**4. 유지보수**
- 실패한 케이스는 `_archive`로 분리
- 성공한 케이스만 깔끔하게 관리

## 📝 파일 설명

### result.json
각 케이스의 최종 분석 결과:
- `per_image`: 이미지별 상세 평가
- `portfolio`: 포트폴리오 시퀀싱 정보
- `metadata`: 실행 정보 및 통계

### raw/ 디렉토리
디버깅 및 검증용 원본 데이터:
- `*.per_image.*.raw.json.txt`: 개별 이미지 분석 원본
- `_portfolio.*.raw.json.txt`: 포트폴리오 분석 원본
- `*.retry.json.txt`: 재시도 기록

## 🔧 사용법

### 개별 케이스 재실행

```powershell
# OpenAI + V1 재실행
python analyze_photos_async_cost_logging.py ./images \
  --provider openai \
  --model gpt-4.1 \
  --prompt-version v1 \
  --out ./results_9cases/openai/v1/result.json \
  --dump-dir ./results_9cases/openai/v1/raw
```

### 특정 Provider의 모든 버전 비교

```powershell
# Gemini의 v1, v2, v3 결과 비교
Get-ChildItem -Path "results_9cases/gemini/*/result.json"
```

### 결과 정규화 및 웹 대시보드

```powershell
# 모든 결과를 웹용 데이터로 변환
python normalize_results.py

# 웹 대시보드 시작
cd web
python -m http.server 8000
```

## 🗂️ _archive 디렉토리

실패하거나 불완전한 케이스가 저장됩니다:
- 빈 결과 파일
- 중단된 실행의 잔여 파일
- 재실행 전 백업

**정리 권장:** 주기적으로 확인 후 삭제

## 📊 관련 스크립트

- `run_all_9_cases.ps1`: 9개 케이스 배치 실행
- `normalize_results.py`: 결과 정규화 및 통합
- `merge_9cases_data.py`: 웹용 데이터 병합
- `restore_original_data.py`: 원본 데이터 복원

## 📖 더 보기

- [비교 분석 가이드](../COMPARISON_GUIDE.md)
- [프롬프트 버전 가이드](../PROMPT_VERSIONS.md)
- [메인 README](../README.md)

