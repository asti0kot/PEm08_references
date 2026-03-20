/**
 * Competitor Monitor - Frontend Application
 * Мониторинг конкурентов - MVP ассистент
 */

// === State ===
const state = {
    currentTab: 'text',
    selectedImage: null,
    isLoading: false,
    references: [],
    selectedReferences: {
        text: [],
        image: [],
        parse: []
    }
};

// === DOM Elements ===
const elements = {
    // Navigation
    navButtons: document.querySelectorAll('.nav-btn'),
    tabContents: document.querySelectorAll('.tab-content'),
    
    // Text analysis
    competitorText: document.getElementById('competitor-text'),
    analyzeTextBtn: document.getElementById('analyze-text-btn'),
    
    // Image analysis
    uploadZone: document.getElementById('upload-zone'),
    imageInput: document.getElementById('image-input'),
    previewContainer: document.getElementById('preview-container'),
    imagePreview: document.getElementById('image-preview'),
    removeImageBtn: document.getElementById('remove-image'),
    analyzeImageBtn: document.getElementById('analyze-image-btn'),
    
    // Parse demo
    urlInput: document.getElementById('url-input'),
    parseBtn: document.getElementById('parse-btn'),
    
    // History
    historyList: document.getElementById('history-list'),
    clearHistoryBtn: document.getElementById('clear-history-btn'),
    
    // References
    referenceName: document.getElementById('reference-name'),
    referenceText: document.getElementById('reference-text'),
    referenceUrl: document.getElementById('reference-url'),
    refImageInput: document.getElementById('ref-image-input'),
    refUploadZone: document.getElementById('ref-upload-zone'),
    refPreviewContainer: document.getElementById('ref-preview-container'),
    refImagePreview: document.getElementById('ref-image-preview'),
    removeRefImageBtn: document.getElementById('remove-ref-image'),
    addReferenceBtn: document.getElementById('add-reference-btn'),
    referencesList: document.getElementById('references-list'),
    refTypeButtons: document.querySelectorAll('.ref-type-btn'),
    refCheckboxes: {
        text: document.getElementById('text-ref-checkboxes'),
        image: document.getElementById('image-ref-checkboxes'),
        parse: document.getElementById('parse-ref-checkboxes')
    },
    refCounts: {
        text: document.querySelector('#text-ref-selector .ref-count'),
        image: document.querySelector('#image-ref-selector .ref-count'),
        parse: document.querySelector('#parse-ref-selector .ref-count')
    },
    
    // Results
    resultsSection: document.getElementById('results-section'),
    resultsContent: document.getElementById('results-content'),
    closeResultsBtn: document.getElementById('close-results'),
    
    // Loading
    loadingOverlay: document.getElementById('loading-overlay')
};

// === API Functions ===
const api = {
    baseUrl: '',
    
    async analyzeText(text, referenceIds = []) {
        const response = await fetch(`${this.baseUrl}/analyze_text`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text, reference_ids: referenceIds })
        });
        return response.json();
    },
    
    async analyzeImage(imageBase64, mimeType, referenceIds = []) {
        const response = await fetch(`${this.baseUrl}/analyze_image`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image_base64: imageBase64, mime_type: mimeType, reference_ids: referenceIds })
        });
        return response.json();
    },
    
    async parseDemo(url, referenceIds = []) {
        const response = await fetch(`${this.baseUrl}/parse_demo`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url, reference_ids: referenceIds })
        });
        return response.json();
    },
    
    async getHistory() {
        const response = await fetch(`${this.baseUrl}/history`);
        return response.json();
    },
    
    async clearHistory() {
        const response = await fetch(`${this.baseUrl}/history`, {
            method: 'DELETE'
        });
        return response.json();
    },
    
    // References
    async getReferences() {
        console.log('API: getReferences');
        const response = await fetch(`${this.baseUrl}/references`);
        return response.json();
    },
    
    async addTextReference(name, content) {
        console.log('API: addTextReference', { name, contentLength: content.length });
        const response = await fetch(`${this.baseUrl}/references/text`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, content })
        });
        const result = await response.json();
        console.log('API response:', result);
        return result;
    },
    
    async addImageReference(name, imageBase64) {
        console.log('API: addImageReference', { name, imageLength: imageBase64.length });
        const response = await fetch(`${this.baseUrl}/references/image`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, image_base64: imageBase64 })
        });
        const result = await response.json();
        console.log('API response:', result);
        return result;
    },
    
    async addWebsiteReference(name, url) {
        console.log('API: addWebsiteReference', { name, url });
        const response = await fetch(`${this.baseUrl}/references/website`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, url })
        });
        const result = await response.json();
        console.log('API response:', result);
        return result;
    },
    
    async deleteReference(id) {
        const response = await fetch(`${this.baseUrl}/references/${id}`, {
            method: 'DELETE'
        });
        return response.json();
    }
};

