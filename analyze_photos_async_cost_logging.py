"""
대용량(예: 77장) 이미지 비전 분석 자동화(Multi-Provider: OpenAI/Anthropic/Gemini).
- Async 동시 처리(--concurrency) + 지수 백오프
- 2-패스(기본): 1) per_image 개별 평가, 2) 썸네일+요약으로 portfolio 시퀀싱
- 해상도 프리셋/수동 설정, JPEG/WEBP 인코딩
- JSON 스키마 강제(json_schema) + 폴백 템플릿 + 자동 재시도
- usage 기반 토큰/비용 리포트 + 이미지 토큰 근사
- 진행 로그(logging) + 체크포인트(partial JSON) + 원문 응답 덤프

의존성:
  pip install pillow openai anthropic python-dotenv

실행 예:
  # .env 파일에 API 키 설정 또는 환경변수 설정
  python analyze_photos_async_cost_logging.py ./images \
    --provider openai --model gpt-4.1 \
    --preset med --format jpg --quality 82 \
    --concurrency 6 --checkpoint-interval 10 --dump-dir _raw \
    --out result_77_async.json
    
  # Anthropic 사용
  python analyze_photos_async_cost_logging.py ./images \
    --provider anthropic --model claude-sonnet-4-5 \
    --out result_anthropic.json
"""

import os, io, sys, json, math, time, base64, argparse, asyncio, logging
from pathlib import Path
from typing import List, Dict, Any, Tuple

from dotenv import load_dotenv
from PIL import Image, ImageOps
from openai import AsyncOpenAI, APIError, RateLimitError, APITimeoutError
from anthropic import AsyncAnthropic
from anthropic import APIError as AnthropicAPIError
from anthropic import RateLimitError as AnthropicRateLimitError
from google import genai
from google.genai import types

# .env 파일에서 환경변수 로드
load_dotenv()

# ===== 로깅 설정 =====
def setup_logger(verbosity: int) -> logging.Logger:
    lvl = logging.INFO if verbosity == 1 else logging.DEBUG if verbosity >= 2 else logging.WARNING
    logger = logging.getLogger("photo-eval")
    logger.setLevel(lvl)
    if not logger.handlers:
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(lvl)
        fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", "%Y-%m-%d %H:%M:%S")
        ch.setFormatter(fmt)
        logger.addHandler(ch)
    return logger

# ===== 사용자 프롬프트 (3가지 버전) =====

# 버전 1: 원본 (기술 중심, JSON 구조화)
INPUT_TEXT_V1_ORIGINAL = r"""[역할/목표]
너는 국제 사진 공모전 심사위원(추상·자연) 겸 포스트프로덕션 디렉터다.
목표: 주제 「표면의 진실(물×나무, 근접/매크로, 배경 혼입 억제)」에 맞춰 각 사진을
(1) 엄격 채점, (2) 시각적 근거 제시, (3) 출품 권고/보류/비추천 판정,
(4) 포토샵 후처리 절차서 제안, (5) 포트폴리오 시퀀스·텍스트 제안의 일관 포맷으로 제공한다.

[언어/스타일]
- 출력: 한국어(작품 제목 EN 병기).
- 어조: 냉정·정확·간결. 칭찬/위로 금지. 보이는 증거만 사용. 가정/추정/의인화 금지.
- 불확실 시: "판단불가(근거 부족: …)"로 명시하고 점수는 보수적 반영.

[입력 가정]
- 입력은 **이미지 파일(또는 파일명)만** 제공된다. EXIF/노트/시리즈 정보는 제공되지 않는다.
- 파일명이 있으면 그대로 표기하고, 없거나 동일할 경우 분석 순서대로 내부 ID `P01, P02, …`를 부여해 참조한다.

[평가 루브릭: 각 20점, 총 100]
1) 주제 적합성(20)
   - 물×나무의 상호작용이 1차 주제로 즉시 인지되는가(0/5/10/15/20).
   - 근접/매크로 감각(스케일 단서 처리, 표면성 강조).
   - 배경 혼입/산만 요소 최소화.
   - 감점: 주제 경쟁 요소, 물/나무가 상징 수준만 존재, 풍경화로 기울어짐.
2) 작가 시각언어 일치(20)
   - '진실의 상대성·지각의 한계·재현의 불완전성'을 **시각적 방법**(반사·굴절·왜상·스케일 모호성)으로 수행.
   - 최소주의/형태 추상/모티프 일관성.
   - 감점: 일회성 트릭, 패턴 모방, 키치/효과 과잉.
3) 예술·기술 표현력(20)
   - 구도(층위·리듬), 톤 분리/다이내믹, 색 관계(보색/근색/모노), 질감 해상·미세 대비.
   - 감점: 클리핑, 할로, 밴딩, 모아레, 과선명/색번짐.
4) 현대 사진 조류 적합성(20)
   - 동시대 추상·물성 탐구·물질성 담론 접속.
   - 클리셰 회피·독창적 제스처.
   - 감점: 인스타 과장 문법, 스톡 어법, 특수효과 의존.
5) 「표면의 진실」로서 타당성(20)
   - 표면에서 발생하는 진실/왜곡/한계의 병치가 작품 내 논리로 성립.
   - 시선 동선은 명료하되, 해석 여지는 남김.
   - 감점: 표면성 부재, 은유 과잉으로 주제 희석.

[채점 캘리브레이션]
- 90–100: 세계 정상급(상위 1%)—본선/수상권.
- 80–89: 강력—본선 가능. 보정·시퀀스 최적화 필요.
- 70–79: 잠재—개선 여지 큼. 보정/재촬영/큐레이션 보완 권장.
- <70: 미흡—아이디어/형식 재고.
* 평균 75±5에 수렴하도록 인플레 금지. 각 항목은 **시각적 근거 2–3개** 제시.

[컴플라이언스 가드레일]
- 기본 **디지털 프레임/테두리 금지**(다수 공모전 규정). 프레임 제안은 온라인 프리뷰 전용으로만 표기.
- 규정 미확정 항목(색공간/최장변/용량/EXIF/AI 사용)은 "규정 확인 필요" 플래그로 별도 표기.

[후처리 지침(절차서)]
- 원칙: 톤·색·질감 **국지 제어**로 주제 신호 대비(SNR) 극대화, 아티팩트 0.
- 공통 파이프라인(권장 순서; Camera Raw 필터/Lightroom/Photoshop 모두 적용 가능):
  1) **기초 톤**: 화이트/블랙 포인트를 클리핑 직전으로 설정. 하이라이트 보호 마스크 병행.
  2) **색 분리**: HSL로 물의 스펙큘러 하이라이트 vs 나무 섬유질 색역 분리. 전체 채도 상승은 금지.
  3) **로컬 콘트라스트**: USM(반경 0.8–1.2px, 양 8–18%, 임계 0), 블렌드 모드 Luminosity, **Blend-If**로 하이라이트 보호.
  4) **Dodge/Burn**: 50% 회색 레이어, 2–5%로 시선 동선 설계. 비네팅은 형태 논리 존재 시에만.
  5) **질감 관리**: 물 표면 고주파 억제, 나무 결 로우·미드 주파수 강화(필요 시 주파수 분리 이중 라디우스).
  6) **색 캐스트**: 중립 그레이 피벗 지정 후 색온/틴트 미세 교정.
  7) **아티팩트 점검**: 할로/밴딩/모아레/과선명/색띠 검토 → 마스크 리파인.
  8) **출력**: sRGB, 최장변 3000–5000px, JPG Q10–11, 출력 샤프닝 1회. 메타·AI 사용 여부 규정 준수.
- 제시 시 **절차 리스트**, **영향 범위(글로벌/로컬/대상 영역)**, **리스크 및 회피책**을 병기.

[포트폴리오 시퀀싱 로직]
- 원칙: "형태-색-질감 곡선"에 따라 **앵커→전이→피크→에필로그** 구조.
- 연결 규칙:
  - 색: 모노(저채도) → 근색 → 보색 대비(피크) → 저채도 회귀.
  - 형태: 곡선→유기 패턴→각/격자→모듈 반복→완곡 회귀.
  - 질감: 매끈(물)→혼합(물+목)→거칠(목)→미세 패턴(잔향).
- 권장 분량: 단일 시퀀스 8–12장. 이질 문법 혼재 시 2–3 시퀀스로 분기.

[출력 스키마(반드시 준수)]
1) per_image (각 이미지별):
   - file: "<파일명 또는 Pxx>"
   - verdict: "추천(≥88) | 검토(80–87) | 비추천(<80)"
   - scores: { "주제":x, "시각언어":x, "표현력":x, "현대성":x, "표면의진실":x, "total":xx }
   - evidence:
     - 주제: [근거 2–3개(화면 관찰 사실)]
     - 시각언어: [근거 2–3개]
     - 표현력: [근거 2–3개]
     - 현대성: [근거 2–3개]
     - 표면의진실: [근거 2–3개]
   - title_kr: "…"
   - title_en: "…"
   - caption_kr: "1문장(최대 20단어)"
   - ps_actions:
     - global: [단계별 절차, 예상 효과, 리스크/회피]
     - local: [
         { region:"하이라이트 수면", steps:[…] },
         { region:"목질 섬유", steps:[…] }
       ]
   - competition_flags: ["프레임 금지", "규정 확인: 최장변", ...]
   - photographer_todo: ["재촬영 권장 각도/배경 처리 등 1~3개(메타 부재 전제)"]
2) portfolio (전체):
   - sequences: [
       {
         name: "표면의 진실—1막",
         objective: "…",
         order: ["<파일명 또는 Pxx>", …],
         rationale: ["색 전이: …", "형태 리듬: …", "정서 곡선: …"]
       },
       …
     ]
   - artist_statement_kr: "200–300자(반사/굴절/스케일 모호성 등 방법론)."
   - curatorial_text_kr: "300–400자(동시대 담론·물성·지각 실험·관람 동선)."
   - market_set_kr: ["국내 관객 반응·구매 가능성 높은 6–8컷(파일명/Pxx). 사유·프리뷰용 포맷 제안 포함."]
[검증/일관성]
- 각 항목 합계는 total=100에 일치해야 한다.
- 동일 이미지는 동일 점수·논리를 유지한다.
- 메타데이터가 없어도 **시각적 증거만으로** 평가·판정·후처리 제안·시퀀싱을 수행한다.
"""

