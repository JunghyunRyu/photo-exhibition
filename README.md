# Father Picture Gallery

**물과 나무의 표면** - 사진 분석 갤러리

## 개요

이 프로젝트는 AI를 활용한 사진 분석 시스템과 분석 결과를 시각화하는 웹 갤러리로 구성되어 있습니다.

**주요 구성 요소:**
- **`analyze_photos_async_cost_logging.py`**: Multi-Provider AI 사진 분석 도구 (OpenAI/Anthropic/Gemini 지원)
- **웹 갤러리**: 분석 결과를 시각화하는 인터랙티브 UI
- **총 77장의 사진**에 대한 종합적인 분석 결과

## 특징
- **🔍 강력한 검색 기능**: 제목, 캡션, 분석 내용을 통한 실시간 검색
- **🎯 다양한 필터링**: 점수 범위, 파일 타입별 필터링 지원
- **📊 정렬 기능**: 점수순, 파일명순 등 다양한 정렬 옵션
- **📱 반응형 디자인**: 모바일과 데스크톱 모두에서 최적화된 경험
- **📈 상세 분석 뷰**: 각 사진에 대한 종합적인 분석 정보 제공
- **🎨 인터랙티브 UI**: 탭 기반 네비게이션으로 정보 탐색
- **✨ 모던 디자인**: 깔끔하고 현대적인 사용자 인터페이스

## 포함된 분석 정보
- 📊 **평가 점수**: 주제, 시각언어, 표현력, 현대성, 표면의진실
- 🔍 **상세 분석**: 각 평가 항목별 구체적인 분석 내용
- 🎨 **포토샵 보정 가이드**: 전역 및 지역 보정 방법
- ✅ **개선 사항**: 사진가를 위한 촬영 개선 제안
- 🏆 **공모전 준비**: 공모전 출품 시 주의사항

---

## 🤖 AI 사진 분석 도구 사용법

### 1. 환경 설정

#### 1.1 가상환경 활성화 및 패키지 설치
```powershell
# 가상환경 활성화
.\venv\Scripts\Activate.ps1

# 필요한 패키지 설치
pip install pillow openai anthropic google-genai python-dotenv
```

#### 1.2 API 키 설정

프로젝트 루트에 `.env` 파일을 생성하고 API 키를 입력합니다:

```env
# OpenAI API (gpt-4.1 등)
OPENAI_API_KEY='your-openai-api-key-here'

# Anthropic API (claude-sonnet-4-5 등)
ANTHROPIC_API_KEY='your-anthropic-api-key-here'

# Google Gemini API (gemini-2.0-flash 등)
GOOGLE_API_KEY='your-google-api-key-here'
```

### 2. 사용 예시

#### 2.1 OpenAI로 분석 (기본)
```powershell
python analyze_photos_async_cost_logging.py ./images `
    --provider openai `
    --model gpt-4.1 `
    --preset med `
    --concurrency 6 `
    --out result_openai.json
```

#### 2.2 Anthropic Claude로 분석
```powershell
python analyze_photos_async_cost_logging.py ./images `
    --provider anthropic `
    --model claude-sonnet-4-5 `
    --preset med `
    --concurrency 6 `
    --out result_anthropic.json
```

#### 2.3 Google Gemini로 분석 (신규 - 저비용)
```powershell
python analyze_photos_async_cost_logging.py ./images `
    --provider gemini `
    --model gemini-2.0-flash `
    --preset med `
    --concurrency 6 `
    --out result_gemini.json
```

#### 2.4 고급 옵션
```powershell
python analyze_photos_async_cost_logging.py ./images `
    --provider anthropic `
    --model claude-sonnet-4-5 `
    --preset high `
    --format jpg `
    --quality 85 `
    --concurrency 8 `
    --checkpoint-interval 10 `
    --dump-dir _raw_anthropic `
    --out result_anthropic_high.json
```

### 3. 주요 옵션 설명

| 옵션 | 설명 | 기본값 |
|------|------|--------|
| `--provider` | API 제공자 선택 (openai, anthropic, gemini) | openai |
| `--model` | 사용할 모델명 | gpt-4.1 |
| `--preset` | 이미지 해상도 프리셋 (low/med/high) | med |
| `--max-side` | 이미지 최대 변 직접 지정 (px) | 프리셋에 따름 |
| `--format` | 이미지 포맷 (jpg/webp) | jpg |
| `--quality` | 이미지 압축 품질 (1-100) | 82 |
| `--concurrency` | 동시 처리 개수 | 6 |
| `--checkpoint-interval` | 체크포인트 저장 간격 | 10 |
| `--dump-dir` | 원본 응답 덤프 디렉토리 | _raw |
| `--out` | 출력 JSON 파일 경로 | analysis_result.json |
| `--two-pass` / `--no-two-pass` | 2패스 모드 활성화/비활성화 | 활성화 |

### 4. Provider별 특징

#### OpenAI (gpt-4.1)
- **장점**: Responses API 지원, JSON Schema 강제 가능
- **비용**: 입력 $5/M 토큰, 출력 $15/M 토큰 (모델에 따라 다름)
- **속도**: 빠른 응답 속도
- **추천**: 고품질 분석이 필요한 경우

#### Anthropic (claude-sonnet-4-5)
- **장점**: Base64 인코딩 지원, 우수한 분석 품질
- **비용**: 입력 $3/M 토큰, 출력 $15/M 토큰 (모델에 따라 다름)
- **속도**: 안정적인 응답 속도
- **추천**: 균형잡힌 품질과 비용

