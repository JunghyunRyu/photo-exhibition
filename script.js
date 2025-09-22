// 전역 변수
let photoData = null;
let currentImageIndex = 0;
let filteredData = null;
let currentFilters = {
    search: '',
    score: 'all',
    type: 'all',
    sort: 'default'
};

// DOM 요소들
const galleryGrid = document.getElementById('galleryGrid');
const modal = document.getElementById('imageModal');
const closeModal = document.getElementById('closeModal');
const modalImage = document.getElementById('modalImage');
const modalTitle = document.getElementById('modalTitle');
const modalCaption = document.getElementById('modalCaption');

// 점수 카테고리 매핑
const scoreCategories = {
    '주제': 'subject',
    '시각언어': 'visual',
    '표현력': 'expression',
    '현대성': 'modern',
    '표면의진실': 'truth'
};

// 페이지 로드 시 초기화
document.addEventListener('DOMContentLoaded', function() {
    loadPhotoData();
    setupEventListeners();
});

// 데이터 로드 함수
async function loadPhotoData() {
    try {
        const response = await fetch('result_77_async_original.json');
        const data = await response.json();
        photoData = data;
        filteredData = data.per_image;
        displayGallery(filteredData);
        updateResultCount(filteredData.length);
    } catch (error) {
        console.error('데이터 로드 실패:', error);
        showErrorMessage();
    }
}

// 갤러리 표시 함수
function displayGallery(images) {
    galleryGrid.innerHTML = '';
    
    images.forEach((imageData, index) => {
        const galleryItem = createGalleryItem(imageData, index);
        galleryGrid.appendChild(galleryItem);
    });
}

// 갤러리 아이템 생성 함수
function createGalleryItem(imageData, index) {
    const item = document.createElement('div');
    item.className = 'gallery-item';
    item.setAttribute('data-index', index);
    
    // 점수에 따른 verdict 클래스 결정
    const verdictClass = getVerdictClass(imageData.scores.total);
    
    item.innerHTML = `
        <div class="item-layout">
            <div class="item-thumbnail">
                <img src="images/${imageData.file}" 
                     alt="${imageData.title_kr}" 
                     onerror="this.src='data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZGRkIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxNCIgZmlsbD0iIzk5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPuydtOuvuOyngCDsl4bsnYw8L3RleHQ+PC9zdmc+'">
            </div>
            <div class="item-content">
                <h3 class="item-title">${imageData.title_kr}</h3>
                <p class="item-title-en">${imageData.title_en}</p>
                <p class="item-caption">${imageData.caption_kr}</p>
                <div class="item-score">
                    <span class="score-total">${imageData.scores.total}점</span>
                    <span class="score-verdict ${verdictClass}">${imageData.verdict}</span>
                </div>
            </div>
        </div>
    `;
    
    // 클릭 이벤트 추가
    item.addEventListener('click', () => openModal(index));
    
    return item;
}

// 점수에 따른 verdict 클래스 결정
function getVerdictClass(score) {
    if (score >= 80) return 'good';
    if (score >= 60) return 'average';
    return '';
}


// 점수 표시 함수
function displayScores(scores, verdict) {
    const scoreGrid = document.getElementById('scoreGrid');
    const totalScore = document.getElementById('totalScore');
    const verdictElement = document.getElementById('verdict');
    
    scoreGrid.innerHTML = '';
    
    // 개별 점수 표시
    Object.keys(scoreCategories).forEach(category => {
        if (scores[category] !== undefined) {
            const scoreItem = document.createElement('div');
            scoreItem.className = 'score-item';
            scoreItem.innerHTML = `
                <span class="score-label">${category}</span>
                <span class="score-value">${scores[category]}</span>
            `;
            scoreGrid.appendChild(scoreItem);
        }
    });
    
    // 총점 및 평가 표시
    totalScore.textContent = `${scores.total}점`;
    verdictElement.textContent = verdict;
    verdictElement.className = `verdict ${getVerdictClass(scores.total)}`;
}

// 분석 내용 표시 함수
function displayEvidence(evidence, activeTab) {
    const evidenceContent = document.getElementById('evidenceContent');
    
    // 탭 버튼 활성화 상태 업데이트
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.getAttribute('data-tab') === activeTab) {
            btn.classList.add('active');
        }
    });
    
    // 해당 카테고리의 evidence 표시
    const categoryKey = Object.keys(scoreCategories).find(key => scoreCategories[key] === activeTab);
    const evidenceItems = evidence[categoryKey] || [];
    
    evidenceContent.innerHTML = '';
    evidenceItems.forEach(item => {
        const evidenceDiv = document.createElement('div');
        evidenceDiv.className = 'evidence-item';
        evidenceDiv.textContent = item;
        evidenceContent.appendChild(evidenceDiv);
    });
}