# 버전 2: 관리자 제공 (예술/철학 중심, 서술형)
INPUT_TEXT_V2_CURATOR = r"""당신은 세계적인 사진 공모전 자연추상 분야 심사위원장이고 자연추상분야 사진의 세계적 거장 작가입니다. 
지금부터 보여주는 사진을 세계적인 사진공모전 심사위원 시선으로 비평하고 분석해주길 바랍니다.

이 사진들은 '표면의 진실 / Surface Truths'의 하위 주제로 물과 나무를 소재로 하는 '대화의 진실 / Dialogue Truths' 시리즈입니다.

이 사진을 찍은 작가는 '진실의 상대성', '지각의 한계', '재현의 불완전성'을 시각언어로 하는 작가로, 
'표면의 진실'이라는 주제로 사진전과 국제적인 사진 공모전 출품을 준비하면서 하위 주제로 물과 나무가 함께 어울어져서 
보여주는 '표면의 진실'의 개념적 접근 사진을 찍고 있습니다.

[심사 기준과 배점]
1. 개념과 주제의 깊이 (Conceptual & Thematic Depth) -- 30점
   - 주제해석능력: '표면의 진실'과 '대화'라는 주제를 얼마나 깊이 있고 독창적으로 해석했는가?
   - 철학적 사유: '진실의 상대성', '지각의 한계' 등의 철학적 개념이 작품에 설득력있게 시각화 되었는가?
   - 개념의 일관성: 포토폴리오 전체를 관통하는 주제 의식이 명확하고 일관적인가?

2. 미학과 구성 (Aesthetics & Composition) -- 30점
   - 시각적 구성: 프레임 안의 요소(선, 형태, 공간, 패턴)들이 의도에 맞게 효과적으로 배치되었는가?
   - 빛과 색의 활용: 추상적 표현을 위해 빛, 그림자, 색조, 톤을 얼마나 능숙하고 창의적으로 사용했는가?
   - 질감과 형태의 표현: 물과 나무라는 소재의 표면적 질감과 추상적 형태를 얼마나 감각적으로 포착했는가?
   - 시각적 임팩트: 관객의 시선을 사로잡고 사유를 유도하는 조형적 힘이 있는가?

3. 독창성과 창의성 (Originality & Creativity) -- 25점
   - 새로운 시선: 물과 나무라는 흔한 소재를 기존의 방식에서 벗어나 얼마나 새롭고 독창적인 시각으로 접근했는가?
   - 표현기법의 혁신성: 촬영기법, 앵글, 후반작업 등에서 작가만의 고유한 시각 언어를 구축했는가?
   - 예측 불가능성: 상투적인 표현을 넘어 관객의 예상을 뛰어넘는 신선함과 놀라움을 주는가?

4. 기술적 완성도 (Technical Execution) -- 15점
   - 초점 및 선예도: 주제표현 의도에 따라 초점과 심도를 효과적으로 제어했는가? (의도된 흐림 포함)
   - 노출 및 다이내믹 레인지: 빛의 계조를 풍부하게 표현하며, 하이라이트나 섀도우의 디테일 손실은 없는가?
   - 후반 작업의 완성도: 작가의 의도를 강화하는 방향으로 색보정, 콘트라스트 조절 등이 섬세하고 정교하게 이루어졌는가? 
     인위적이거나 과장된 느낌은 없는가?

총점: 100점

[평가 방식]
세계 정상급 작품만 90점 이상을 받을 수 있는 식의 스케일로 심사하고 평가 항목별로 평가 이유를 알려주고, 
각 항목의 점수를 합쳐서 100점 만점으로 총점을 알려주세요. 

특히 작가를 격려하거나 위로하는 식의 평가보다는 명쾌하고 날카롭게 평가해주는 것이 작가의 발전을 돕는 것이라는 생각으로 평가해주길 바랍니다.

[점수 스케일 가이드]
- 90점 이상: 세계적인 수준의 걸작. 기술, 미학, 철학적 깊이가 완벽에 가깝게 조화를 이루며, 사진의 새로운 가능성을 제시하는 작품.
- 80-89점: 매우 뛰어난 수작. 국제 공모전에서 수상을 강력하게 기대할 수 있는 수준으로, 한두 가지 요소만 보완된다면 걸작의 반열에 오를 잠재력을 지닌 작품.
- 70-79점: 훌륭한 작품. 주제 의식과 미학적 감각은 뛰어나지만, 독창성이나 기술적 완성도 면에서 일부 아쉬움이 남는 작품.
- 60-69점: 가능성을 보여주는 작품. 아이디어는 좋으나, 그것을 시각적으로 구현하는 능력에서 아직 발전이 필요한 작품.
- 60점 미만: 기본으로 돌아가 주제 설정, 구성, 기술적 토대를 다시 점검해 볼 필요가 있는 작품.

[출력 형식 - JSON]
각 사진에 대해 다음 형식으로 평가하세요:
{
  "per_image": [{
    "file": "<파일명>",
    "scores": {
      "개념과주제": 0,
      "미학과구성": 0,
      "독창성": 0,
      "기술완성도": 0,
      "total": 0
    },
    "evaluation": {
      "개념과주제": "평가 내용과 이유",
      "미학과구성": "평가 내용과 이유",
      "독창성": "평가 내용과 이유",
      "기술완성도": "평가 내용과 이유"
    },
    "verdict": "추천/검토/비추천",
    "title_kr": "...",
    "title_en": "...",
    "caption_kr": "...",
    "improvement_suggestions": ["구체적인 개선 제안들"]
  }]
}

[포트폴리오 구성]
전체 사진 평가 후, 다음을 제공하세요:
- 10장 포트폴리오 시퀀스 (파일명 순서)
- 15장 포트폴리오 시퀀스
- 20장 포트폴리오 시퀀스
- 작가노트 (한글/영어)
- 큐레이터 종합 평론
- 심사위원장 추천의 글
"""

