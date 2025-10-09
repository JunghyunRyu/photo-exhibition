// 전역 변수
let allData = [];
let filteredPhotos = [];
let currentPhoto = null;
let currentAnalyses = [];

// DOM 요소
const photoGrid = document.getElementById('photoGrid');
const comparisonSection = document.getElementById('comparisonSection');
const comparisonTable = document.getElementById('comparisonTable');
const tableHeader = document.getElementById('tableHeader');
const tableBody = document.getElementById('tableBody');
const selectedPhoto = document.getElementById('selectedPhoto');
const selectedPhotoName = document.getElementById('selectedPhotoName');
const selectedPhotoDescription = document.getElementById('selectedPhotoDescription');
const seriesFilter = document.getElementById('seriesFilter');
const scoreFilter = document.getElementById('scoreFilter');
const promptFilter = document.getElementById('promptFilter');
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
    seriesFilter.addEventListener('change', applyFilters);
    scoreFilter.addEventListener('change', applyFilters);
    promptFilter.addEventListener('change', applyFilters);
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
    const seriesValue = seriesFilter.value;
    const scoreValue = scoreFilter.value;
    const promptValue = promptFilter.value;
    
    // 고유한 사진 파일들을 추출
    const uniquePhotos = [...new Set(allData.map(item => item.file))];
    
    filteredPhotos = uniquePhotos.filter(photo => {
        // 해당 사진의 모든 분석 결과 가져오기
        const photoAnalyses = allData.filter(item => item.file === photo);
        
        // 시리즈 필터
        const seriesMatch = seriesValue === 'all' || photo.startsWith(seriesValue);
        
        // 점수 필터
        const scoreMatch = scoreValue === 'all' || photoAnalyses.some(analysis => {
            const score = analysis.total_score;
            switch (scoreValue) {
                case '90+': return score >= 90;
                case '80-89': return score >= 80 && score < 90;
                case '70-79': return score >= 70 && score < 80;
                case '70-': return score < 70;
                default: return true;
            }
        });
        
        // 프롬프트 필터
        const promptMatch = promptValue === 'all' || photoAnalyses.some(analysis => analysis.prompt_version === promptValue);
        
        return seriesMatch && scoreMatch && promptMatch;
    });
    
    renderPhotoGrid();
    updateResultCount();
}