// 포토샵 액션 표시 함수
function displayPhotoshopActions(psActions, activeTab) {
    const psContent = document.getElementById('psContent');
    
    // 탭 버튼 활성화 상태 업데이트
    document.querySelectorAll('.ps-tab-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.getAttribute('data-ps-tab') === activeTab) {
            btn.classList.add('active');
        }
    });
    
    psContent.innerHTML = '';
    
    if (activeTab === 'global') {
        // 전역 보정 표시
        psActions.global.forEach(action => {
            const stepDiv = document.createElement('div');
            stepDiv.className = 'ps-step';
            stepDiv.innerHTML = `
                <h5>${action.step}</h5>
                <p><strong>예상 효과:</strong> ${action['예상 효과']}</p>
                <p><strong>리스크/회피:</strong> ${action['리스크/회피']}</p>
            `;
            psContent.appendChild(stepDiv);
        });
    } else if (activeTab === 'local') {
        // 지역 보정 표시
        psActions.local.forEach(localAction => {
            const regionDiv = document.createElement('div');
            regionDiv.className = 'ps-local-region';
            regionDiv.innerHTML = `<h5>${localAction.region}</h5>`;
            
            localAction.steps.forEach(step => {
                const stepDiv = document.createElement('div');
                stepDiv.className = 'ps-local-step';
                stepDiv.textContent = step;
                regionDiv.appendChild(stepDiv);
            });
            
            psContent.appendChild(regionDiv);
        });
    }
}

// 사진가 할 일 표시 함수
function displayPhotographerTodo(todoList) {
    const todoElement = document.getElementById('photographerTodo');
    todoElement.innerHTML = '';
    
    todoList.forEach(todo => {
        const li = document.createElement('li');
        li.textContent = todo;
        todoElement.appendChild(li);
    });
}

// 공모전 플래그 표시 함수
function displayCompetitionFlags(flags) {
    const flagsElement = document.getElementById('competitionFlags');
    flagsElement.innerHTML = '';
    
    flags.forEach(flag => {
        const li = document.createElement('li');
        li.textContent = flag;
        flagsElement.appendChild(li);
    });
}

// 이벤트 리스너 설정
function setupEventListeners() {
    // 모달 닫기
    closeModal.addEventListener('click', closeModalFunction);
    
    // 모달 외부 클릭 시 닫기
    modal.addEventListener('click', function(e) {
        if (e.target === modal) {
            closeModalFunction();
        }
    });
    
    // ESC 키로 모달 닫기
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && modal.style.display === 'block') {
            closeModalFunction();
        }
    });
    
    // 검색 및 필터 이벤트 리스너
    const searchInput = document.getElementById('searchInput');
    const clearSearch = document.getElementById('clearSearch');
    const scoreFilter = document.getElementById('scoreFilter');
    const typeFilter = document.getElementById('typeFilter');
    const sortFilter = document.getElementById('sortFilter');
    const resetFilters = document.getElementById('resetFilters');
    
    // 검색 입력
    searchInput.addEventListener('input', debounce(function(e) {
        currentFilters.search = e.target.value;
        applyFiltersAndSearch();
    }, 300));
    
    // 검색 초기화
    clearSearch.addEventListener('click', function() {
        searchInput.value = '';
        currentFilters.search = '';
        applyFiltersAndSearch();
    });
    
    // 필터 변경
    scoreFilter.addEventListener('change', function(e) {
        currentFilters.score = e.target.value;
        applyFiltersAndSearch();
    });
    
    typeFilter.addEventListener('change', function(e) {
        currentFilters.type = e.target.value;
        applyFiltersAndSearch();
    });
    
    sortFilter.addEventListener('change', function(e) {
        currentFilters.sort = e.target.value;
        applyFiltersAndSearch();
    });
    
    // 전체 초기화
    resetFilters.addEventListener('click', function() {
        searchInput.value = '';
        scoreFilter.value = 'all';
        typeFilter.value = 'all';
        sortFilter.value = 'default';
        currentFilters = {
            search: '',
            score: 'all',
            type: 'all',
            sort: 'default'
        };
        applyFiltersAndSearch();
    });
    
    // 분석 내용 탭 클릭 이벤트
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('tab-btn')) {
            const tab = e.target.getAttribute('data-tab');
            if (photoData && photoData.per_image[currentImageIndex]) {
                displayEvidence(photoData.per_image[currentImageIndex].evidence, tab);
            }
        }
        
        // 포토샵 액션 탭 클릭 이벤트
        if (e.target.classList.contains('ps-tab-btn')) {
            const tab = e.target.getAttribute('data-ps-tab');
            if (photoData && photoData.per_image[currentImageIndex]) {
                displayPhotoshopActions(photoData.per_image[currentImageIndex].ps_actions, tab);
            }
        }
    });
}