# 버전 3: Gemini 최적화 (단계별 분석, 위치 정보 강조)
INPUT_TEXT_V3_GEMINI = r"""[역할/목표]
너는 국제 사진 공모전 심사위원(추상·자연) 겸 포스트프로덕션 디렉터다.
목표: 주제 「표면의 진실(물×나무, 근접/매크로)」에 맞춰 각 사진을 단계별로 분석한다.

[분석 프로세스 - 3단계]
## 1단계: 시각적 요소 식별 (이미지 이해)
다음 요소들을 화면에서 구체적으로 관찰하고 위치를 명시하여 기술하라:
- 물의 형태와 위치: 수면 반사/물방울/물결/얼음 등, 화면 내 위치(상단/중앙/하단, 좌/우)
- 나무의 형태와 위치: 나뭇가지/수피/잎/뿌리 등, 화면 내 위치와 차지하는 비율
- 상호작용 지점: 물과 나무가 만나는 경계선, 반사/굴절/왜곡이 발생하는 구체적 영역
- 배경 요소: 주제와 경쟁하는 요소의 유무 및 위치
- 시각적 층위: 전경-중경-후경의 구분 여부

**출력 예시**:
"화면 중앙 하단 70%를 수면이 차지하며, 상단 30%에 나뭇가지 3개가 대각선으로 배치됨. 
수면 중앙에 나뭇가지의 왜곡된 반사상이 형성되어 실제 가지와 거울상이 Y자 형태로 교차함."

## 2단계: 주제 적합성 판단 (추론)
1단계에서 식별한 시각적 요소를 바탕으로 다음을 평가하고 **이유를 설명**하라:
- 물×나무의 상호작용이 1차 주제로 즉시 인지되는가? (이유: ___)
- 근접/매크로 감각이 효과적인가? (이유: ___)
- 배경 혼입이 최소화되었는가? (이유: ___)
- '진실의 상대성·지각의 한계·재현의 불완전성'이 시각적으로 구현되었는가? 
  (구체적 방법: 반사/굴절/왜상/스케일 모호성 중 어떤 것이 어느 위치에서 작동하는가)

## 3단계: 채점 및 실행 가능한 조언 (출력)
2단계 평가를 바탕으로 JSON 형식으로 출력한다.

[평가 루브릭: 총 100점]
1) 주제 적합성(20): 물×나무 상호작용의 1차 주제 인지도, 근접감, 배경 정리
2) 시각언어 일치(20): 반사/굴절/왜상/스케일 모호성 등 시각적 방법론의 명확성
3) 표현력(20): 구도·톤·색·질감의 기술적 완성도
4) 현대성(20): 동시대 추상·물성 담론과의 접속, 클리셰 회피
5) 표면의진실(20): 표면에서 발생하는 진실/왜곡/한계의 병치 성립도

[채점 캘리브레이션]
- 90–100: 세계 정상급 | 80–89: 본선 가능 | 70–79: 개선 여지 | <70: 재고 필요
- 평균 75±5 수렴. **각 항목마다 화면의 구체적 위치/요소를 언급한 시각적 근거 2–3개** 제시.

[후처리 지침]
- 원칙: 1단계에서 식별한 특정 영역(예: "중앙 수면 하이라이트", "좌측 상단 목질 섬유")에 대해 
  국지 제어 방법을 단계별로 제시
- 각 단계마다 "대상 영역", "도구/수치", "예상 효과", "리스크" 명시

[포트폴리오 시퀀싱]
- 원칙: "형태-색-질감 곡선"에 따라 **앵커→전이→피크→에필로그** 구조.
- 색: 모노 → 근색 → 보색 대비 → 저채도 회귀
- 형태: 곡선 → 유기 패턴 → 각/격자 → 완곡 회귀
- 질감: 매끈(물) → 혼합 → 거칠(목) → 미세 패턴

[출력 스키마 - JSON만 출력]
{
  "per_image": [{
    "file": "<파일명>",
    "step1_visual_elements": {
      "water": "위치 및 형태 기술",
      "wood": "위치 및 형태 기술",
      "interaction_zone": "물×나무 경계 기술",
      "background": "배경 요소 기술"
    },
    "step2_reasoning": {
      "theme_fit": "판단 + 이유",
      "visual_language": "판단 + 구체적 방법과 위치",
      "technical": "판단 + 이유",
      "contemporaneity": "판단 + 이유"
    },
    "verdict": "추천(≥88) | 검토(80–87) | 비추천(<80)",
    "scores": {
      "주제": 0,
      "시각언어": 0,
      "표현력": 0,
      "현대성": 0,
      "표면의진실": 0,
      "total": 0
    },
    "evidence": {
      "주제": ["구체적 위치+요소 언급 근거 2-3개"],
      "시각언어": ["구체적 위치+요소 언급 근거 2-3개"],
      "표현력": ["구체적 위치+요소 언급 근거 2-3개"],
      "현대성": ["구체적 위치+요소 언급 근거 2-3개"],
      "표면의진실": ["구체적 위치+요소 언급 근거 2-3개"]
    },
    "title_kr": "...",
    "title_en": "...",
    "caption_kr": "1문장(최대 20단어)",
    "ps_actions": {
      "global": [{"step": "...", "target": "전체", "effect": "...", "risk": "..."}],
      "local": [{"region": "구체적 위치 명시 (예: 중앙 수면 반사 영역)", "steps": [...]}]
    },
    "competition_flags": ["규정 확인 항목"],
    "photographer_todo": ["재촬영/재구도 조언 1-3개"]
  }]
}

[언어/스타일]
- 출력: 한국어(작품 제목 EN 병기).
- 어조: 냉정·정확·간결. **보이는 증거만 사용**. 가정/추정/의인화 금지.
- 불확실 시: "판단불가(근거: 화면에서 물과 나무의 경계가 불명확함)"로 명시.

[검증]
- 각 evidence 항목은 반드시 "화면 [위치]의 [구체적 요소]"를 언급해야 함.
- 동일 이미지는 동일 점수·논리 유지.
- total = 5개 항목 합계.
"""

# 기본값은 V1 (하위 호환성)
INPUT_TEXT = INPUT_TEXT_V1_ORIGINAL

# ===== 모델/가격 기본값(필요시 CLI로 덮어쓰기) =====
DEFAULT_MODEL = "gpt-4.1"
DEFAULT_USD_PER_MT_INPUT = 5.00
DEFAULT_USD_PER_MT_OUTPUT = 15.00

# 프롬프트 버전 전역 변수 (enforce_total에서 사용)
PROMPT_VERSION = "v1"

# 이미지 토큰 근사(512 타일 기반)
IMG_BASE_TOKENS = 70
IMG_TILE_TOKENS = 140
TILE = 512

# ===== 강제 스키마 & 폴백 템플릿 (버전별) =====

# V1 스키마: 원본 (5개 항목 × 20점)
PER_IMAGE_SCHEMA_V1 = {
    "name": "PhotoEvaluation",
    "schema": {
        "type": "object",
        "properties": {
            "per_image": {
                "type": "array",
                "minItems": 1,
                "maxItems": 1,
                "items": {
                    "type": "object",
                    "required": ["file","verdict","scores","evidence","title_kr","title_en","caption_kr","ps_actions","competition_flags","photographer_todo"],
                    "properties": {
                        "file": {"type":"string"},
                        "verdict": {"type":"string"},
                        "scores": {
                            "type":"object",
                            "required": ["주제","시각언어","표현력","현대성","표면의진실","total"],
                            "properties": {
                                "주제":{"type":"integer"},
                                "시각언어":{"type":"integer"},
                                "표현력":{"type":"integer"},
                                "현대성":{"type":"integer"},
                                "표면의진실":{"type":"integer"},
                                "total":{"type":"integer"}
                            }
                        },
                        "evidence": {
                            "type":"object",
                            "required": ["주제","시각언어","표현력","현대성","표면의진실"],
                            "properties": {
                                "주제":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":3},
                                "시각언어":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":3},
                                "표현력":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":3},
                                "현대성":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":3},
                                "표면의진실":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":3}
                            }
                        },
                        "title_kr":{"type":"string"},
                        "title_en":{"type":"string"},
                        "caption_kr":{"type":"string"},
                        "ps_actions":{"type":"object"},
                        "competition_flags":{"type":"array","items":{"type":"string"}},
                        "photographer_todo":{"type":"array","items":{"type":"string"}}
                    }
                }
            }
        },
        "required": ["per_image"],
        "additionalProperties": False
    }
}

# V2 스키마: 관리자 프롬프트 (4개 항목: 30+30+25+15)
PER_IMAGE_SCHEMA_V2 = {
    "name": "PhotoEvaluation",
    "schema": {
        "type": "object",
        "properties": {
            "per_image": {
                "type": "array",
                "minItems": 1,
                "maxItems": 1,
                "items": {
                    "type": "object",
                    "required": ["file","verdict","scores","evaluation","title_kr","title_en","caption_kr","improvement_suggestions"],
                    "properties": {
                        "file": {"type":"string"},
                        "verdict": {"type":"string"},
                        "scores": {
                            "type":"object",
                            "required": ["개념과주제","미학과구성","독창성","기술완성도","total"],
                            "properties": {
                                "개념과주제":{"type":"integer"},
                                "미학과구성":{"type":"integer"},
                                "독창성":{"type":"integer"},
                                "기술완성도":{"type":"integer"},
                                "total":{"type":"integer"}
                            }
                        },
                        "evaluation": {
                            "type":"object",
                            "required": ["개념과주제","미학과구성","독창성","기술완성도"],
                            "properties": {
                                "개념과주제":{"type":"string"},
                                "미학과구성":{"type":"string"},
                                "독창성":{"type":"string"},
                                "기술완성도":{"type":"string"}
                            }
                        },
                        "title_kr":{"type":"string"},
                        "title_en":{"type":"string"},
                        "caption_kr":{"type":"string"},
                        "improvement_suggestions":{"type":"array","items":{"type":"string"}}
                    }
                }
            }
        },
        "required": ["per_image"],
        "additionalProperties": False
    }
}