// === UI Functions ===
const ui = {
    showLoading() {
        state.isLoading = true;
        elements.loadingOverlay.style.display = 'flex';
    },
    
    hideLoading() {
        state.isLoading = false;
        elements.loadingOverlay.style.display = 'none';
    },
    
    showTab(tabId) {
        // Close results if open
        this.hideResults();
        
        state.currentTab = tabId;
        
        // Update navigation
        elements.navButtons.forEach(btn => {
            btn.classList.toggle('active', btn.dataset.tab === tabId);
        });
        
        // Update content
        elements.tabContents.forEach(content => {
            content.classList.toggle('active', content.id === `${tabId}-tab`);
        });
        
        // Load history if needed
        if (tabId === 'history') {
            this.loadHistory();
        }
    },
    
    showResults(html) {
        elements.resultsContent.innerHTML = html;
        elements.resultsSection.hidden = false;
        elements.resultsSection.scrollIntoView({ behavior: 'smooth' });
    },
    
    hideResults() {
        elements.resultsSection.hidden = true;
    },
    
    showError(message) {
        const html = `
            <div class="error-message">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"/>
                    <line x1="12" y1="8" x2="12" y2="12"/>
                    <line x1="12" y1="16" x2="12.01" y2="16"/>
                </svg>
                <span>${message}</span>
            </div>
        `;
        this.showResults(html);
    },
    
    renderTextAnalysis(analysis) {
        const comparisonScore = analysis.comparison_score !== null && analysis.comparison_score !== undefined;
        const scoreClass = analysis.comparison_score > 0 ? 'score-positive' : (analysis.comparison_score < 0 ? 'score-negative' : 'score-neutral');
        
        return `
            ${analysis.comparison_score !== null && analysis.comparison_score !== undefined ? `
                <div class="result-block result-comparison">
                    <h3>
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M16 3h5v5M8 3H3v5M3 16v5h5M21 16v5h-5M3 12h18"/>
                        </svg>
                        Сравнение с референсом
                    </h3>
                    <div class="comparison-score ${scoreClass}">
                        <span class="score-label">Скоринг:</span>
                        <span class="score-value">${analysis.comparison_score > 0 ? '+' : ''}${analysis.comparison_score}</span>
                        <span class="score-desc">${analysis.comparison_score === -5 ? 'Максимально хуже' : 
                            analysis.comparison_score === -4 ? 'Значительно хуже' : 
                            analysis.comparison_score === -3 ? 'Умеренно хуже' : 
                            analysis.comparison_score === -2 ? 'Немного хуже' : 
                            analysis.comparison_score === -1 ? 'Чуть хуже' : 
                            analysis.comparison_score === 0 ? 'Примерно равно' : 
                            analysis.comparison_score === 1 ? 'Чуть лучше' : 
                            analysis.comparison_score === 2 ? 'Немного лучше' : 
                            analysis.comparison_score === 3 ? 'Умеренно лучше' : 
                            analysis.comparison_score === 4 ? 'Значительно лучше' : 
                            analysis.comparison_score === 5 ? 'Максимально лучше' : ''}</span>
                    </div>
                    ${analysis.comparison_description ? `<p class="comparison-desc">${analysis.comparison_description}</p>` : ''}
                </div>
            ` : ''}
            ${this.renderResultBlock('Сильные стороны', analysis.strengths, 'strengths')}
            ${this.renderResultBlock('Слабые стороны', analysis.weaknesses, 'weaknesses')}
            ${this.renderResultBlock('Уникальные предложения', analysis.unique_offers, 'unique')}
            ${this.renderResultBlock('Рекомендации', analysis.recommendations, 'recommendations')}
            ${analysis.summary ? `
                <div class="result-block result-summary">
                    <h3>
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                            <polyline points="14 2 14 8 20 8"/>
                        </svg>
                        Резюме
                    </h3>
                    <p>${analysis.summary}</p>
                </div>
            ` : ''}
        `;
    },
    
    renderImageAnalysis(analysis) {
        const scorePercent = (analysis.visual_style_score / 10) * 100;
        const hasComparison = analysis.comparison_score !== null && analysis.comparison_score !== undefined;
        const scoreClass = analysis.comparison_score > 0 ? 'score-positive' : (analysis.comparison_score < 0 ? 'score-negative' : 'score-neutral');
        
        return `
            ${hasComparison ? `
                <div class="result-block result-comparison">
                    <h3>
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M16 3h5v5M8 3H3v5M3 16v5h5M21 16v5h-5M3 12h18"/>
                        </svg>
                        Сравнение с референсом
                    </h3>
                    <div class="comparison-score ${scoreClass}">
                        <span class="score-label">Скоринг:</span>
                        <span class="score-value">${analysis.comparison_score > 0 ? '+' : ''}${analysis.comparison_score}</span>
                        <span class="score-desc">${analysis.comparison_score === -5 ? 'Максимально хуже' : 
                            analysis.comparison_score === -4 ? 'Значительно хуже' : 
                            analysis.comparison_score === -3 ? 'Умеренно хуже' : 
                            analysis.comparison_score === -2 ? 'Немного хуже' : 
                            analysis.comparison_score === -1 ? 'Чуть хуже' : 
                            analysis.comparison_score === 0 ? 'Примерно равно' : 
                            analysis.comparison_score === 1 ? 'Чуть лучше' : 
                            analysis.comparison_score === 2 ? 'Немного лучше' : 
                            analysis.comparison_score === 3 ? 'Умеренно лучше' : 
                            analysis.comparison_score === 4 ? 'Значительно лучше' : 
                            analysis.comparison_score === 5 ? 'Максимально лучше' : ''}</span>
                    </div>
                    ${analysis.comparison_description ? `<p class="comparison-desc">${analysis.comparison_description}</p>` : ''}
                </div>
            ` : ''}
            <div class="result-block">
                <h3>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
                        <circle cx="8.5" cy="8.5" r="1.5"/>
                        <polyline points="21 15 16 10 5 21"/>
                    </svg>
                    Описание изображения
                </h3>
                <p>${analysis.description}</p>
            </div>
            
            <div class="result-block">
                <h3>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
                    </svg>
                    Оценка визуального стиля
                </h3>
                <div class="score-display">
                    <span class="score-value">${analysis.visual_style_score}/10</span>
                    <div class="score-bar">
                        <div class="score-fill" style="width: ${scorePercent}%"></div>
                    </div>
                </div>
                <p>${analysis.visual_style_analysis}</p>
            </div>
            
            ${this.renderResultBlock('Маркетинговые инсайты', analysis.marketing_insights, 'insights')}
            ${this.renderResultBlock('Рекомендации', analysis.recommendations, 'recommendations')}
        `;
    },
    
    renderParsedContent(data) {
        const parsed = data;
        
        return `
            <div class="parsed-content">
                <div class="label">URL:</div>
                <div class="value">${parsed.url}</div>
                
                <div class="label">Title:</div>
                <div class="value">${parsed.title || 'Не найден'}</div>
                
                <div class="label">H1:</div>
                <div class="value">${parsed.h1 || 'Не найден'}</div>
                
                <div class="label">Первый абзац:</div>
                <div class="value">${parsed.first_paragraph || 'Не найден'}</div>
            </div>
            
            ${parsed.analysis ? this.renderTextAnalysis(parsed.analysis) : ''}
        `;
    },
    
    renderResultBlock(title, items, type) {
        if (!items || items.length === 0) return '';
        
        const icons = {
            strengths: '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
            weaknesses: '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>',
            unique: '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
            recommendations: '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
            insights: '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>'
        };
        
        return `
            <div class="result-block">
                <h3>
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        ${icons[type] || icons.recommendations}
                    </svg>
                    ${title}
                </h3>
                <ul>
                    ${items.map(item => `<li>${item}</li>`).join('')}
                </ul>
            </div>
        `;
    },
    
    async loadHistory() {
        try {
            const data = await api.getHistory();
            this.renderHistory(data.items);
        } catch (error) {
            console.error('Failed to load history:', error);
        }
    },
    
    renderHistory(items) {
        if (!items || items.length === 0) {
            elements.historyList.innerHTML = `
                <div class="history-empty">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"/>
                        <polyline points="12 6 12 12 16 14"/>
                    </svg>
                    <p>История пуста</p>
                </div>
            `;
            return;
        }
        
        const icons = {
            text: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>',
            image: '<rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/>',
            parse: '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>'
        };
        
        const typeLabels = {
            text: 'Анализ текста',
            image: 'Анализ изображения',
            parse: 'Парсинг сайта'
        };
        
        elements.historyList.innerHTML = items.map(item => {
            const date = new Date(item.timestamp);
            const timeStr = date.toLocaleString('ru-RU', {
                day: '2-digit',
                month: '2-digit',
                hour: '2-digit',
                minute: '2-digit'
            });
            
            return `
                <div class="history-item" data-item-id="${item.id}" data-item='${JSON.stringify(item).replace(/'/g, "&#39;")}'>
                    <div class="history-icon">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            ${icons[item.request_type] || icons.text}
                        </svg>
                    </div>
                    <div class="history-content">
                        <div class="history-type">${typeLabels[item.request_type] || item.request_type}</div>
                        <div class="history-summary">${item.request_summary}</div>
                    </div>
                    <div class="history-time">${timeStr}</div>
                </div>
            `;
        }).join('');
    },
    
    showHistoryItemDetails(item) {
        if (!item.full_response) {
            this.showError('Полный результат анализа недоступен');
            return;
        }
        
        let content = '';
        if (item.request_type === 'text') {
            content = this.renderTextAnalysis(item.full_response);
        } else if (item.request_type === 'image') {
            content = this.renderImageAnalysis(item.full_response);
        } else if (item.request_type === 'parse') {
            content = this.renderTextAnalysis(item.full_response);
        }
        
        const requestLabel = item.request_type === 'text' ? 'Текст для анализа:' : 
                           item.request_type === 'image' ? 'Изображение:' : 
                           'URL сайта:';
        
        const html = `
            <div class="history-detail">
                <button class="btn btn-secondary" onclick="ui.hideResults(); ui.showTab('history');" style="margin-bottom: 20px;">
                    ← Вернуться к истории
                </button>
                <div class="result-block" style="margin-bottom: 20px; background: #1e293b;">
                    <h3 style="color: #94a3b8;">${requestLabel}</h3>
                    <p style="color: #cbd5e1; white-space: pre-wrap; word-break: break-all;">${item.full_request || item.request_summary}</p>
                </div>
                ${content}
            </div>
        `;
        
        this.showResults(html);
    },
    
    // References
    async loadReferences() {
        try {
            const data = await api.getReferences();
            state.references = data.items || [];
            this.renderReferences();
            this.updateReferenceSelectors();
        } catch (error) {
            console.error('Failed to load references:', error);
        }
    },
    
    renderReferences() {
        if (!state.references || state.references.length === 0) {
            elements.referencesList.innerHTML = `
                <div class="references-empty">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                        <polyline points="14 2 14 8 20 8"/>
                    </svg>
                    <p>Референсы не добавлены</p>
                </div>
            `;
            return;
        }
        
        const icons = {
            text: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>',
            image: '<rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/>',
            website: '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/>'
        };
        
        const typeLabels = {
            text: 'Текст',
            image: 'Изображение',
            website: 'Сайт'
        };
        
        elements.referencesList.innerHTML = state.references.map(ref => {
            const date = new Date(ref.created_at);
            const dateStr = date.toLocaleDateString('ru-RU');
            
            return `
                <div class="reference-item" data-id="${ref.id}">
                    <div class="reference-info">
                        <div class="reference-icon">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                ${icons[ref.reference_type] || icons.text}
                            </svg>
                        </div>
                        <div class="reference-details">
                            <div class="reference-name">${ref.name}</div>
                            <div class="reference-meta">${typeLabels[ref.reference_type]} · ${dateStr}</div>
                        </div>
                    </div>
                    <button class="reference-delete" data-id="${ref.id}" title="Удалить">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <polyline points="3 6 5 6 21 6"/>
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
                        </svg>
                    </button>
                </div>
            `;
        }).join('');
    },
    
    updateReferenceSelectors() {
        const types = ['text', 'image', 'parse'];
        
        types.forEach(type => {
            const container = elements.refCheckboxes[type];
            const countEl = elements.refCounts[type];
            
            if (!state.references || state.references.length === 0) {
                container.innerHTML = '<div class="ref-checkbox-item"><label>Нет доступных референсов</label></div>';
                countEl.textContent = '0 выбрано';
                return;
            }
            
            const typeLabels = {
                text: 'Текст',
                image: 'Картинка',
                website: 'Сайт'
            };
            
            container.innerHTML = state.references.map(ref => `
                <div class="ref-checkbox-item">
                    <input type="checkbox" id="ref-${type}-${ref.id}" value="${ref.id}" data-type="${type}">
                    <label for="ref-${type}-${ref.id}">${ref.name}</label>
                    <span class="ref-type-badge">${typeLabels[ref.reference_type]}</span>
                </div>
            `).join('');
            
            // Add event listeners
            container.querySelectorAll('input').forEach(input => {
                input.addEventListener('change', (e) => {
                    const refType = e.target.dataset.type;
                    if (e.target.checked) {
                        state.selectedReferences[refType].push(e.target.value);
                    } else {
                        state.selectedReferences[refType] = state.selectedReferences[refType].filter(id => id !== e.target.value);
                    }
                    elements.refCounts[refType].textContent = `${state.selectedReferences[refType].length} выбрано`;
                });
            });
            
            countEl.textContent = `${state.selectedReferences[type].length} выбрано`;
        });
    },
    
    async addReference() {
        console.log('addReference called');
        console.log('referenceName element:', elements.referenceName);
        
        const name = elements.referenceName ? elements.referenceName.value.trim() : '';
        console.log('Name value:', name);
        
        if (!name) {
            ui.showError('Введите название референса');
            return;
        }
        
        const activeTypeBtn = document.querySelector('.ref-type-btn.active');
        console.log('Active type button:', activeTypeBtn);
        
        if (!activeTypeBtn) {
            ui.showError('Выберите тип референса');
            return;
        }
        
        const activeType = activeTypeBtn.dataset.type;
        console.log('Active type:', activeType);
        
        ui.showLoading();
        
        try {
            let result;
            
            if (activeType === 'text') {
                const content = elements.referenceText.value.trim();
                if (content.length < 10) {
                    ui.hideLoading();
                    ui.showError('Введите текст минимум 10 символов');
                    return;
                }
                result = await api.addTextReference(name, content);
            } else if (activeType === 'image') {
                if (!state.refImageBase64) {
                    ui.hideLoading();
                    ui.showError('Выберите изображение');
                    return;
                }
                result = await api.addImageReference(name, state.refImageBase64);
            } else if (activeType === 'website') {
                const url = elements.referenceUrl.value.trim();
                if (!url) {
                    ui.hideLoading();
                    ui.showError('Введите URL сайта');
                    return;
                }
                result = await api.addWebsiteReference(name, url);
            }
            
            if (result && result.id) {
                elements.referenceName.value = '';
                elements.referenceText.value = '';
                elements.referenceUrl.value = '';
                state.refImageBase64 = null;
                if (elements.refPreviewContainer) {
                    elements.refPreviewContainer.hidden = true;
                }
                
                await this.loadReferences();
                ui.hideLoading();
            } else {
                ui.hideLoading();
                ui.showError('Ошибка при добавлении референса');
            }
        } catch (error) {
            ui.hideLoading();
            ui.showError('Ошибка при добавлении референса: ' + error.message);
        }
    },
    
    async deleteReference(id) {
        try {
            await api.deleteReference(id);
            await this.loadReferences();
        } catch (error) {
            console.error('Failed to delete reference:', error);
            ui.showError('Ошибка при удалении референса');
        }
    }
};

