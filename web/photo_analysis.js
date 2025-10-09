// 전역 변수
let allData = [];
let currentPhoto = null;
let currentAnalyses = [];

// DOM 요소
const photoGrid = document.getElementById('photoGrid');
const analysisSection = document.getElementById('analysisSection');
const analysisGrid = document.getElementById('analysisGrid');
const selectedPhoto = document.getElementById('selectedPhoto');
const selectedPhotoName = document.getElementById('selectedPhotoName');
const selectedPhotoDescription = document.getElementById('selectedPhotoDescription');
const sortBy = document.getElementById('sortBy');
const detailModal = document.getElementById('detailModal');
const modalOverlay = document.getElementById('modalOverlay');
const closeModalBtn = document.getElementById('closeModal');

// 초기화
document.addEventListener('DOMContentLoaded', async () => {
    await loadData();
    setupEventListeners();
    renderPhotoGrid();
});

// 데이터 로드
async function loadData() {
    try {
        photoGrid.innerHTML = '<div class="loading">데이터 로딩 중</div>';
        
        const response = await fetch('merged_9cases_data.json');
        if (!response.ok) {
            throw new Error('데이터 로드 실패');
        }
        
        const data = await response.json();
        allData = data.images || [];
        
        console.log(`${allData.length}개의 분석 데이터 로드 완료`);
    } catch (error) {
        console.error('데이터 로드 오류:', error);
        photoGrid.innerHTML = `
            <div class="empty-state">
                <h3>데이터 로드 실패</h3>
                <p>${error.message}</p>
            </div>
        `;
    }
}

// 이벤트 리스너 설정
function setupEventListeners() {
    sortBy.addEventListener('change', applySorting);
    
    modalOverlay.addEventListener('click', closeModal);
    closeModalBtn.addEventListener('click', closeModal);
    
    // ESC 키로 모달 닫기
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && detailModal.classList.contains('active')) {
            closeModal();
        }
    });
}

// 사진 그리드 렌더링
function renderPhotoGrid() {
    // 고유한 사진 파일들을 추출
    const uniquePhotos = [...new Set(allData.map(item => item.file))];
    
    photoGrid.innerHTML = uniquePhotos.map(photo => createPhotoThumbnail(photo)).join('');
    
    // 썸네일 클릭 이벤트 추가
    document.querySelectorAll('.photo-thumbnail').forEach(thumbnail => {
        thumbnail.addEventListener('click', () => {
            const photoName = thumbnail.dataset.photo;
            selectPhoto(photoName);
        });
    });
}

// 사진 썸네일 생성
function createPhotoThumbnail(photoName) {
    const analyses = allData.filter(item => item.file === photoName);
    const imagePath = `../images3/${photoName}`;
    
    return `
        <div class="photo-thumbnail" data-photo="${photoName}">
            <img src="${imagePath}" alt="${photoName}" class="photo-thumbnail-image">
            <div class="photo-thumbnail-info">
                <div class="photo-thumbnail-name">${photoName}</div>
                <div class="photo-thumbnail-count">${analyses.length}개 분석</div>
            </div>
        </div>
    `;
}

// 사진 선택
function selectPhoto(photoName) {
    // 이전 선택 해제
    document.querySelectorAll('.photo-thumbnail').forEach(thumb => {
        thumb.classList.remove('selected');
    });
    
    // 현재 선택 표시
    document.querySelector(`[data-photo="${photoName}"]`).classList.add('selected');
    
    // 현재 사진 정보 업데이트
    currentPhoto = photoName;
    currentAnalyses = allData.filter(item => item.file === photoName);
    
    // 선택된 사진 정보 업데이트
    selectedPhoto.src = `../images3/${photoName}`;
    selectedPhoto.alt = photoName;
    selectedPhotoName.textContent = photoName;
    selectedPhotoDescription.textContent = `${photoName}에 대한 ${currentAnalyses.length}개 AI 모델의 분석 결과를 확인하세요.`;
    
    // 분석 결과 섹션 표시
    analysisSection.style.display = 'block';
    
    // 분석 결과 렌더링
    applySorting();
    
    // 스크롤을 분석 섹션으로 이동
    analysisSection.scrollIntoView({ behavior: 'smooth' });
}

// 정렬 적용
function applySorting() {
    if (!currentAnalyses.length) return;
    
    const sortValue = sortBy.value;
    
    const sortedAnalyses = [...currentAnalyses].sort((a, b) => {
        switch (sortValue) {
            case 'prompt-model':
                // 프롬프트 → 모델 → 점수순
                if (a.prompt_version !== b.prompt_version) {
                    return a.prompt_version.localeCompare(b.prompt_version);
                }
                if (a.model !== b.model) {
                    return a.model.localeCompare(b.model);
                }
                return b.total_score - a.total_score;
            
            case 'model-prompt':
                // 모델 → 프롬프트 → 점수순
                if (a.model !== b.model) {
                    return a.model.localeCompare(b.model);
                }
                if (a.prompt_version !== b.prompt_version) {
                    return a.prompt_version.localeCompare(b.prompt_version);
                }
                return b.total_score - a.total_score;
            
            case 'score-high':
                return b.total_score - a.total_score;
            
            case 'score-low':
                return a.total_score - b.total_score;
            
            default:
                return 0;
        }
    });
    
    renderAnalysisGrid(sortedAnalyses);
}