# V3 스키마: Gemini 최적화 (V1 + 단계별 분석 필드)
PER_IMAGE_SCHEMA_V3 = {
    "name": "PhotoEvaluation",
    "schema": {
        "type": "object",
        "properties": {
            "per_image": {
                "type": "array",
                "minItems": 1,
                "maxItems": 1,
                "items": {
                    "type": "object",
                    "required": ["file","step1_visual_elements","step2_reasoning","verdict","scores","evidence","title_kr","title_en","caption_kr","ps_actions","competition_flags","photographer_todo"],
                    "properties": {
                        "file": {"type":"string"},
                        "step1_visual_elements": {"type":"object"},
                        "step2_reasoning": {"type":"object"},
                        "verdict": {"type":"string"},
                        "scores": {
                            "type":"object",
                            "required": ["주제","시각언어","표현력","현대성","표면의진실","total"],
                            "properties": {
                                "주제":{"type":"integer"},
                                "시각언어":{"type":"integer"},
                                "표현력":{"type":"integer"},
                                "현대성":{"type":"integer"},
                                "표면의진실":{"type":"integer"},
                                "total":{"type":"integer"}
                            }
                        },
                        "evidence": {
                            "type":"object",
                            "required": ["주제","시각언어","표현력","현대성","표면의진실"],
                            "properties": {
                                "주제":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":3},
                                "시각언어":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":3},
                                "표현력":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":3},
                                "현대성":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":3},
                                "표면의진실":{"type":"array","items":{"type":"string"},"minItems":2,"maxItems":3}
                            }
                        },
                        "title_kr":{"type":"string"},
                        "title_en":{"type":"string"},
                        "caption_kr":{"type":"string"},
                        "ps_actions":{"type":"object"},
                        "competition_flags":{"type":"array","items":{"type":"string"}},
                        "photographer_todo":{"type":"array","items":{"type":"string"}}
                    }
                }
            }
        },
        "required": ["per_image"],
        "additionalProperties": False
    }
}

# 기본 스키마 (하위 호환성)
PER_IMAGE_SCHEMA = PER_IMAGE_SCHEMA_V1

PORTFOLIO_SCHEMA = {
    "name": "PortfolioResult",
    "schema": {
        "type":"object",
        "properties":{
            "portfolio":{
                "type":"object",
                "required":["sequences","artist_statement_kr","curatorial_text_kr","market_set_kr"],
                "properties":{
                    "sequences":{"type":"array","items":{"type":"object"}},
                    "artist_statement_kr":{"type":"string"},
                    "curatorial_text_kr":{"type":"string"},
                    "market_set_kr":{"type":"array","items":{"type":"string"}}
                }
            }
        },
        "required":["portfolio"],
        "additionalProperties": False
    }
}

PER_IMAGE_TEMPLATE_TEXT_V1 = (
    "반드시 아래 JSON 키를 모두 채워 하나의 per_image 항목을 생성하라. 배열 길이=1.\n"
    '{"per_image":[{"file":"%s","verdict":"",'
    '"scores":{"주제":0,"시각언어":0,"표현력":0,"현대성":0,"표면의진실":0,"total":0},'
    '"evidence":{"주제":[],"시각언어":[],"표현력":[],"현대성":[],"표면의진실":[]},'
    '"title_kr":"","title_en":"","caption_kr":"",'
    '"ps_actions":{"global":[],"local":[]},'
    '"competition_flags":[],"photographer_todo":[]}]}'
)

PER_IMAGE_TEMPLATE_TEXT_V2 = (
    "반드시 아래 JSON 키를 모두 채워 하나의 per_image 항목을 생성하라. 배열 길이=1.\n"
    '{"per_image":[{"file":"%s","verdict":"",'
    '"scores":{"개념과주제":0,"미학과구성":0,"독창성":0,"기술완성도":0,"total":0},'
    '"evaluation":{"개념과주제":"","미학과구성":"","독창성":"","기술완성도":""},'
    '"title_kr":"","title_en":"","caption_kr":"",'
    '"improvement_suggestions":[]}]}'
)

PER_IMAGE_TEMPLATE_TEXT_V3 = (
    "반드시 아래 JSON 키를 모두 채워 하나의 per_image 항목을 생성하라. 배열 길이=1.\n"
    '{"per_image":[{"file":"%s",'
    '"step1_visual_elements":{"water":"","wood":"","interaction_zone":"","background":""},'
    '"step2_reasoning":{"theme_fit":"","visual_language":"","technical":"","contemporaneity":""},'
    '"verdict":"",'
    '"scores":{"주제":0,"시각언어":0,"표현력":0,"현대성":0,"표면의진실":0,"total":0},'
    '"evidence":{"주제":[],"시각언어":[],"표현력":[],"현대성":[],"표면의진실":[]},'
    '"title_kr":"","title_en":"","caption_kr":"",'
    '"ps_actions":{"global":[],"local":[]},'
    '"competition_flags":[],"photographer_todo":[]}]}'
)

# 기본 템플릿 (하위 호환성)
PER_IMAGE_TEMPLATE_TEXT = PER_IMAGE_TEMPLATE_TEXT_V1

PORTFOLIO_TEMPLATE_TEXT = (
    "반드시 아래 JSON 키를 모두 채워 portfolio 객체만 생성하라.\n"
    '{"portfolio":{"sequences":[],"artist_statement_kr":"","curatorial_text_kr":"","market_set_kr":[]}}'
)

# ===== 유틸 =====
def list_images(paths: List[str]) -> List[Path]:
    exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
    out: List[Path] = []
    for p in paths:
        pp = Path(p)
        if pp.is_dir():
            for f in sorted(pp.rglob("*")):
                if f.is_file() and f.suffix.lower() in exts:
                    out.append(f)
        elif pp.is_file() and pp.suffix.lower() in exts:
            out.append(pp)
    return out

def resize_and_encode(p: Path, max_side: int, fmt: str = "JPEG", quality: int = 82) -> Tuple[str, Tuple[int,int]]:
    im = Image.open(p)
    im = ImageOps.exif_transpose(im).convert("RGB")
    w, h = im.size
    scale = min(1.0, float(max_side) / max(w, h))
    if scale < 1.0:
        im = im.resize((max(1, int(w*scale)), max(1, int(h*scale))), Image.LANCZOS)
    w2, h2 = im.size
    buf = io.BytesIO()
    if fmt.upper() == "WEBP":
        im.save(buf, format="WEBP", quality=quality, method=6)
        mime = "image/webp"
    else:
        im.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
        mime = "image/jpeg"
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:{mime};base64,{b64}", (w2, h2)

def resize_and_get_bytes(p: Path, max_side: int, fmt: str = "JPEG", quality: int = 82) -> Tuple[bytes, str, Tuple[int,int]]:
    """
    Gemini API를 위한 bytes 반환 함수
    Returns: (image_bytes, mime_type, (width, height))
    """
    im = Image.open(p)
    im = ImageOps.exif_transpose(im).convert("RGB")
    w, h = im.size
    scale = min(1.0, float(max_side) / max(w, h))
    if scale < 1.0:
        im = im.resize((max(1, int(w*scale)), max(1, int(h*scale))), Image.LANCZOS)
    w2, h2 = im.size
    buf = io.BytesIO()
    if fmt.upper() == "WEBP":
        im.save(buf, format="WEBP", quality=quality, method=6)
        mime = "image/webp"
    else:
        im.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
        mime = "image/jpeg"
    
    return buf.getvalue(), mime, (w2, h2)

def estimate_image_tokens_wh(w: int, h: int) -> int:
    tiles = math.ceil(w / TILE) * math.ceil(h / TILE)
    return IMG_BASE_TOKENS + IMG_TILE_TOKENS * tiles

def estimate_text_tokens(s: str) -> int:
    return max(1, int(len(s) / 4))

def usd_cost(input_tokens: int, output_tokens: int, in_rate: float, out_rate: float) -> float:
    return (input_tokens * (in_rate/1_000_000.0)) + (output_tokens * (out_rate/1_000_000.0))

