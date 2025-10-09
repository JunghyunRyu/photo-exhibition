// 전역 변수
let allData = [];
let filteredData = [];

// DOM 요소
const galleryGrid = document.getElementById('galleryGrid');
const promptFilter = document.getElementById('promptFilter');
const modelFilter = document.getElementById('modelFilter');
const sortFilter = document.getElementById('sortFilter');
const resetButton = document.getElementById('resetFilters');
const resultCount = document.getElementById('resultCount');
const detailModal = document.getElementById('detailModal');
const modalOverlay = document.getElementById('modalOverlay');
const closeModalBtn = document.getElementById('closeModal');

// 초기화
document.addEventListener('DOMContentLoaded', async () => {
    await loadData();
    setupEventListeners();
    applyFilters();
});

// 데이터 로드
async function loadData() {
    try {
        galleryGrid.innerHTML = '<div class="loading">데이터 로딩 중</div>';
        
        const response = await fetch('merged_9cases_data.json');
        if (!response.ok) {
            throw new Error('데이터 로드 실패');
        }
        
        const data = await response.json();
        allData = data.images || [];
        
        console.log(`${allData.length}개의 이미지 데이터 로드 완료`);
    } catch (error) {
        console.error('데이터 로드 오류:', error);
        galleryGrid.innerHTML = `
            <div class="empty-state">
                <h3>데이터 로드 실패</h3>
                <p>${error.message}</p>
            </div>
        `;
    }
}

// 이벤트 리스너 설정
function setupEventListeners() {
    promptFilter.addEventListener('change', applyFilters);
    modelFilter.addEventListener('change', applyFilters);
    sortFilter.addEventListener('change', applyFilters);
    resetButton.addEventListener('click', resetFilters);
    
    modalOverlay.addEventListener('click', closeModal);
    closeModalBtn.addEventListener('click', closeModal);
    
    // ESC 키로 모달 닫기
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && detailModal.classList.contains('active')) {
            closeModal();
        }
    });
}

// 필터 적용
function applyFilters() {
    const promptValue = promptFilter.value;
    const modelValue = modelFilter.value;
    
    filteredData = allData.filter(item => {
        const promptMatch = promptValue === 'all' || item.prompt_version === promptValue;
        const modelMatch = modelValue === 'all' || item.model === modelValue;
        return promptMatch && modelMatch;
    });
    
    applySorting();
    renderGallery();
    updateResultCount();
}

// 정렬 적용
function applySorting() {
    const sortValue = sortFilter.value;
    
    filteredData.sort((a, b) => {
        switch (sortValue) {
            case 'score-high':
                return b.total_score - a.total_score;
            
            case 'score-low':
                return a.total_score - b.total_score;
            
            case 'prompt-model':
                // 프롬프트별 -> 모델별 -> 점수순
                if (a.prompt_version !== b.prompt_version) {
                    return a.prompt_version.localeCompare(b.prompt_version);
                }
                if (a.model !== b.model) {
                    return a.model.localeCompare(b.model);
                }
                return b.total_score - a.total_score;
            
            case 'model-prompt':
                // 모델별 -> 프롬프트별 -> 점수순
                if (a.model !== b.model) {
                    return a.model.localeCompare(b.model);
                }
                if (a.prompt_version !== b.prompt_version) {
                    return a.prompt_version.localeCompare(b.prompt_version);
                }
                return b.total_score - a.total_score;
            
            case 'default':
            default:
                // 기본: 프롬프트 -> 모델 -> 점수
                if (a.prompt_version !== b.prompt_version) {
                    return a.prompt_version.localeCompare(b.prompt_version);
                }
                if (a.model !== b.model) {
                    return a.model.localeCompare(b.model);
                }
                return b.total_score - a.total_score;
        }
    });
}

// 갤러리 렌더링
function renderGallery() {
    if (filteredData.length === 0) {
        galleryGrid.innerHTML = `
            <div class="empty-state">
                <h3>결과가 없습니다</h3>
                <p>필터 조건을 변경해보세요.</p>
            </div>
        `;
        return;
    }
    
    galleryGrid.innerHTML = filteredData.map((item, index) => createCard(item, index)).join('');
    
    // 카드 클릭 이벤트 추가
    document.querySelectorAll('.photo-card').forEach((card, index) => {
        card.addEventListener('click', () => openModal(filteredData[index]));
    });
}

// 카드 생성
function createCard(item, index) {
    const verdictClass = getVerdictClass(item.total_score);
    const imagePath = `../images3/${item.file}`;
    
    return `
        <div class="photo-card" data-index="${index}">
            <div class="card-image-wrapper">
                <img src="${imagePath}" alt="${item.title_kr}" class="card-image" loading="lazy">
                <div class="card-badges">
                    <span class="badge badge-prompt">${item.prompt_version.toUpperCase()}</span>
                    <span class="badge badge-model">${item.model}</span>
                </div>
                <div class="card-score">${item.total_score.toFixed(1)}점</div>
            </div>
            <div class="card-body">
                <h3 class="card-title">${item.title_kr || '제목 없음'}</h3>
                <p class="card-caption">${item.caption_kr || ''}</p>
                <span class="card-verdict ${verdictClass}">${item.verdict}</span>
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

// 결과 수 업데이트
function updateResultCount() {
    resultCount.textContent = filteredData.length;
}

// 필터 초기화
function resetFilters() {
    promptFilter.value = 'all';
    modelFilter.value = 'all';
    sortFilter.value = 'default';
    applyFilters();
}

// 모달 열기
function openModal(item) {
    const imagePath = `../images3/${item.file}`;
    
    // 기본 정보
    document.getElementById('modalImage').src = imagePath;
    document.getElementById('modalImage').alt = item.title_kr;
    document.getElementById('modalPromptBadge').textContent = item.prompt_version.toUpperCase();
    document.getElementById('modalModelBadge').textContent = item.model;
    document.getElementById('modalTitle').textContent = item.title_kr || '제목 없음';
    document.getElementById('modalCaption').textContent = item.caption_kr || '';
    
    // 점수
    const verdictClass = getVerdictClass(item.total_score);
    document.getElementById('modalTotalScore').textContent = `${item.total_score.toFixed(1)}점`;
    const verdictBadge = document.getElementById('modalVerdict');
    verdictBadge.textContent = item.verdict;
    verdictBadge.className = `verdict-badge ${verdictClass}`;
    
    // 점수 세부항목
    renderScoreBreakdown(item.scores);
    
    // 근거 또는 평가
    if (item.evidence && Object.keys(item.evidence).length > 0) {
        document.getElementById('evidenceCard').style.display = 'block';
        document.getElementById('evaluationCard').style.display = 'none';
        renderEvidence(item.evidence);
    } else if (item.evaluation && Object.keys(item.evaluation).length > 0) {
        document.getElementById('evidenceCard').style.display = 'none';
        document.getElementById('evaluationCard').style.display = 'block';
        renderEvaluation(item.evaluation);
    }
    
    // 개선 사항
    renderList('modalPhotographerTodo', item.photographer_todo || item.improvement_suggestions || []);
    
    // 포토샵 가이드
    renderPsActions(item.ps_actions);
    
    // 공모전 주의사항
    renderList('modalCompetitionFlags', item.competition_flags || []);
    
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

