// ===================================================================
// 사진 공모전 AI 평가 비교 대시보드 JavaScript
// ===================================================================

class ComparisonDashboard {
    constructor() {
        this.data = null;
        this.filters = {
            provider: 'all',
            prompt: 'all',
            score: 'all'
        };
        this.sortOrder = 'score-desc';
        this.currentPage = 1;
        this.itemsPerPage = 12;
        this.charts = {};
    }

    async init() {
        this.showLoading(true);
        
        try {
            await this.loadData();
            this.setupEventListeners();
            this.render();
            this.showLoading(false);
        } catch (error) {
            console.error('초기화 실패:', error);
            alert('데이터 로딩 실패: ' + error.message);
            this.showLoading(false);
        }
    }

    async loadData() {
        try {
            const response = await fetch('./data/all_cases_combined.json');
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            this.data = await response.json();
            console.log('데이터 로딩 완료:', this.data);
        } catch (error) {
            console.error('데이터 로딩 오류:', error);
            throw error;
        }
    }

    setupEventListeners() {
        // 필터 이벤트
        document.getElementById('filterProvider').addEventListener('change', (e) => {
            this.filters.provider = e.target.value;
            this.currentPage = 1;
            this.renderGallery();
        });

        document.getElementById('filterPrompt').addEventListener('change', (e) => {
            this.filters.prompt = e.target.value;
            this.currentPage = 1;
            this.renderGallery();
        });

        document.getElementById('filterScore').addEventListener('change', (e) => {
            this.filters.score = e.target.value;
            this.currentPage = 1;
            this.renderGallery();
        });

        document.getElementById('sortOrder').addEventListener('change', (e) => {
            this.sortOrder = e.target.value;
            this.renderGallery();
        });

        document.getElementById('resetFilters').addEventListener('click', () => {
            this.resetFilters();
        });

        // 모달 이벤트
        document.getElementById('modalClose').addEventListener('click', () => {
            this.closeModal();
        });

        document.getElementById('modalOverlay').addEventListener('click', () => {
            this.closeModal();
        });

        // 탭 이벤트
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const tab = e.target.dataset.tab;
                this.switchTab(tab);
            });
        });
    }

    showLoading(show) {
        const loading = document.getElementById('loading');
        if (show) {
            loading.classList.add('active');
        } else {
            loading.classList.remove('active');
        }
    }

    render() {
        this.renderHeaderStats();
        this.renderGallery();
    }

    renderHeaderStats() {
        const headerStats = document.getElementById('headerStats');
        
        const totalCases = this.data.cases.length;
        const totalImages = this.data.image_comparison.sorted_by_avg.length;
        const avgScore = this.calculateOverallAverage();
        
        headerStats.innerHTML = `
            <div class="header-stat">
                <span class="label">총 케이스</span>
                <span class="value">${totalCases}</span>
            </div>
            <div class="header-stat">
                <span class="label">총 이미지</span>
                <span class="value">${totalImages}</span>
            </div>
            <div class="header-stat">
                <span class="label">전체 평균</span>
                <span class="value">${avgScore}점</span>
            </div>
        `;
    }

    calculateOverallAverage() {
        if (!this.data || !this.data.image_comparison) return 0;
        
        const images = this.data.image_comparison.sorted_by_avg;
        const total = images.reduce((sum, img) => sum + img.avg_total, 0);
        return (total / images.length).toFixed(1);
    }


    getScoreColorClass(score) {
        if (score >= 90) return 'score-excellent';
        if (score >= 80) return 'score-good';
        if (score >= 70) return 'score-fair';
        return 'score-poor';
    }

    showCaseDetail(provider, prompt) {
        const caseData = this.data.cases.find(c => 
            c.metadata.provider === provider && c.metadata.prompt_version === prompt
        );
        
        if (!caseData) {
            alert('케이스 데이터를 찾을 수 없습니다.');
            return;
        }
        
        alert(`${provider.toUpperCase()} + ${prompt.toUpperCase()}\n평균 점수: ${caseData.statistics.average_score}점\n이미지 수: ${caseData.metadata.total_images}장`);
    }





    renderGallery() {
        const images = this.getFilteredImages();
        const sortedImages = this.sortImages(images);
        const paginatedImages = this.paginateImages(sortedImages);
        
        this.renderGalleryGrid(paginatedImages);
        this.renderPagination(sortedImages.length);
        this.updateGalleryInfo(sortedImages);
    }

    getFilteredImages() {
        let images = this.data.image_comparison.sorted_by_avg;
        
        // Provider 필터
        if (this.filters.provider !== 'all') {
            images = images.filter(img => {
                // 해당 provider의 케이스가 있는지 확인
                return Object.keys(img.cases).some(key => key.startsWith(this.filters.provider));
            });
        }
        
        // 프롬프트 필터
        if (this.filters.prompt !== 'all') {
            images = images.filter(img => {
                // 해당 프롬프트의 케이스가 있는지 확인
                return Object.keys(img.cases).some(key => key.endsWith(this.filters.prompt));
            });
        }
        
        // 점수 필터
        if (this.filters.score !== 'all') {
            const scoreFilter = parseInt(this.filters.score);
            images = images.filter(img => {
                if (scoreFilter === 0) return img.avg_total < 60;
                if (scoreFilter === 90) return img.avg_total >= 90;
                return img.avg_total >= scoreFilter && img.avg_total < scoreFilter + 10;
            });
        }
        
        return images;
    }

    sortImages(images) {
        const sorted = [...images];
        
        switch (this.sortOrder) {
            case 'score-desc':
                sorted.sort((a, b) => b.avg_total - a.avg_total);
                break;
            case 'score-asc':
                sorted.sort((a, b) => a.avg_total - b.avg_total);
                break;
            case 'name-asc':
                sorted.sort((a, b) => a.file.localeCompare(b.file));
                break;
            case 'variance-desc':
                sorted.sort((a, b) => b.std_dev - a.std_dev);
                break;
        }
        
        return sorted;
    }

    paginateImages(images) {
        const start = (this.currentPage - 1) * this.itemsPerPage;
        const end = start + this.itemsPerPage;
        return images.slice(start, end);
    }

    renderGalleryGrid(images) {
        const gallery = document.getElementById('galleryGrid');
        
        if (images.length === 0) {
            gallery.innerHTML = '<p style="text-align: center; padding: 40px; color: #6b7280;">필터 조건에 맞는 이미지가 없습니다.</p>';
            return;
        }
        
        gallery.innerHTML = images.map(img => {
            // 가장 높은 점수를 준 케이스 찾기
            const bestCase = Object.keys(img.cases).reduce((best, caseId) => {
                const currentScore = img.cases[caseId].normalized_scores.total;
                const bestScore = best ? img.cases[best].normalized_scores.total : 0;
                return currentScore > bestScore ? caseId : best;
            }, null);
            
            const bestCaseData = bestCase ? img.cases[bestCase] : null;
            
            return `
            <div class="gallery-item" onclick="dashboard.openModal('${img.file}')">
                <img class="gallery-item-image" src="../images/${img.file}" alt="${img.file}" onerror="this.style.display='none'">
                <div class="gallery-item-info">
                    <div class="gallery-item-name">${img.file}</div>
                    <div class="gallery-item-score ${this.getScoreColorClass(img.avg_total)}">${img.avg_total}점</div>
                    <div class="gallery-item-stats">
                        <span>최고: ${img.max_total}</span>
                        <span>최저: ${img.min_total}</span>
                    </div>
                    ${bestCaseData ? `
                    <div class="gallery-item-best">
                        <span class="best-label">최고 평가:</span>
                        <span class="best-case">${bestCaseData.provider.toUpperCase()} ${bestCaseData.prompt_version.toUpperCase()}</span>
                    </div>
                    <div class="gallery-item-title">${bestCaseData.title_kr || ''}</div>
                    ` : ''}
                </div>
            </div>
            `;
        }).join('');
    }

    renderPagination(totalItems) {
        const pagination = document.getElementById('pagination');
        const totalPages = Math.ceil(totalItems / this.itemsPerPage);
        
        if (totalPages <= 1) {
            pagination.innerHTML = '';
            return;
        }
        
        let html = '';
        
        // 이전 버튼
        html += `<button ${this.currentPage === 1 ? 'disabled' : ''} onclick="dashboard.changePage(${this.currentPage - 1})">이전</button>`;
        
        // 페이지 번호
        for (let i = 1; i <= totalPages; i++) {
            if (i === 1 || i === totalPages || (i >= this.currentPage - 2 && i <= this.currentPage + 2)) {
                html += `<button class="${i === this.currentPage ? 'active' : ''}" onclick="dashboard.changePage(${i})">${i}</button>`;
            } else if (i === this.currentPage - 3 || i === this.currentPage + 3) {
                html += `<span>...</span>`;
            }
        }
        
        // 다음 버튼
        html += `<button ${this.currentPage === totalPages ? 'disabled' : ''} onclick="dashboard.changePage(${this.currentPage + 1})">다음</button>`;
        
        pagination.innerHTML = html;
    }

    changePage(page) {
        this.currentPage = page;
        this.renderGallery();
        window.scrollTo({ top: document.querySelector('.gallery-section').offsetTop - 100, behavior: 'smooth' });
    }

    updateGalleryInfo(images) {
        const count = document.getElementById('galleryCount');
        const avgScore = document.getElementById('galleryAvgScore');
        
        count.textContent = `총 ${images.length}장`;
        
        if (images.length > 0) {
            const total = images.reduce((sum, img) => sum + img.avg_total, 0);
            const avg = (total / images.length).toFixed(1);
            avgScore.textContent = `평균 ${avg}점`;
        } else {
            avgScore.textContent = '평균 0점';
        }
    }

    resetFilters() {
        this.filters = {
            provider: 'all',
            prompt: 'all',
            score: 'all'
        };
        this.sortOrder = 'score-desc';
        this.currentPage = 1;
        
        document.getElementById('filterProvider').value = 'all';
        document.getElementById('filterPrompt').value = 'all';
        document.getElementById('filterScore').value = 'all';
        document.getElementById('sortOrder').value = 'score-desc';
        
        this.renderGallery();
    }

    openModal(fileName) {
        const imageData = this.data.image_comparison.by_image[fileName];
        
        if (!imageData) {
            alert('이미지 데이터를 찾을 수 없습니다.');
            return;
        }
        
        this.currentImageData = imageData;
        
        // 모달 표시
        document.getElementById('detailModal').classList.add('active');
        
        // 모달 내용 렌더링
        this.renderModalContent();
    }

    renderModalContent() {
        const img = this.currentImageData;
        
        // 제목
        document.getElementById('modalTitle').textContent = img.file;
        
        // 개요 탭
        document.getElementById('modalImage').src = `../images/${img.file}`;
        document.getElementById('statFileName').textContent = img.file;
        document.getElementById('statAvgScore').textContent = `${img.avg_total}점`;
        document.getElementById('statMaxScore').textContent = `${img.max_total}점`;
        document.getElementById('statMinScore').textContent = `${img.min_total}점`;
        document.getElementById('statStdDev').textContent = `${img.std_dev}점`;
        
        // 케이스 비교 탭
        this.renderCasesComparison();
        
        // 초기 탭 활성화
        this.switchTab('overview');
    }

    renderCasesComparison() {
        const container = document.getElementById('casesComparison');
        const cases = this.currentImageData.cases;
        
        const html = Object.keys(cases).map(caseId => {
            const caseData = cases[caseId];
            const scores = caseData.normalized_scores;
            
            return `
                <div class="case-card">
                    <div class="case-card-header">
                        <div class="case-title">${caseData.provider.toUpperCase()} + ${caseData.prompt_version.toUpperCase()}</div>
                        <div class="case-score ${this.getScoreColorClass(scores.total)}">${scores.total}</div>
                    </div>
                    <div class="case-details">
                        <div class="detail-row">
                            <span class="detail-label">개념 깊이</span>
                            <span class="detail-value">${scores.conceptual_depth}</span>
                        </div>
                        <div class="detail-row">
                            <span class="detail-label">미학</span>
                            <span class="detail-value">${scores.aesthetics}</span>
                        </div>
                        <div class="detail-row">
                            <span class="detail-label">독창성</span>
                            <span class="detail-value">${scores.originality}</span>
                        </div>
                        <div class="detail-row">
                            <span class="detail-label">기술</span>
                            <span class="detail-value">${scores.technical}</span>
                        </div>
                        <div class="detail-row">
                            <span class="detail-label">평가</span>
                            <span class="detail-value">${caseData.verdict}</span>
                        </div>
                        <div class="detail-row">
                            <span class="detail-label">제목</span>
                            <span class="detail-value">${caseData.title_kr}</span>
                        </div>
                    </div>
                </div>
            `;
        }).join('');
        
        container.innerHTML = html;
    }

    closeModal() {
        document.getElementById('detailModal').classList.remove('active');
        this.currentImageData = null;
    }

    switchTab(tabName) {
        // 모든 탭 비활성화
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
        });
        
        // 선택된 탭 활성화
        document.querySelector(`.tab-btn[data-tab="${tabName}"]`).classList.add('active');
        document.querySelector(`.tab-content[data-tab="${tabName}"]`).classList.add('active');
        
        // 레이더 탭인 경우 차트 렌더링
        if (tabName === 'radar') {
            this.renderDetailRadarChart();
        }
        
        // 분석 탭인 경우 내용 렌더링
        if (tabName === 'analysis') {
            this.renderAnalysisContent();
        }
    }

    renderDetailRadarChart() {
        const ctx = document.getElementById('detailRadarChart');
        const cases = this.currentImageData.cases;
        
        // 데이터셋 생성
        const datasets = Object.keys(cases).map((caseId, index) => {
            const caseData = cases[caseId];
            const scores = caseData.normalized_scores;
            
            const colors = [
                'rgb(239, 68, 68)',
                'rgb(59, 130, 246)',
                'rgb(16, 185, 129)',
                'rgb(245, 158, 11)',
                'rgb(147, 51, 234)',
                'rgb(236, 72, 153)',
                'rgb(20, 184, 166)',
                'rgb(251, 146, 60)',
                'rgb(99, 102, 241)'
            ];
            
            const color = colors[index % colors.length];
            
            return {
                label: `${caseData.provider.toUpperCase()} + ${caseData.prompt_version.toUpperCase()}`,
                data: [
                    scores.conceptual_depth,
                    scores.aesthetics,
                    scores.originality,
                    scores.technical
                ],
                borderColor: color,
                backgroundColor: color.replace('rgb', 'rgba').replace(')', ', 0.2)'),
                borderWidth: 3,
                pointBackgroundColor: color,
                pointBorderColor: '#fff',
                pointHoverBackgroundColor: '#fff',
                pointHoverBorderColor: color
            };
        });
        
        if (this.charts.detailRadarChart) {
            this.charts.detailRadarChart.destroy();
        }
        
        this.charts.detailRadarChart = new Chart(ctx, {
            type: 'radar',
            data: {
                labels: ['개념 깊이', '미학', '독창성', '기술'],
                datasets: datasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            usePointStyle: true,
                            padding: 15,
                            font: {
                                size: 11
                            }
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return context.dataset.label + ': ' + context.parsed.r.toFixed(1) + '점';
                            }
                        }
                    }
                },
                scales: {
                    r: {
                        beginAtZero: true,
                        max: 20,
                        min: 0,
                        ticks: {
                            stepSize: 2,
                            callback: function(value) {
                                return value + '점';
                            }
                        },
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        },
                        angleLines: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        },
                        pointLabels: {
                            font: {
                                size: 11,
                                weight: 'bold'
                            },
                            color: '#374151'
                        }
                    }
                },
                elements: {
                    line: {
                        borderWidth: 3
                    },
                    point: {
                        radius: 4,
                        hoverRadius: 6
                    }
                }
            }
        });
    }

    renderAnalysisContent() {
        const container = document.getElementById('analysisContent');
        const navContainer = document.getElementById('analysisNav');
        const cases = this.currentImageData.cases;
        
        // 케이스를 정렬 (provider, version 순서)
        const sortedCases = Object.keys(cases).sort((a, b) => {
            const [providerA, versionA] = a.split('_');
            const [providerB, versionB] = b.split('_');
            
            const providerOrder = { 'openai': 0, 'anthropic': 1, 'gemini': 2 };
            const versionOrder = { 'v1': 0, 'v2': 1, 'v3': 2 };
            
            if (providerOrder[providerA] !== providerOrder[providerB]) {
                return providerOrder[providerA] - providerOrder[providerB];
            }
            return versionOrder[versionA] - versionOrder[versionB];
        });
        
        // 네비게이션 버튼 생성
        const navHtml = `
            <div class="analysis-nav-title">케이스 선택:</div>
            <div class="analysis-nav-buttons">
                ${sortedCases.map(caseId => {
                    const caseData = cases[caseId];
                    const score = caseData.normalized_scores.total;
                    return `
                        <button class="analysis-nav-btn ${this.getScoreColorClass(score)}" 
                                onclick="dashboard.scrollToAnalysis('${caseId}')">
                            ${caseData.provider.toUpperCase()} + ${caseData.prompt_version.toUpperCase()}
                            <span class="nav-score">${score}</span>
                        </button>
                    `;
                }).join('')}
            </div>
        `;
        navContainer.innerHTML = navHtml;
        
        // 분석 내용 생성
        const html = sortedCases.map(caseId => {
            const caseData = cases[caseId];
            const details = this.getCaseDetails(caseId);
            
            return `
                <div class="analysis-section" id="analysis-${caseId}">
                    <h3>${caseData.provider.toUpperCase()} + ${caseData.prompt_version.toUpperCase()}</h3>
                    <div class="analysis-header">
                        <span class="analysis-verdict ${this.getScoreColorClass(caseData.normalized_scores.total)}">${caseData.verdict}</span>
                        <span class="analysis-score">${caseData.normalized_scores.total}점</span>
                    </div>
                    <div class="analysis-title">
                        <strong>${caseData.title_kr}</strong> / ${details.title_en || ''}
                    </div>
                    ${details.caption_kr ? `<p class="analysis-caption">${details.caption_kr}</p>` : ''}
                    
                    ${this.renderVersionSpecificAnalysis(caseData, details)}
                </div>
            `;
        }).join('');
        
        container.innerHTML = html;
    }
    
    scrollToAnalysis(caseId) {
        const element = document.getElementById(`analysis-${caseId}`);
        if (element) {
            // 네비게이션 바와 스크롤 컨테이너의 상대 위치 계산
            const navElement = document.getElementById('analysisNav');
            const scrollContainer = document.getElementById('analysisContent');
            
            if (navElement && scrollContainer) {
                // 네비게이션 바 높이 + 여유 공간
                const navHeight = navElement.offsetHeight + 30; // 30px 여유
                
                // 요소의 절대 위치에서 스크롤 컨테이너의 절대 위치를 뺀 값
                const elementRect = element.getBoundingClientRect();
                const containerRect = scrollContainer.getBoundingClientRect();
                
                // 현재 스크롤 위치 + 요소까지의 거리 - 네비게이션 높이
                const targetScrollTop = scrollContainer.scrollTop + 
                    (elementRect.top - containerRect.top) - navHeight;
                
                scrollContainer.scrollTo({
                    top: Math.max(0, targetScrollTop),
                    behavior: 'smooth'
                });
            } else {
                // 폴백: 기본 스크롤
                element.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
            
            // 하이라이트 효과
            element.classList.add('highlight');
            setTimeout(() => {
                element.classList.remove('highlight');
            }, 2000);
        }
    }
    
    getCaseDetails(caseId) {
        // 원본 상세 데이터 가져오기
        const parts = caseId.split('_');
        const provider = parts[0];
        const version = parts[1];
        
        const caseData = this.data.cases.find(c => 
            c.metadata.provider === provider && 
            c.metadata.prompt_version === version
        );
        
        if (caseData && caseData.images && caseData.images.length > 0) {
            return caseData.images[0].details || caseData.images[0];
        }
        return {};
    }
    
    renderVersionSpecificAnalysis(caseData, details) {
        const version = caseData.prompt_version;
        
        if (version === 'v1' || version === 'v3') {
            return this.renderV1V3Analysis(details);
        } else if (version === 'v2') {
            return this.renderV2Analysis(details);
        }
        return '';
    }
    
    renderV1V3Analysis(details) {
        let html = '';
        
        // Evidence (근거)
        if (details.evidence) {
            html += '<div class="analysis-block"><h4>📋 평가 근거</h4>';
            const evidenceItems = {
                '주제': details.evidence['주제'] || [],
                '시각언어': details.evidence['시각언어'] || [],
                '표현력': details.evidence['표현력'] || [],
                '현대성': details.evidence['현대성'] || [],
                '표면의진실': details.evidence['표면의진실'] || []
            };
            
            for (const [key, values] of Object.entries(evidenceItems)) {
                if (values && values.length > 0) {
                    html += `<div class="evidence-item">
                        <strong>${key}:</strong>
                        <ul>${values.map(v => `<li>${v}</li>`).join('')}</ul>
                    </div>`;
                }
            }
            html += '</div>';
        }
        
        // Photographer TODO
        if (details.photographer_todo && details.photographer_todo.length > 0) {
            html += '<div class="analysis-block"><h4>💡 작가에게 제안</h4><ul>';
            html += details.photographer_todo.map(item => `<li>${item}</li>`).join('');
            html += '</ul></div>';
        }
        
        // PS Actions (V1만)
        if (details.ps_actions && details.ps_actions.global) {
            html += '<div class="analysis-block"><h4>🎨 Photoshop 후반작업 가이드</h4>';
            details.ps_actions.global.forEach((action, idx) => {
                html += `<div class="ps-action">
                    <strong>${action.step}</strong>
                    <p><em>작업:</em> ${action.procedure}</p>
                    <p><em>효과:</em> ${action.effect}</p>
                    ${action['risk/회피'] ? `<p><em>주의사항:</em> ${action['risk/회피']}</p>` : ''}
                </div>`;
            });
            html += '</div>';
        }
        
        return html;
    }
    
    renderV2Analysis(details) {
        let html = '';
        
        // Evaluation (평가)
        if (details.evaluation) {
            html += '<div class="analysis-block"><h4>📋 상세 평가</h4>';
            const evalItems = {
                '개념과주제': details.evaluation['개념과주제'] || '',
                '미학과구성': details.evaluation['미학과구성'] || '',
                '독창성': details.evaluation['독창성'] || '',
                '기술완성도': details.evaluation['기술완성도'] || ''
            };
            
            for (const [key, value] of Object.entries(evalItems)) {
                if (value) {
                    html += `<div class="evaluation-item">
                        <strong>${key}:</strong>
                        <p>${value}</p>
                    </div>`;
                }
            }
            html += '</div>';
        }
        
        // Improvement Suggestions
        if (details.improvement_suggestions && details.improvement_suggestions.length > 0) {
            html += '<div class="analysis-block"><h4>💡 개선 제안</h4><ul>';
            html += details.improvement_suggestions.map(item => `<li>${item}</li>`).join('');
            html += '</ul></div>';
        }
        
        return html;
    }
}

// 초기화
const dashboard = new ComparisonDashboard();
document.addEventListener('DOMContentLoaded', () => {
    dashboard.init();
});