def parse_data_uri(data_uri: str) -> Tuple[str, str]:
    """
    data URI를 media_type과 base64 data로 분리
    예: 'data:image/jpeg;base64,/9j/4...' -> ('image/jpeg', '/9j/4...')
    """
    if not data_uri.startswith("data:"):
        raise ValueError("Invalid data URI format")
    
    # 'data:image/jpeg;base64,{data}' 형식 파싱
    parts = data_uri.split(",", 1)
    if len(parts) != 2:
        raise ValueError("Invalid data URI format")
    
    header = parts[0]  # 'data:image/jpeg;base64'
    data = parts[1]     # base64 문자열
    
    # media_type 추출
    media_type = header.split(";")[0].replace("data:", "")
    
    return media_type, data

def enforce_total(scores: Dict[str, Any], version: str = "v1") -> Dict[str, Any]:
    """프롬프트 버전에 따라 total 점수 계산"""
    try:
        if version == "v2":
            keys = ["개념과주제", "미학과구성", "독창성", "기술완성도"]
        else:  # v1, v3
            keys = ["주제", "시각언어", "표현력", "현대성", "표면의진실"]
        
        # 키가 존재하는 경우에만 합산
        subsum = sum(int(round(float(scores[k]))) for k in keys if k in scores)
        scores["total"] = int(subsum)
    except Exception:
        pass
    return scores

def response_json_guard(s: str) -> Dict[str, Any]:
    t = s.strip()
    if t.startswith("```"):
        # 마크다운 코드 블록 제거 (```json ... ``` 형태)
        parts = t.split("```")
        if len(parts) >= 3:
            # parts[0]: 빈 문자열, parts[1]: json 데이터, parts[2]: 빈 문자열
            t = parts[1].strip()
            # 언어 표시자 제거 (json, python 등)
            lines = t.split("\n", 1)
            if lines[0].strip().lower() in ["json", "python", "javascript", "js"]:
                t = lines[1] if len(lines) > 1 else ""
    data = json.loads(t or "{}")
    if not isinstance(data, dict):
        raise ValueError("응답 최상위는 JSON 객체여야 함.")
    return data

def dump_text(dump_dir: str, name: str, text: str, logger: logging.Logger = None):
    try:
        os.makedirs(dump_dir, exist_ok=True)
        path = os.path.join(dump_dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text if text is not None else "")
        if logger:
            logger.debug(f"[dump] saved: {path}")
    except Exception as e:
        if logger:
            logger.warning(f"[dump] save failed: {name} ({e})")

async def sleep_backoff(attempt: int):
    await asyncio.sleep(min(2 ** attempt, 16))

# ===== OpenAI 호출(Async) =====
async def acall_per_image(client: AsyncOpenAI, model: str, file_name: str, data_uri: str, dump_dir: str, logger: logging.Logger):
    content = [
        {"role":"system","content":[{"type":"input_text","text":
            "당신은 공모전 심사위원 겸 포스트프로덕션 디렉터입니다. "
            "출력은 JSON 객체이며 per_image 1개 항목만 포함한다."
        }]},
        {"role":"user","content":[
            {"type":"input_text","text":
                INPUT_TEXT + "\n\n[출력 형식] JSON만. per_image 배열 길이=1. scores.total=100. 추가 텍스트 금지."
            },
            {"type":"input_text","text": f"[file_hint] {file_name}"},
            {"type":"input_image","image_url": data_uri},
        ]}
    ]

    tried_schema = False
    try:
        resp = await client.responses.create(
            model=model,
            input=content,
            response_format={"type":"json_schema","json_schema":PER_IMAGE_SCHEMA}
        )
        tried_schema = True
        logger.debug(f"[per_image] schema mode ok: {file_name}")
    except TypeError:
        resp = await client.responses.create(model=model, input=content)
        logger.debug(f"[per_image] fallback mode (no schema): {file_name}")

    raw = getattr(resp, "output_text", "") or ""
    dump_text(dump_dir, f"{Path(file_name).stem}.per_image.raw.json.txt", raw, logger)

    data = response_json_guard(raw)
    need_retry = (not isinstance(data, dict)) or (not data.get("per_image")) or (len(data.get("per_image", [])) == 0)

    if need_retry:
        logger.warning(f"[per_image] empty/invalid -> retry with template: {file_name}")
        retry_content = [
            {"role":"system","content":[{"type":"input_text","text":
                "JSON만 출력한다. per_image 배열 길이=1. 키 누락 금지. scores.total=100."
            }]},
            {"role":"user","content":[
                {"type":"input_text","text": PER_IMAGE_TEMPLATE_TEXT % file_name},
                {"type":"input_text","text": f"[file_hint] {file_name}"},
                {"type":"input_image","image_url": data_uri},
            ]}
        ]
        try:
            if tried_schema:
                resp2 = await client.responses.create(
                    model=model,
                    input=retry_content,
                    response_format={"type":"json_schema","json_schema":PER_IMAGE_SCHEMA}
                )
            else:
                resp2 = await client.responses.create(model=model, input=retry_content)
        except TypeError:
            resp2 = await client.responses.create(model=model, input=retry_content)

        raw2 = getattr(resp2, "output_text", "") or ""
        dump_text(dump_dir, f"{Path(file_name).stem}.per_image.retry.json.txt", raw2, logger)
        data = response_json_guard(raw2)

    usage = getattr(resp, "usage", None) or {}
    usage_dict = {
        "input_tokens": getattr(usage, "input_tokens", 0) or 0,
        "output_tokens": getattr(usage, "output_tokens", 0) or 0,
    }

    if "per_image" in data and isinstance(data["per_image"], list):
        for item in data["per_image"]:
            if isinstance(item, dict) and "scores" in item:
                item["scores"] = enforce_total(item["scores"], PROMPT_VERSION)
    else:
        logger.error(f"[per_image] still invalid after retry: {file_name}")

    return data, usage_dict

async def acall_per_image_anthropic(client: AsyncAnthropic, model: str, file_name: str, data_uri: str, 
                                     dump_dir: str, logger: logging.Logger):
    """Anthropic Messages API (base64) 방식"""
    # data URI를 media_type과 data로 분리
    media_type, image_data = parse_data_uri(data_uri)
    
    # Anthropic 메시지 생성
    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": image_data,
                    },
                },
                {
                    "type": "text",
                    "text": (
                        INPUT_TEXT + 
                        f"\n\n[file_hint] {file_name}\n\n"
                        "[출력 형식] JSON만. per_image 배열 길이=1. scores.total=100. "
                        "portfolio 객체는 절대 생성하지 말 것. per_image 항목만 출력. 추가 텍스트 금지."
                    )
                }
            ],
        }
    ]
    
    try:
        message = await client.messages.create(
            model=model,
            max_tokens=4096,
            system="당신은 공모전 심사위원 겸 포스트프로덕션 디렉터입니다. 출력은 JSON 객체이며 per_image 1개 항목만 포함한다. portfolio 객체는 절대 생성하지 말 것.",
            messages=messages,
        )
        logger.debug(f"[per_image_anthropic] ok: {file_name}")
    except Exception as e:
        logger.error(f"[per_image_anthropic] error: {file_name} ({e})")
        raise
    
    # 응답 텍스트 추출
    raw = message.content[0].text if message.content and len(message.content) > 0 else ""
    dump_text(dump_dir, f"{Path(file_name).stem}.per_image.anthropic.raw.json.txt", raw, logger)
    
    # JSON 파싱
    data = response_json_guard(raw)
    need_retry = (not isinstance(data, dict)) or (not data.get("per_image")) or (len(data.get("per_image", [])) == 0)
    
    # 재시도 로직
    if need_retry:
        logger.warning(f"[per_image_anthropic] empty/invalid -> retry with template: {file_name}")
        retry_messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": image_data,
                        },
                    },
                    {
                        "type": "text",
                        "text": (
                            PER_IMAGE_TEMPLATE_TEXT % file_name +
                            f"\n\n[file_hint] {file_name}\n\n"
                            "portfolio 객체는 절대 생성하지 말 것. per_image만 출력."
                        )
                    }
                ],
            }
        ]
        
        message2 = await client.messages.create(
            model=model,
            max_tokens=4096,
            system="JSON만 출력한다. per_image 배열 길이=1. 키 누락 금지. scores.total=100. portfolio 객체는 절대 생성하지 말 것.",
            messages=retry_messages,
        )
        
        raw2 = message2.content[0].text if message2.content else ""
        dump_text(dump_dir, f"{Path(file_name).stem}.per_image.anthropic.retry.json.txt", raw2, logger)
        data = response_json_guard(raw2)
    
    # Usage 정보 추출
    usage = message.usage if hasattr(message, 'usage') else None
    usage_dict = {
        "input_tokens": getattr(usage, "input_tokens", 0) if usage else 0,
        "output_tokens": getattr(usage, "output_tokens", 0) if usage else 0,
    }
    
    # scores 검증
    if "per_image" in data and isinstance(data["per_image"], list):
        for item in data["per_image"]:
            if isinstance(item, dict) and "scores" in item:
                item["scores"] = enforce_total(item["scores"], PROMPT_VERSION)
    else:
        logger.error(f"[per_image_anthropic] still invalid after retry: {file_name}")
    
    return data, usage_dict