// 사진 그리드 렌더링
function renderPhotoGrid() {
    if (filteredPhotos.length === 0) {
        photoGrid.innerHTML = `
            <div class="empty-state">
                <h3>조건에 맞는 사진이 없습니다</h3>
                <p>필터 조건을 변경해보세요.</p>
            </div>
        `;
        return;
    }
    
    photoGrid.innerHTML = filteredPhotos.map(photo => createPhotoThumbnail(photo)).join('');
    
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
    
    // 평균 점수 계산
    const avgScore = analyses.reduce((sum, analysis) => sum + analysis.total_score, 0) / analyses.length;
    
    return `
        <div class="photo-thumbnail" data-photo="${photoName}">
            <img src="${imagePath}" alt="${photoName}" class="photo-thumbnail-image">
            <div class="photo-thumbnail-info">
                <div class="photo-thumbnail-name">${photoName}</div>
                <div class="photo-thumbnail-count">${analyses.length}개 분석 (평균 ${avgScore.toFixed(1)}점)</div>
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
    selectedPhotoDescription.textContent = `${photoName}에 대한 ${currentAnalyses.length}개 AI 모델의 분석 결과를 테이블로 비교하세요.`;
    
    // 비교 테이블 섹션 표시
    comparisonSection.style.display = 'block';
    
    // 비교 테이블 렌더링
    renderComparisonTable();
    
    // 스크롤을 비교 섹션으로 이동
    comparisonSection.scrollIntoView({ behavior: 'smooth' });
}

// 비교 테이블 렌더링
function renderComparisonTable() {
    // 헤더 생성
    renderTableHeader();
    
    // 바디 생성
    renderTableBody();
}

// 테이블 헤더 렌더링
function renderTableHeader() {
    // 프롬프트 버전과 모델 조합으로 컬럼 생성
    const columns = [
        { prompt: 'v1', model: 'OpenAI' },
        { prompt: 'v1', model: 'Anthropic' },
        { prompt: 'v1', model: 'Gemini' },
        { prompt: 'v2', model: 'OpenAI' },
        { prompt: 'v2', model: 'Anthropic' },
        { prompt: 'v2', model: 'Gemini' },
        { prompt: 'v3', model: 'OpenAI' },
        { prompt: 'v3', model: 'Anthropic' },
        { prompt: 'v3', model: 'Gemini' }
    ];
    
    const headerHtml = `
        <th>평가 항목</th>
        ${columns.map(col => `
            <th>
                <div style="text-align: center;">
                    <div style="font-weight: 700; color: var(--secondary-color);">${col.prompt.toUpperCase()}</div>
                    <div style="font-size: 0.8rem; color: var(--text-secondary);">${col.model}</div>
                </div>
            </th>
        `).join('')}
    `;
    
    tableHeader.innerHTML = headerHtml;
}

// 테이블 바디 렌더링
function renderTableBody() {
    const columns = [
        { prompt: 'v1', model: 'OpenAI' },
        { prompt: 'v1', model: 'Anthropic' },
        { prompt: 'v1', model: 'Gemini' },
        { prompt: 'v2', model: 'OpenAI' },
        { prompt: 'v2', model: 'Anthropic' },
        { prompt: 'v2', model: 'Gemini' },
        { prompt: 'v3', model: 'OpenAI' },
        { prompt: 'v3', model: 'Anthropic' },
        { prompt: 'v3', model: 'Gemini' }
    ];
    
    // 각 컬럼에 해당하는 분석 데이터 찾기
    const columnData = columns.map(col => 
        currentAnalyses.find(analysis => 
            analysis.prompt_version === col.prompt && analysis.model === col.model
        )
    );
    
    const rows = [
        { label: '총점', key: 'total_score', type: 'score' },
        { label: '판정', key: 'verdict', type: 'text' },
        { label: '제목', key: 'title_kr', type: 'text' },
        { label: '캡션', key: 'caption_kr', type: 'text' },
        { label: '주제 점수', key: 'scores.주제', type: 'score' },
        { label: '주제 근거', key: 'evidence.주제', type: 'evidence' },
        { label: '시각언어 점수', key: 'scores.시각언어', type: 'score' },
        { label: '시각언어 근거', key: 'evidence.시각언어', type: 'evidence' },
        { label: '표현력 점수', key: 'scores.표현력', type: 'score' },
        { label: '표현력 근거', key: 'evidence.표현력', type: 'evidence' },
        { label: '현대성 점수', key: 'scores.현대성', type: 'score' },
        { label: '현대성 근거', key: 'evidence.현대성', type: 'evidence' },
        { label: '표면의진실 점수', key: 'scores.표면의진실', type: 'score' },
        { label: '표면의진실 근거', key: 'evidence.표면의진실', type: 'evidence' }
    ];
    
    const bodyHtml = rows.map(row => {
        const cells = columnData.map((data, index) => {
            if (!data) {
                return '<td class="text-cell">-</td>';
            }
            
            const cellValue = getNestedValue(data, row.key);
            return createTableCell(cellValue, row.type, data, index);
        }).join('');
        
        return `<tr><td class="row-label">${row.label}</td>${cells}</tr>`;
    }).join('');
    
    tableBody.innerHTML = bodyHtml;
    
    // 셀 클릭 이벤트 추가
    document.querySelectorAll('.text-cell[data-analysis]').forEach(cell => {
        cell.addEventListener('click', () => {
            const analysisIndex = cell.dataset.analysis;
            openModal(columnData[analysisIndex]);
        });
    });
    
    // 툴팁 이벤트 추가
    document.querySelectorAll('.text-cell[data-tooltip]').forEach(cell => {
        cell.addEventListener('mouseenter', showTooltip);
        cell.addEventListener('mouseleave', hideTooltip);
        cell.addEventListener('mousemove', updateTooltipPosition);
    });
}

// 중첩된 객체 값 가져오기
function getNestedValue(obj, path) {
    return path.split('.').reduce((current, key) => current && current[key], obj);
}

// 테이블 셀 생성
function createTableCell(value, type, data, index) {
    if (!value) {
        return '<td class="text-cell">-</td>';
    }
    
    switch (type) {
        case 'score':
            const scoreClass = getScoreClass(value);
            return `<td class="score-cell ${scoreClass}">${value.toFixed(1)}</td>`;
        
        case 'text':
            const truncatedText = truncateText(String(value), 50);
            const tooltip = truncatedText !== String(value) ? String(value) : null;
            return `
                <td class="text-cell" 
                    data-analysis="${index}" 
                    ${tooltip ? `data-tooltip="${tooltip.replace(/"/g, '&quot;')}"` : ''}
                    style="cursor: pointer;">
                    ${truncatedText}
                </td>
            `;
        
        case 'evidence':
            if (Array.isArray(value)) {
                const combinedText = value.join(' ');
                const truncatedText = truncateText(combinedText, 80);
                const tooltip = truncatedText !== combinedText ? combinedText : null;
                return `
                    <td class="text-cell" 
                        data-analysis="${index}" 
                        ${tooltip ? `data-tooltip="${tooltip.replace(/"/g, '&quot;')}"` : ''}
                        style="cursor: pointer;">
                        ${truncatedText}
                    </td>
                `;
            } else {
                const truncatedText = truncateText(String(value), 80);
                const tooltip = truncatedText !== String(value) ? String(value) : null;
                return `
                    <td class="text-cell" 
                        data-analysis="${index}" 
                        ${tooltip ? `data-tooltip="${tooltip.replace(/"/g, '&quot;')}"` : ''}
                        style="cursor: pointer;">
                        ${truncatedText}
                    </td>
                `;
            }
        
        default:
            return `<td class="text-cell">${value}</td>`;
    }
}

// 점수에 따른 CSS 클래스 반환
function getScoreClass(score) {
    if (score >= 100) return 'score-100';
    if (score >= 95) return 'score-95-99';
    if (score >= 90) return 'score-90-94';
    if (score >= 85) return 'score-85-89';
    if (score >= 80) return 'score-80-84';
    if (score >= 75) return 'score-75-79';
    if (score >= 70) return 'score-70-74';
    if (score >= 65) return 'score-65-69';
    if (score >= 60) return 'score-60-64';
    return 'score-0-59';
}

// 텍스트 자르기
function truncateText(text, maxLength) {
    if (text.length <= maxLength) return text;
    return text.substring(0, maxLength);
}

// 툴팁 표시
function showTooltip(e) {
    const tooltipText = e.target.dataset.tooltip;
    if (!tooltipText) return;
    
    const tooltip = document.createElement('div');
    tooltip.className = 'cell-tooltip visible';
    tooltip.textContent = tooltipText;
    tooltip.id = 'currentTooltip';
    
    document.body.appendChild(tooltip);
    updateTooltipPosition(e);
}

// 툴팁 숨기기
function hideTooltip() {
    const tooltip = document.getElementById('currentTooltip');
    if (tooltip) {
        tooltip.remove();
    }
}

// 툴팁 위치 업데이트
function updateTooltipPosition(e) {
    const tooltip = document.getElementById('currentTooltip');
    if (!tooltip) return;
    
    const x = e.clientX + 10;
    const y = e.clientY - 10;
    
    tooltip.style.left = `${x}px`;
    tooltip.style.top = `${y}px`;
}

// 결과 수 업데이트
function updateResultCount() {
    resultCount.textContent = filteredPhotos.length;
}

// 필터 초기화
function resetFilters() {
    seriesFilter.value = 'all';
    scoreFilter.value = 'all';
    promptFilter.value = 'all';
    applyFilters();
}

// 모달 열기
function openModal(analysis) {
    if (!analysis) return;
    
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

// 판정에 따른 CSS 클래스 반환
function getVerdictClass(score) {
    if (score >= 88) return 'verdict-high';
    if (score >= 80) return 'verdict-medium';
    return 'verdict-low';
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