// === Event Handlers ===
const handlers = {
    // Navigation
    handleNavClick(e) {
        const btn = e.target.closest('.nav-btn');
        if (btn) {
            ui.showTab(btn.dataset.tab);
        }
    },
    
    // Text analysis
    async handleAnalyzeText() {
        const text = elements.competitorText.value.trim();
        
        if (text.length < 10) {
            ui.showError('Введите текст минимум 10 символов для анализа');
            return;
        }
        
        ui.showLoading();
        
        try {
            const result = await api.analyzeText(text, state.selectedReferences.text);
            
            if (result.success && result.analysis) {
                ui.showResults(ui.renderTextAnalysis(result.analysis));
            } else {
                ui.showError(result.error || 'Произошла ошибка при анализе');
            }
        } catch (error) {
            ui.showError('Ошибка соединения с сервером');
            console.error(error);
        } finally {
            ui.hideLoading();
        }
    },
    
    // Image upload
    handleUploadClick() {
        elements.imageInput.click();
    },
    
    handleImageSelect(e) {
        const file = e.target.files[0];
        if (file) {
            this.processImage(file);
        }
    },
    
    handleDragOver(e) {
        e.preventDefault();
        elements.uploadZone.classList.add('dragover');
    },
    
    handleDragLeave(e) {
        e.preventDefault();
        elements.uploadZone.classList.remove('dragover');
    },
    
    handleDrop(e) {
        e.preventDefault();
        elements.uploadZone.classList.remove('dragover');
        
        const file = e.dataTransfer.files[0];
        if (file && file.type.startsWith('image/')) {
            this.processImage(file);
        }
    },
    
    processImage(file) {
        state.selectedImage = file;
        
        const reader = new FileReader();
        reader.onload = (e) => {
            elements.imagePreview.src = e.target.result;
            elements.previewContainer.hidden = false;
            elements.uploadZone.querySelector('.upload-content').hidden = true;
            elements.analyzeImageBtn.disabled = false;
        };
        reader.readAsDataURL(file);
    },
    
    handleRemoveImage() {
        state.selectedImage = null;
        elements.imageInput.value = '';
        elements.imagePreview.src = '';
        elements.previewContainer.hidden = true;
        elements.uploadZone.querySelector('.upload-content').hidden = false;
        elements.analyzeImageBtn.disabled = true;
    },
    
    async handleAnalyzeImage() {
        if (!state.selectedImage) {
            ui.showError('Выберите изображение для анализа');
            return;
        }
        
        ui.showLoading();
        
        try {
            // Convert to base64
            const base64 = await new Promise((resolve, reject) => {
                const reader = new FileReader();
                reader.onload = () => {
                    const base64Str = reader.result.split(',')[1];
                    resolve(base64Str);
                };
                reader.onerror = reject;
                reader.readAsDataURL(state.selectedImage);
            });
            
            const result = await api.analyzeImage(base64, state.selectedImage.type, state.selectedReferences.image);
            
            if (result.success && result.analysis) {
                ui.showResults(ui.renderImageAnalysis(result.analysis));
            } else {
                ui.showError(result.error || 'Произошла ошибка при анализе изображения');
            }
        } catch (error) {
            ui.showError('Ошибка соединения с сервером');
            console.error(error);
        } finally {
            ui.hideLoading();
        }
    },
    
    // Parse demo
    async handleParse() {
        let url = elements.urlInput.value.trim();
        
        if (!url) {
            ui.showError('Введите URL сайта для парсинга');
            return;
        }
        
        // Add protocol if missing
        if (!url.startsWith('http://') && !url.startsWith('https://')) {
            url = 'https://' + url;
        }
        
        ui.showLoading();
        
        try {
            const result = await api.parseDemo(url, state.selectedReferences.parse);
            
            if (result.success && result.data) {
                ui.showResults(ui.renderParsedContent(result.data));
            } else {
                ui.showError(result.error || 'Не удалось распарсить сайт');
            }
        } catch (error) {
            ui.showError('Ошибка соединения с сервером');
            console.error(error);
        } finally {
            ui.hideLoading();
        }
    },
    
    // History
    async handleClearHistory() {
        if (!confirm('Вы уверены, что хотите очистить историю?')) {
            return;
        }
        
        try {
            await api.clearHistory();
            ui.renderHistory([]);
        } catch (error) {
            console.error('Failed to clear history:', error);
        }
    },
    
    // Results
    handleCloseResults() {
        ui.hideResults();
    }
};