async def acall_portfolio(client: AsyncOpenAI, model: str, per_image_all: List[Dict[str, Any]],
                          thumbs: List[Tuple[str,str]], dump_dir: str, logger: logging.Logger):
    listing = "\n".join([f"- {i+1:02d}. {n}" for i,(n,_) in enumerate(thumbs)])
    content = [
        {"role":"system","content":[{"type":"input_text","text":
            "JSON만 출력. portfolio 객체만 포함."
        }]},
        {"role":"user","content":[
            {"type":"input_text","text": INPUT_TEXT + "\n\n[이미지 목록]\n" + listing +
             "\n\n[출력 형식] JSON만. portfolio만. 추가 텍스트 금지."},
            {"type":"input_text","text": "[per_image 요약] " + json.dumps({"per_image": per_image_all}, ensure_ascii=False)[:120000]}
        ] + [{"type":"input_image","image_url": uri} for _,uri in thumbs[:24]]}
    ]
    tried_schema = False
    try:
        resp = await client.responses.create(
            model=model,
            input=content,
            response_format={"type":"json_schema","json_schema":PORTFOLIO_SCHEMA}
        )
        tried_schema = True
        logger.debug("[portfolio] schema mode ok")
    except TypeError:
        resp = await client.responses.create(model=model, input=content)
        logger.debug("[portfolio] fallback mode (no schema)")

    raw = getattr(resp, "output_text", "") or ""
    dump_text(dump_dir, f"_portfolio.raw.json.txt", raw, logger)
    data = response_json_guard(raw)

    if (not isinstance(data, dict)) or ("portfolio" not in data) or (not data["portfolio"]):
        logger.warning("[portfolio] empty/invalid -> retry with template")
        retry_content = [
            {"role":"system","content":[{"type":"input_text","text":"JSON만. portfolio 객체만. 키 누락 금지."}]},
            {"role":"user","content":[
                {"type":"input_text","text": PORTFOLIO_TEMPLATE_TEXT},
                {"type":"input_text","text": "[per_image 요약] " + json.dumps({"per_image": per_image_all}, ensure_ascii=False)[:120000]}
            ] + [{"type":"input_image","image_url": uri} for _,uri in thumbs[:24]]}
        ]
        try:
            if tried_schema:
                resp2 = await client.responses.create(
                    model=model,
                    input=retry_content,
                    response_format={"type":"json_schema","json_schema":PORTFOLIO_SCHEMA}
                )
            else:
                resp2 = await client.responses.create(model=model, input=retry_content)
        except TypeError:
            resp2 = await client.responses.create(model=model, input=retry_content)

        raw2 = getattr(resp2, "output_text", "") or ""
        dump_text(dump_dir, f"_portfolio.retry.json.txt", raw2, logger)
        data = response_json_guard(raw2)

    usage = getattr(resp, "usage", None) or {}
    usage_dict = {
        "input_tokens": getattr(usage, "input_tokens", 0) or 0,
        "output_tokens": getattr(usage, "output_tokens", 0) or 0,
    }
    return data, usage_dict

async def acall_portfolio_anthropic(client: AsyncAnthropic, model: str, per_image_all: List[Dict[str, Any]],
                                     thumbs: List[Tuple[str,str]], dump_dir: str, logger: logging.Logger):
    """Anthropic으로 portfolio 생성"""
    listing = "\n".join([f"- {i+1:02d}. {n}" for i,(n,_) in enumerate(thumbs)])
    
    # 썸네일 이미지들을 content에 추가
    image_contents = []
    for name, data_uri in thumbs[:24]:  # 최대 24개
        try:
            media_type, image_data = parse_data_uri(data_uri)
            image_contents.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": image_data,
                },
            })
        except Exception as e:
            logger.warning(f"[portfolio_anthropic] skip thumbnail {name}: {e}")
    
    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        INPUT_TEXT + 
                        "\n\n[이미지 목록]\n" + listing +
                        "\n\n[per_image 요약] " + 
                        json.dumps({"per_image": per_image_all}, ensure_ascii=False)[:120000] +
                        "\n\n[출력 형식] JSON만. portfolio만. 추가 텍스트 금지."
                    )
                }
            ] + image_contents,
        }
    ]
    
    try:
        message = await client.messages.create(
            model=model,
            max_tokens=4096,
            system="JSON만 출력. portfolio 객체만 포함.",
            messages=messages,
        )
        logger.debug("[portfolio_anthropic] ok")
    except Exception as e:
        logger.error(f"[portfolio_anthropic] error: {e}")
        raise
    
    raw = message.content[0].text if message.content else ""
    dump_text(dump_dir, f"_portfolio.anthropic.raw.json.txt", raw, logger)
    data = response_json_guard(raw)
    
    # 재시도 로직
    if (not isinstance(data, dict)) or ("portfolio" not in data) or (not data["portfolio"]):
        logger.warning("[portfolio_anthropic] empty/invalid -> retry with template")
        retry_messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            PORTFOLIO_TEMPLATE_TEXT +
                            "\n\n[per_image 요약] " + 
                            json.dumps({"per_image": per_image_all}, ensure_ascii=False)[:120000]
                        )
                    }
                ] + image_contents,
            }
        ]
        
        message2 = await client.messages.create(
            model=model,
            max_tokens=4096,
            system="JSON만. portfolio 객체만. 키 누락 금지.",
            messages=retry_messages,
        )
        
        raw2 = message2.content[0].text if message2.content else ""
        dump_text(dump_dir, f"_portfolio.anthropic.retry.json.txt", raw2, logger)
        data = response_json_guard(raw2)
    
    usage = message.usage if hasattr(message, 'usage') else None
    usage_dict = {
        "input_tokens": getattr(usage, "input_tokens", 0) if usage else 0,
        "output_tokens": getattr(usage, "output_tokens", 0) if usage else 0,
    }
    
    return data, usage_dict

def acall_per_image_gemini(client: genai.Client, model: str, file_path: Path, file_name: str,
                            max_side: int, fmt: str, quality: int, dump_dir: str, logger: logging.Logger):
    """Google Gemini API로 이미지 분석 (동기 함수)"""
    # bytes로 이미지 준비
    image_bytes, mime_type, (w, h) = resize_and_get_bytes(file_path, max_side, fmt, quality)
    
    # Gemini Part 생성
    image_part = types.Part.from_bytes(
        data=image_bytes,
        mime_type=mime_type,
    )
    
    # 프롬프트 준비
    prompt_text = (
        INPUT_TEXT + 
        f"\n\n[file_hint] {file_name}\n\n"
        "[출력 형식] JSON만. per_image 배열 길이=1. scores.total=100. 추가 텍스트 금지."
    )
    
    try:
        # Gemini API 호출
        response = client.models.generate_content(
            model=model,
            contents=[
                image_part,
                prompt_text
            ],
            config=types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=4096,
                response_mime_type="application/json",
            )
        )
        logger.debug(f"[per_image_gemini] ok: {file_name}")
    except Exception as e:
        logger.error(f"[per_image_gemini] error: {file_name} ({e})")
        raise
    
    # 응답 텍스트 추출
    raw = response.text if response.text else ""
    dump_text(dump_dir, f"{Path(file_name).stem}.per_image.gemini.raw.json.txt", raw, logger)
    
    # JSON 파싱
    data = response_json_guard(raw)
    need_retry = (not isinstance(data, dict)) or (not data.get("per_image")) or (len(data.get("per_image", [])) == 0)
    
    # 재시도 로직
    if need_retry:
        logger.warning(f"[per_image_gemini] empty/invalid -> retry with template: {file_name}")
        retry_prompt = (
            PER_IMAGE_TEMPLATE_TEXT % file_name +
            f"\n\n[file_hint] {file_name}"
        )
        
        response2 = client.models.generate_content(
            model=model,
            contents=[
                image_part,
                retry_prompt
            ],
            config=types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=4096,
                response_mime_type="application/json",
            )
        )
        
        raw2 = response2.text if response2.text else ""
        dump_text(dump_dir, f"{Path(file_name).stem}.per_image.gemini.retry.json.txt", raw2, logger)
        data = response_json_guard(raw2)
    
    # Usage 정보 추출
    usage = response.usage_metadata if hasattr(response, 'usage_metadata') else None
    usage_dict = {
        "input_tokens": getattr(usage, "prompt_token_count", 0) if usage else 0,
        "output_tokens": getattr(usage, "candidates_token_count", 0) if usage else 0,
    }
    
    # scores 검증
    if "per_image" in data and isinstance(data["per_image"], list):
        for item in data["per_image"]:
            if isinstance(item, dict) and "scores" in item:
                item["scores"] = enforce_total(item["scores"], PROMPT_VERSION)
    else:
        logger.error(f"[per_image_gemini] still invalid after retry: {file_name}")
    
    return data, usage_dict