// 분석 결과 그리드 렌더링
function renderAnalysisGrid(analyses) {
    analysisGrid.innerHTML = analyses.map((analysis, index) => createAnalysisCard(analysis, index)).join('');
    
    // 카드 클릭 이벤트 추가
    document.querySelectorAll('.analysis-card').forEach((card, index) => {
        card.addEventListener('click', () => openModal(analyses[index]));
    });
}

// 분석 카드 생성
function createAnalysisCard(analysis, index) {
    const verdictClass = getVerdictClass(analysis.total_score);
    
    // 근거 또는 평가 내용의 첫 번째 항목을 요약으로 사용
    let summary = '';
    if (analysis.evidence && Object.keys(analysis.evidence).length > 0) {
        const firstCategory = Object.keys(analysis.evidence)[0];
        const firstEvidence = analysis.evidence[firstCategory];
        if (Array.isArray(firstEvidence) && firstEvidence.length > 0) {
            summary = firstEvidence[0];
        }
    } else if (analysis.evaluation && Object.keys(analysis.evaluation).length > 0) {
        const firstCategory = Object.keys(analysis.evaluation)[0];
        summary = analysis.evaluation[firstCategory];
    }
    
    return `
        <div class="analysis-card" data-index="${index}">
            <div class="card-header">
                <div class="card-badges">
                    <span class="badge badge-prompt">${analysis.prompt_version.toUpperCase()}</span>
                    <span class="badge badge-model">${analysis.model}</span>
                </div>
                <div class="card-score">${analysis.total_score.toFixed(1)}점</div>
                <span class="card-verdict ${verdictClass}">${analysis.verdict}</span>
            </div>
            <div class="card-body">
                <h3 class="card-title">${analysis.title_kr || '제목 없음'}</h3>
                <p class="card-caption">${analysis.caption_kr || ''}</p>
                <div class="card-summary">${summary}</div>
            </div>
        </div>
    `;
}

// 판정에 따른 CSS 클래스 반환
function getVerdictClass(score) {
    if (score >= 88) return 'verdict-high';
    if (score >= 80) return 'verdict-medium';
    return 'verdict-low';
}

// 모달 열기
function openModal(analysis) {
    const imagePath = `../images3/${analysis.file}`;
    
    // 기본 정보
    document.getElementById('modalImage').src = imagePath;
    document.getElementById('modalImage').alt = analysis.title_kr;
    document.getElementById('modalPromptBadge').textContent = analysis.prompt_version.toUpperCase();
    document.getElementById('modalModelBadge').textContent = analysis.model;
    document.getElementById('modalTitle').textContent = analysis.title_kr || '제목 없음';
    document.getElementById('modalCaption').textContent = analysis.caption_kr || '';
    
    // 점수
    const verdictClass = getVerdictClass(analysis.total_score);
    document.getElementById('modalTotalScore').textContent = `${analysis.total_score.toFixed(1)}점`;
    const verdictBadge = document.getElementById('modalVerdict');
    verdictBadge.textContent = analysis.verdict;
    verdictBadge.className = `verdict-badge ${verdictClass}`;
    
    // 점수 세부항목
    renderScoreBreakdown(analysis.scores);
    
    // 근거 또는 평가
    if (analysis.evidence && Object.keys(analysis.evidence).length > 0) {
        document.getElementById('evidenceCard').style.display = 'block';
        document.getElementById('evaluationCard').style.display = 'none';
        renderEvidence(analysis.evidence);
    } else if (analysis.evaluation && Object.keys(analysis.evaluation).length > 0) {
        document.getElementById('evidenceCard').style.display = 'none';
        document.getElementById('evaluationCard').style.display = 'block';
        renderEvaluation(analysis.evaluation);
    }
    
    // 개선 사항
    renderList('modalPhotographerTodo', analysis.photographer_todo || analysis.improvement_suggestions || []);
    
    // 포토샵 가이드
    renderPsActions(analysis.ps_actions);
    
    // 공모전 주의사항
    renderList('modalCompetitionFlags', analysis.competition_flags || []);
    
    // 모달 표시
    detailModal.classList.add('active');
    document.body.style.overflow = 'hidden';
}