#### Google Gemini (gemini-2.0-flash)
- **장점**: 직접 Bytes 전달로 메모리 효율적, 매우 저렴한 비용
- **비용**: 입력 $0.075/M 토큰, 출력 $0.3/M 토큰 (매우 저렴!)
- **속도**: 빠른 응답 속도
- **추천**: 대량 이미지 분석 또는 테스트용

### 5. 출력 결과

분석 완료 후 다음과 같은 파일들이 생성됩니다:

```
father_picture/
├── result_anthropic.json          # 최종 분석 결과
├── result_anthropic.partial.json  # 체크포인트 파일 (진행 중)
└── _raw_anthropic/                # 원본 응답 덤프
    ├── IMG_20240101_001.per_image.anthropic.raw.json.txt
    ├── IMG_20240101_002.per_image.anthropic.raw.json.txt
    └── _portfolio.anthropic.raw.json.txt
```

---

## 🖼️ 웹 갤러리 실행 방법

### 1. 로컬 서버 실행
```powershell
# Python HTTP 서버 사용
python -m http.server 8000

# 또는 Node.js http-server 사용 (설치 필요)
npx http-server -p 8000
```

### 2. 웹 브라우저에서 접속
```
http://localhost:8000
```

### 3. 갤러리 기능

#### 🔍 검색 및 필터링
1. **텍스트 검색**: 상단 검색창에서 제목, 캡션, 분석 내용 검색
2. **점수 필터**: 80점 이상(추천), 60-79점(검토), 60점 미만(비추천)으로 필터링
3. **타입 필터**: 4W2B, C1A, DSC, IMG, MG 시리즈별 필터링
4. **정렬**: 점수순, 파일명순 등으로 정렬
5. **초기화**: "전체 초기화" 버튼으로 모든 필터 리셋

#### 📱 갤러리 탐색
1. **갤러리 보기**: 필터링된 결과를 카드 형태로 확인
2. **상세 보기**: 사진을 클릭하면 상세 분석 모달이 열림
3. **탭 네비게이션**: 분석 내용과 포토샵 가이드 탭을 클릭하여 정보 탐색
4. **모달 닫기**: X 버튼 클릭 또는 ESC 키로 모달 닫기

---

## 📁 파일 구조
```
father_picture/
├── analyze_photos_async_cost_logging.py  # AI 사진 분석 도구 (Multi-Provider)
├── .env                                  # API 키 설정 파일
├── index.html                            # 메인 HTML 파일
├── styles.css                            # CSS 스타일시트
├── script.js                             # JavaScript 기능
├── result_77_async_original.json         # 사진 분석 데이터 (77장)
├── images/                               # 사진 파일들 (77장)
│   ├── 4W2B_20240101_001.jpg
│   ├── C1A_20240101_001.jpg
│   ├── DSC_20240101_001.jpg
│   ├── IMG_20240101_001.jpg
│   ├── MG_20240101_001.jpg
│   └── ... (총 77장)
├── _raw/                                 # 원본 응답 덤프 (자동 생성)
├── venv/                                 # Python 가상환경
└── README.md                             # 이 파일
```

## 기술 스택

### AI 분석 도구
- **Python 3.11+**: 비동기 처리, 멀티스레딩
- **OpenAI API**: GPT-4.1 Vision, Responses API
- **Anthropic API**: Claude Sonnet 4.5, Messages API
- **Google Gemini API**: Gemini 2.0 Flash, Generative AI SDK
- **Pillow**: 이미지 처리 및 리사이징
- **asyncio**: 비동기 동시 처리
- **python-dotenv**: 환경변수 관리

### 웹 갤러리
- **HTML5**: 시맨틱 마크업
- **CSS3**: Flexbox, Grid, 반응형 디자인
- **JavaScript (ES6+)**: 모던 JavaScript 문법
- **Font**: Google Fonts (Noto Sans KR)

## 브라우저 호환성
- Chrome 70+
- Firefox 65+
- Safari 12+
- Edge 79+

## 개발자 노트

### AI 분석 도구
- **🔄 Multi-Provider 지원**: OpenAI, Anthropic, Google Gemini (3개 Provider 완전 지원)
- **⚡ 비동기 동시 처리**: asyncio + Semaphore로 최대 처리량 달성
- **💾 체크포인트 시스템**: 중간 결과 자동 저장으로 장애 복구
- **🔁 자동 재시도**: 지수 백오프로 Rate Limit 우회
- **📊 토큰/비용 추적**: 실시간 사용량 모니터링
- **🎯 JSON Schema 강제**: 일관된 출력 형식 보장 (OpenAI)
- **💰 저비용 옵션**: Gemini로 77장 약 $0.50-1 (OpenAI 대비 1/20)
- **📝 원본 응답 덤프**: 디버깅 및 분석을 위한 완전한 로그

### 웹 갤러리
- **🚀 성능 최적화**: 검색 디바운싱으로 실시간 검색 성능 향상
- **📊 대용량 데이터**: 77장의 이미지와 상세 분석 데이터 처리 최적화
- **🔍 스마트 검색**: 제목, 캡션, 분석 내용을 포함한 전방위 검색
- **🎯 다중 필터링**: 점수, 타입, 정렬을 조합한 복합 필터링
- **🖼️ 이미지 처리**: 로드 실패 시 기본 플레이스홀더 표시
- **🌐 웹 호환성**: CORS 정책으로 인해 로컬에서는 HTTP 서버 필요
- **🇰🇷 한국어 최적화**: 모든 텍스트와 UI가 한국어로 최적화
- **♿ 접근성**: 키보드 네비게이션 및 스크린 리더 지원
- **📱 반응형 디자인**: 모바일부터 데스크톱까지 완벽 대응

---
© 2024 Father Picture Gallery. 사진 분석 프로젝트