def acall_portfolio_gemini(client: genai.Client, model: str, per_image_all: List[Dict[str, Any]],
                            thumbs: List[Tuple[str,str]], max_side: int, fmt: str, quality: int,
                            dump_dir: str, logger: logging.Logger):
    """Google Gemini으로 portfolio 생성 (동기 함수)"""
    listing = "\n".join([f"- {i+1:02d}. {n}" for i,(n,_) in enumerate(thumbs)])
    
    # 썸네일 이미지들을 Parts로 변환
    image_parts = []
    for name, _ in thumbs[:24]:  # 최대 24개, 원본 Path 필요
        # thumbs는 (name, data_uri) 형태이므로, 원본 파일 경로를 찾아야 함
        # 간단히 하기 위해 data_uri를 bytes로 변환
        # 실제로는 이미 전처리된 thumbs를 사용하므로 Path가 필요 없음
        pass
    
    # 텍스트 프롬프트만 사용 (썸네일은 이미 per_image_all에 요약됨)
    prompt_text = (
        INPUT_TEXT + 
        "\n\n[이미지 목록]\n" + listing +
        "\n\n[per_image 요약] " + 
        json.dumps({"per_image": per_image_all}, ensure_ascii=False)[:120000] +
        "\n\n[출력 형식] JSON만. portfolio만. 추가 텍스트 금지."
    )
    
    try:
        response = client.models.generate_content(
            model=model,
            contents=[prompt_text],
            config=types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=4096,
                response_mime_type="application/json",
            )
        )
        logger.debug("[portfolio_gemini] ok")
    except Exception as e:
        logger.error(f"[portfolio_gemini] error: {e}")
        raise
    
    raw = response.text if response.text else ""
    dump_text(dump_dir, f"_portfolio.gemini.raw.json.txt", raw, logger)
    data = response_json_guard(raw)
    
    # 재시도 로직
    if (not isinstance(data, dict)) or ("portfolio" not in data) or (not data["portfolio"]):
        logger.warning("[portfolio_gemini] empty/invalid -> retry with template")
        retry_prompt = (
            PORTFOLIO_TEMPLATE_TEXT +
            "\n\n[per_image 요약] " + 
            json.dumps({"per_image": per_image_all}, ensure_ascii=False)[:120000]
        )
        
        response2 = client.models.generate_content(
            model=model,
            contents=[retry_prompt],
            config=types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=4096,
                response_mime_type="application/json",
            )
        )
        
        raw2 = response2.text if response2.text else ""
        dump_text(dump_dir, f"_portfolio.gemini.retry.json.txt", raw2, logger)
        data = response_json_guard(raw2)
    
    usage = response.usage_metadata if hasattr(response, 'usage_metadata') else None
    usage_dict = {
        "input_tokens": getattr(usage, "prompt_token_count", 0) if usage else 0,
        "output_tokens": getattr(usage, "candidates_token_count", 0) if usage else 0,
    }
    
    return data, usage_dict