// 점수 세부항목 렌더링
function renderScoreBreakdown(scores) {
    const breakdownDiv = document.getElementById('modalScoreBreakdown');
    
    const scoreItems = Object.entries(scores)
        .filter(([key]) => key !== 'total')
        .map(([key, value]) => `
            <div class="score-item">
                <div class="score-item-label">${key}</div>
                <div class="score-item-value">${typeof value === 'number' ? value.toFixed(1) : value}</div>
            </div>
        `).join('');
    
    breakdownDiv.innerHTML = scoreItems;
}

// 근거 렌더링
function renderEvidence(evidence) {
    const contentDiv = document.getElementById('evidenceContent');
    const tabs = document.querySelectorAll('.evidence-tab');
    
    // 첫 번째 카테고리 표시
    const firstCategory = Object.keys(evidence)[0];
    if (firstCategory) {
        renderEvidenceContent(evidence, firstCategory);
    }
    
    // 탭 클릭 이벤트
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            const category = tab.dataset.category;
            renderEvidenceContent(evidence, category);
        });
    });
}

function renderEvidenceContent(evidence, category) {
    const contentDiv = document.getElementById('evidenceContent');
    const items = evidence[category];
    
    if (Array.isArray(items)) {
        contentDiv.innerHTML = `<ul>${items.map(item => `<li>${item}</li>`).join('')}</ul>`;
    } else {
        contentDiv.innerHTML = `<p>${items || '정보 없음'}</p>`;
    }
}

// 평가 렌더링 (Gemini v2용)
function renderEvaluation(evaluation) {
    const contentDiv = document.getElementById('evaluationContent');
    const tabs = document.querySelectorAll('.evaluation-tab');
    
    // 첫 번째 카테고리 표시
    const firstCategory = Object.keys(evaluation)[0];
    if (firstCategory) {
        renderEvaluationContent(evaluation, firstCategory);
    }
    
    // 탭 클릭 이벤트
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            const category = tab.dataset.category;
            renderEvaluationContent(evaluation, category);
        });
    });
}

function renderEvaluationContent(evaluation, category) {
    const contentDiv = document.getElementById('evaluationContent');
    const content = evaluation[category];
    contentDiv.textContent = content || '정보 없음';
}

// 포토샵 가이드 렌더링
function renderPsActions(psActions) {
    const psContentDiv = document.getElementById('psContent');
    const psTabs = document.querySelectorAll('.ps-tab');
    
    if (!psActions || Object.keys(psActions).length === 0) {
        document.getElementById('psActionsCard').style.display = 'none';
        return;
    }
    
    document.getElementById('psActionsCard').style.display = 'block';
    
    // 첫 번째 타입 표시
    renderPsContent(psActions, 'global');
    
    // 탭 클릭 이벤트
    psTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            psTabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            
            const type = tab.dataset.type;
            renderPsContent(psActions, type);
        });
    });
}

function renderPsContent(psActions, type) {
    const contentDiv = document.getElementById('psContent');
    const actions = psActions[type];
    
    if (!actions || actions.length === 0) {
        contentDiv.innerHTML = '<p>정보 없음</p>';
        return;
    }
    
    if (Array.isArray(actions)) {
        const html = actions.map(action => {
            if (typeof action === 'object') {
                if (action.region) {
                    // local 타입
                    return `
                        <div class="ps-action-item">
                            <h4>${action.region}</h4>
                            ${Array.isArray(action.steps) ? `<ul>${action.steps.map(step => `<li>${step}</li>`).join('')}</ul>` : `<p>${action.steps}</p>`}
                        </div>
                    `;
                } else {
                    // global 타입
                    return `
                        <div class="ps-action-item">
                            ${action.step ? `<h4>${action.step}</h4>` : ''}
                            ${action.procedure ? `<p><strong>절차:</strong> ${action.procedure}</p>` : ''}
                            ${action.effect ? `<p><strong>효과:</strong> ${action.effect}</p>` : ''}
                            ${action.risk ? `<p><strong>리스크:</strong> ${action.risk}</p>` : ''}
                            ${action.steps ? `<p>${action.steps}</p>` : ''}
                            ${action.target ? `<p><strong>대상:</strong> ${action.target}</p>` : ''}
                        </div>
                    `;
                }
            }
            return `<p>${action}</p>`;
        }).join('');
        
        contentDiv.innerHTML = html;
    } else {
        contentDiv.innerHTML = `<p>${actions}</p>`;
    }
}

// 리스트 렌더링
function renderList(elementId, items) {
    const listElement = document.getElementById(elementId);
    
    if (!items || items.length === 0) {
        listElement.innerHTML = '<li>정보 없음</li>';
        return;
    }
    
    listElement.innerHTML = items.map(item => `<li>${item}</li>`).join('');
}

// 모달 닫기
function closeModal() {
    detailModal.classList.remove('active');
    document.body.style.overflow = '';
}