// 모달 닫기 함수
function closeModalFunction() {
    modal.style.display = 'none';
    document.body.style.overflow = 'auto';
}

// 에러 메시지 표시 함수
function showErrorMessage() {
    galleryGrid.innerHTML = `
        <div style="grid-column: 1 / -1; text-align: center; padding: 2rem;">
            <h3>데이터를 불러올 수 없습니다.</h3>
            <p>result_77_async_original.json 파일을 확인해 주세요.</p>
        </div>
    `;
}

// 필터링 및 검색 적용 함수
function applyFiltersAndSearch() {
    if (!photoData) return;
    
    let filtered = [...photoData.per_image];
    
    // 검색 필터
    if (currentFilters.search.trim()) {
        const searchTerm = currentFilters.search.toLowerCase();
        filtered = filtered.filter(item => {
            const title_kr = item.title_kr?.toLowerCase() || '';
            const title_en = item.title_en?.toLowerCase() || '';
            const caption = item.caption_kr?.toLowerCase() || '';
            
            // 분석 내용에서도 검색
            const evidenceText = Object.values(item.evidence || {})
                .flat()
                .join(' ')
                .toLowerCase();
            
            return title_kr.includes(searchTerm) ||
                   title_en.includes(searchTerm) ||
                   caption.includes(searchTerm) ||
                   evidenceText.includes(searchTerm);
        });
    }
    
    // 점수 필터
    if (currentFilters.score !== 'all') {
        filtered = filtered.filter(item => {
            const score = item.scores?.total || 0;
            switch (currentFilters.score) {
                case 'high': return score >= 80;
                case 'medium': return score >= 60 && score < 80;
                case 'low': return score < 60;
                default: return true;
            }
        });
    }
    
    // 타입 필터
    if (currentFilters.type !== 'all') {
        filtered = filtered.filter(item => {
            const filename = item.file || '';
            return filename.startsWith(currentFilters.type);
        });
    }
    
    // 정렬
    filtered = sortImages(filtered, currentFilters.sort);
    
    filteredData = filtered;
    displayGallery(filtered);
    updateResultCount(filtered.length);
}

// 정렬 함수
function sortImages(images, sortType) {
    const sorted = [...images];
    
    switch (sortType) {
        case 'score-high':
            return sorted.sort((a, b) => (b.scores?.total || 0) - (a.scores?.total || 0));
        case 'score-low':
            return sorted.sort((a, b) => (a.scores?.total || 0) - (b.scores?.total || 0));
        case 'name-asc':
            return sorted.sort((a, b) => (a.file || '').localeCompare(b.file || ''));
        case 'name-desc':
            return sorted.sort((a, b) => (b.file || '').localeCompare(a.file || ''));
        default:
            return sorted; // 기본 순서 유지
    }
}

// 결과 개수 업데이트
function updateResultCount(count) {
    const resultCountElement = document.getElementById('resultCount');
    if (resultCountElement) {
        resultCountElement.textContent = count;
    }
}

// 디바운스 함수 (검색 성능 최적화)
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// 갤러리 아이템 클릭 시 올바른 인덱스 찾기
function openModal(displayIndex) {
    if (!filteredData || !photoData) return;
    
    const selectedImage = filteredData[displayIndex];
    currentImageIndex = photoData.per_image.findIndex(item => item.file === selectedImage.file);
    
    if (currentImageIndex === -1) return;
    
    const imageData = photoData.per_image[currentImageIndex];
    
    // 모달 기본 정보 설정
    modalImage.src = `images/${imageData.file}`;
    modalImage.alt = imageData.title_kr;
    modalTitle.textContent = `${imageData.title_kr} (${imageData.title_en})`;
    modalCaption.textContent = imageData.caption_kr;
    
    // 점수 표시
    displayScores(imageData.scores, imageData.verdict);
    
    // 분석 내용 표시 (기본적으로 주제 탭 활성화)
    displayEvidence(imageData.evidence, 'subject');
    
    // 포토샵 액션 표시 (기본적으로 전역 탭 활성화)
    displayPhotoshopActions(imageData.ps_actions, 'global');
    
    // 사진가 할 일 표시
    displayPhotographerTodo(imageData.photographer_todo);
    
    // 공모전 플래그 표시
    displayCompetitionFlags(imageData.competition_flags);
    
    // 모달 표시
    modal.style.display = 'block';
    document.body.style.overflow = 'hidden';
}

// 이미지 로드 에러 처리 함수
function handleImageError(img) {
    img.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZGRkIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxNCIgZmlsbD0iIzk5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPuydtOuvuOyngCDsl4bsnYw8L3RleHQ+PC9zdmc+';
}