// === Initialize ===
function init() {
    console.log('Initializing app...');
    console.log('addReferenceBtn:', elements.addReferenceBtn);
    console.log('referenceName:', elements.referenceName);
    console.log('refTypeButtons:', elements.refTypeButtons.length);
    
    // Navigation
    elements.navButtons.forEach(btn => {
        btn.addEventListener('click', handlers.handleNavClick.bind(handlers));
    });
    
    // Text analysis
    elements.analyzeTextBtn.addEventListener('click', handlers.handleAnalyzeText.bind(handlers));
    
    // Image upload
    elements.uploadZone.addEventListener('click', handlers.handleUploadClick.bind(handlers));
    elements.imageInput.addEventListener('change', handlers.handleImageSelect.bind(handlers));
    elements.uploadZone.addEventListener('dragover', handlers.handleDragOver.bind(handlers));
    elements.uploadZone.addEventListener('dragleave', handlers.handleDragLeave.bind(handlers));
    elements.uploadZone.addEventListener('drop', handlers.handleDrop.bind(handlers));
    elements.removeImageBtn.addEventListener('click', handlers.handleRemoveImage.bind(handlers));
    elements.analyzeImageBtn.addEventListener('click', handlers.handleAnalyzeImage.bind(handlers));
    
    // Parse demo
    elements.parseBtn.addEventListener('click', handlers.handleParse.bind(handlers));
    elements.urlInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') handlers.handleParse.call(handlers);
    });
    
    // History
    elements.clearHistoryBtn.addEventListener('click', handlers.handleClearHistory.bind(handlers));
    
    // History item click (delegation)
    elements.historyList.addEventListener('click', (e) => {
        const historyItem = e.target.closest('.history-item');
        if (historyItem) {
            try {
                const item = JSON.parse(historyItem.dataset.item);
                ui.showHistoryItemDetails(item);
            } catch (err) {
                console.error('Error parsing history item:', err);
            }
        }
    });
    
    // Results
    elements.closeResultsBtn.addEventListener('click', handlers.handleCloseResults.bind(handlers));
    
    // References - type selector
    elements.refTypeButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            elements.refTypeButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            const type = btn.dataset.type;
            document.getElementById('ref-text-content').style.display = type === 'text' ? 'block' : 'none';
            document.getElementById('ref-image-content').style.display = type === 'image' ? 'block' : 'none';
            document.getElementById('ref-website-content').style.display = type === 'website' ? 'block' : 'none';
        });
    });
    
    // References - image upload
    if (elements.refUploadZone) {
        elements.refUploadZone.addEventListener('click', () => elements.refImageInput.click());
        elements.refImageInput.addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = (e) => {
                    state.refImageBase64 = e.target.result.split(',')[1];
                    elements.refImagePreview.src = e.target.result;
                    elements.refPreviewContainer.hidden = false;
                };
                reader.readAsDataURL(file);
            }
        });
    }
    
    if (elements.removeRefImageBtn) {
        elements.removeRefImageBtn.addEventListener('click', () => {
            state.refImageBase64 = null;
            elements.refImageInput.value = '';
            elements.refPreviewContainer.hidden = true;
        });
    }
    
    // References - add button
    if (elements.addReferenceBtn) {
        console.log('Add reference button found, attaching handler');
        elements.addReferenceBtn.addEventListener('click', () => {
            console.log('Add reference clicked');
            ui.addReference.call(ui);
        });
    } else {
        console.log('Add reference button NOT found!');
    }
    
    // References - delete (event delegation)
    elements.referencesList.addEventListener('click', (e) => {
        const deleteBtn = e.target.closest('.reference-delete');
        if (deleteBtn) {
            const id = deleteBtn.dataset.id;
            ui.deleteReference.call(ui, id);
        }
    });
    
    // Show default tab
    ui.showTab('text');
    
    // Load references
    ui.loadReferences.call(ui);
}

// Start app
document.addEventListener('DOMContentLoaded', init);