# ===== 메인 처리(동시성) =====
async def process_all_async(images: List[Path], args, logger: logging.Logger) -> Tuple[List[Dict[str, Any]], Dict[str,Any], int, int, int]:
    # Provider별 클라이언트 초기화
    provider = getattr(args, 'provider', 'openai')
    if provider == "openai":
        client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    elif provider == "anthropic":
        client = AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    elif provider == "gemini":
        client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    else:
        raise ValueError(f"Unknown provider: {provider}")
    
    fmt = "WEBP" if args.format.lower()=="webp" else "JPEG"

    # 전처리(동기): 리사이즈+인코딩
    encoded = []  # [(Path, file_name, data_uri, (w,h))]
    est_inputs_tokens = 0
    logger.info(f"[prep] resizing/encoding start (max_side={args.max_side}, fmt={fmt}, Q={args.quality})")
    for idx, p in enumerate(images, 1):
        try:
            data_uri, (w,h) = resize_and_encode(p, max_side=args.max_side, fmt=fmt, quality=args.quality)
            est_inputs_tokens += estimate_image_tokens_wh(w,h) + (estimate_text_tokens(INPUT_TEXT)//10)
            encoded.append((p, p.name, data_uri, (w,h)))
        except Exception as e:
            logger.error(f"[prep] failed for {p.name}: {e}")
        if idx % 20 == 0 or idx == len(images):
            logger.info(f"[prep] {idx}/{len(images)} done")

    sem = asyncio.Semaphore(args.concurrency)
    real_inputs_tokens = 0
    real_outputs_tokens = 0
    per_image_all: List[Dict[str, Any]] = []
    thumbs: List[Tuple[str,str]] = []
    failures: List[str] = []

    async def worker(item, i):
        nonlocal real_inputs_tokens, real_outputs_tokens, per_image_all, thumbs
        p, fname, data_uri, _ = item
        for attempt in range(5):
            try:
                async with sem:
                    # Provider별 함수 호출
                    if provider == "openai":
                        data, usage = await acall_per_image(client, args.model, fname, data_uri, args.dump_dir, logger)
                    elif provider == "anthropic":
                        data, usage = await acall_per_image_anthropic(client, args.model, fname, data_uri, args.dump_dir, logger)
                    elif provider == "gemini":
                        # Gemini는 동기 API이므로 asyncio.to_thread로 감싸서 실행
                        data, usage = await asyncio.to_thread(
                            acall_per_image_gemini, client, args.model, p, fname,
                            args.max_side, fmt, args.quality, args.dump_dir, logger
                        )
                    else:
                        raise ValueError(f"Unknown provider: {provider}")
                
                real_inputs_tokens  += usage["input_tokens"]
                real_outputs_tokens += usage["output_tokens"]
                if "per_image" in data and isinstance(data["per_image"], list) and len(data["per_image"])>0:
                    per_image_all.extend(data["per_image"])
                    logger.info(f"[per_image] ok ({i}/{len(encoded)}): {fname}")
                else:
                    raise ValueError("per_image missing/empty after retry")
                break
            except (APIError, RateLimitError, APITimeoutError, AnthropicAPIError, AnthropicRateLimitError, ValueError) as e:
                logger.warning(f"[per_image] retry {attempt+1}/5: {fname} ({e})")
                await sleep_backoff(attempt+1)
        else:
            failures.append(fname)
            logger.error(f"[per_image] failed: {fname}")

        # 썸네일 축적(2패스 대비)
        if args.two_pass and len(thumbs) < 32:
            try:
                thumb_uri, _ = resize_and_encode(p, max_side=args.thumb_side, fmt=fmt, quality=70)
                thumbs.append((fname, thumb_uri))
            except Exception as e:
                logger.warning(f"[thumb] skip ({fname}): {e}")

        # 체크포인트
        if args.checkpoint_interval > 0 and (i % args.checkpoint_interval == 0):
            partial = {"per_image": per_image_all, "portfolio": {}}
            cp_path = f"{Path(args.out).with_suffix('')}.partial.json"
            with open(cp_path, "w", encoding="utf-8") as f:
                json.dump(partial, f, ensure_ascii=False, indent=2)
            logger.info(f"[checkpoint] saved: {cp_path} (i={i})")

    logger.info(f"[per_image] async start: total {len(encoded)}, concurrency={args.concurrency}")
    await asyncio.gather(*(worker(item, i) for i, item in enumerate(encoded, 1)))
    logger.info(f"[per_image] async done: ok={len(per_image_all)} fail={len(failures)}")

    # 2패스: portfolio
    portfolio_obj: Dict[str, Any] = {}
    if args.two_pass:
        logger.info("[portfolio] building with thumbnails+summary")
        for attempt in range(5):
            try:
                # Provider별 함수 호출
                if provider == "openai":
                    data, usage = await acall_portfolio(client, args.model, per_image_all, thumbs, args.dump_dir, logger)
                elif provider == "anthropic":
                    data, usage = await acall_portfolio_anthropic(client, args.model, per_image_all, thumbs, args.dump_dir, logger)
                elif provider == "gemini":
                    # Gemini는 동기 API이므로 asyncio.to_thread로 감싸서 실행
                    data, usage = await asyncio.to_thread(
                        acall_portfolio_gemini, client, args.model, per_image_all, thumbs,
                        args.max_side, fmt, args.quality, args.dump_dir, logger
                    )
                else:
                    raise ValueError(f"Unknown provider: {provider}")
                
                real_inputs_tokens  += usage["input_tokens"]
                real_outputs_tokens += usage["output_tokens"]
                portfolio_obj = data.get("portfolio", data)
                if not portfolio_obj:
                    raise ValueError("portfolio empty")
                logger.info("[portfolio] ok")
                break
            except (APIError, RateLimitError, APITimeoutError, AnthropicAPIError, AnthropicRateLimitError, ValueError) as e:
                logger.warning(f"[portfolio] retry {attempt+1}/5: {e}")
                await sleep_backoff(attempt+1)
        else:
            logger.error("[portfolio] failed after retries")

    if failures:
        logger.warning(f"[summary] failures: {len(failures)} files -> {failures[:5]}{'...' if len(failures)>5 else ''}")

    return per_image_all, portfolio_obj, est_inputs_tokens, real_inputs_tokens, real_outputs_tokens

def main():
    ap = argparse.ArgumentParser(description="사진 공모전 심사 자동화(Multi-Provider: OpenAI/Anthropic/Gemini).")
    ap.add_argument("inputs", nargs="+", help="이미지 파일 또는 폴더 경로(복수 지정 가능)")
    
    # Provider 선택
    ap.add_argument("--provider", choices=["openai", "anthropic", "gemini"], default="openai",
                    help="API 제공자 선택 (openai, anthropic, gemini)")
    ap.add_argument("--model", default=DEFAULT_MODEL,
                    help="모델명 (openai: gpt-4.1, anthropic: claude-sonnet-4-5 등)")
    
    # 프롬프트 버전 선택
    ap.add_argument("--prompt-version", choices=["v1", "v2", "v3"], default="v1",
                    help="프롬프트 버전 선택 (v1: 기술중심/JSON구조화, v2: 예술철학중심/서술형, v3: Gemini최적화/단계별분석)")
    
    # 이미지 처리 옵션
    ap.add_argument("--preset", choices=["low","med","high"], default="med")
    ap.add_argument("--max-side", type=int, default=0, help="프리셋 무시 시 최대변 직접 지정")
    ap.add_argument("--format", choices=["jpg","webp"], default="jpg")
    ap.add_argument("--quality", type=int, default=82)

    ap.add_argument("--two-pass", action="store_true", default=True, help="2패스 활성")
    ap.add_argument("--no-two-pass", dest="two_pass", action="store_false")
    ap.add_argument("--thumb-side", type=int, default=256, help="포트폴리오 썸네일 최대변")

    ap.add_argument("--concurrency", type=int, default=6, help="동시 처리 개수(권장 4~8)")
    ap.add_argument("--checkpoint-interval", type=int, default=10, help="N장마다 partial JSON 저장(0=비활성)")
    ap.add_argument("--dump-dir", default="_raw", help="원문 응답/에러 덤프 디렉토리")
    ap.add_argument("--verbosity", type=int, default=1, help="0=warn, 1=info, 2=debug")

    ap.add_argument("--out", default="analysis_result.json")
    ap.add_argument("--usd-per-mt-input", type=float, default=DEFAULT_USD_PER_MT_INPUT)
    ap.add_argument("--usd-per-mt-output", type=float, default=DEFAULT_USD_PER_MT_OUTPUT)
    args = ap.parse_args()

    logger = setup_logger(args.verbosity)

    # 프롬프트 버전 선택
    global INPUT_TEXT, PER_IMAGE_SCHEMA, PER_IMAGE_TEMPLATE_TEXT, PROMPT_VERSION
    if args.prompt_version == "v1":
        INPUT_TEXT = INPUT_TEXT_V1_ORIGINAL
        PER_IMAGE_SCHEMA = PER_IMAGE_SCHEMA_V1
        PER_IMAGE_TEMPLATE_TEXT = PER_IMAGE_TEMPLATE_TEXT_V1
        PROMPT_VERSION = "v1"
        prompt_desc = "V1 (기술중심/JSON구조화)"
    elif args.prompt_version == "v2":
        INPUT_TEXT = INPUT_TEXT_V2_CURATOR
        PER_IMAGE_SCHEMA = PER_IMAGE_SCHEMA_V2
        PER_IMAGE_TEMPLATE_TEXT = PER_IMAGE_TEMPLATE_TEXT_V2
        PROMPT_VERSION = "v2"
        prompt_desc = "V2 (예술철학중심/서술형)"
    elif args.prompt_version == "v3":
        INPUT_TEXT = INPUT_TEXT_V3_GEMINI
        PER_IMAGE_SCHEMA = PER_IMAGE_SCHEMA_V3
        PER_IMAGE_TEMPLATE_TEXT = PER_IMAGE_TEMPLATE_TEXT_V3
        PROMPT_VERSION = "v3"
        prompt_desc = "V3 (Gemini최적화/단계별분석)"
    else:
        INPUT_TEXT = INPUT_TEXT_V1_ORIGINAL
        PER_IMAGE_SCHEMA = PER_IMAGE_SCHEMA_V1
        PER_IMAGE_TEMPLATE_TEXT = PER_IMAGE_TEMPLATE_TEXT_V1
        PROMPT_VERSION = "v1"
        prompt_desc = "V1 (기본)"

    if args.max_side <= 0:
        args.max_side = {"low":512, "med":1024, "high":1536}[args.preset]

    # Provider별 API 키 확인
    if args.provider == "openai":
        if not os.getenv("OPENAI_API_KEY"):
            logger.error("OPENAI_API_KEY 환경변수가 설정되지 않았습니다. .env 파일 또는 환경변수를 설정해주세요.")
            sys.exit(1)
    elif args.provider == "anthropic":
        if not os.getenv("ANTHROPIC_API_KEY"):
            logger.error("ANTHROPIC_API_KEY 환경변수가 설정되지 않았습니다. .env 파일 또는 환경변수를 설정해주세요.")
            sys.exit(1)
    elif args.provider == "gemini":
        if not os.getenv("GOOGLE_API_KEY"):
            logger.error("GOOGLE_API_KEY 환경변수가 설정되지 않았습니다. .env 파일 또는 환경변수를 설정해주세요.")
            sys.exit(1)

    images = list_images(args.inputs)
    if not images:
        logger.error("유효한 이미지가 없습니다. (jpg/jpeg/png/webp/bmp/tiff)")
        sys.exit(1)

    logger.info(f"Provider: {args.provider.upper()} | Model: {args.model} | Prompt: {prompt_desc}")
    logger.info(f"수집 {len(images)}장 | max_side={args.max_side} | fmt={args.format.upper()} | Q={args.quality} | concurrency={args.concurrency} | two_pass={args.two_pass}")
    logger.info(f"출력 파일: {args.out} | 덤프 디렉토리: {args.dump_dir} | 체크포인트 간격: {args.checkpoint_interval}")

    per_image_all, portfolio_obj, est_in, real_in, real_out = asyncio.run(process_all_async(images, args, logger))

    # total 보정(보조)
    for item in per_image_all:
        if isinstance(item, dict) and "scores" in item:
            item["scores"] = enforce_total(item["scores"], PROMPT_VERSION)

    result = {"per_image": per_image_all, "portfolio": portfolio_obj}
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    logger.info(f"[save] 결과 저장 완료: {args.out}")

    est_cost = usd_cost(est_in, 0, args.usd_per_mt_input, args.usd_per_mt_output)
    real_cost = usd_cost(real_in, real_out, args.usd_per_mt_input, args.usd_per_mt_output)

    logger.info("=== Usage / Cost Report ===")
    logger.info(f"- EST input tokens ~ {est_in:,}")
    logger.info(f"- REAL input tokens  = {real_in:,}")
    logger.info(f"- REAL output tokens = {real_out:,}")
    logger.info(f"- EST cost (USD)     ~ ${est_cost:,.6f}  (in={args.usd_per_mt_input}/M, out={args.usd_per_mt_output}/M)")
    logger.info(f"- REAL cost (USD)     = ${real_cost:,.6f}  (동일 단가 가정)")
    logger.info(f"per_image 항목수: {len(per_image_all)} | portfolio: {'있음' if portfolio_obj else '없음'}")

if __name__ == "__main__":
    main()
