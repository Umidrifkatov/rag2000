async function runCDSSAnalysis(recordId) {
    const btn = document.getElementById('analyze-btn');
    const loading = document.getElementById('analyze-loading');
    const resultDiv = document.getElementById('protocol-result');
    
    btn.disabled = true;
    btn.querySelector('.btn-text').textContent = 'Анализ в процессе...';
    loading.style.display = 'flex';
    resultDiv.style.display = 'none';
    
    try {
        const response = await fetch('/api/v1/cdss/analyze/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({ medical_record_id: recordId })
        });
        
        if (!response.ok) throw new Error('Ошибка сервера или история болезни не найдена');
        
        const data = await response.json();
        const protocol = data.protocol;
        
        // Рендерим протокол
        resultDiv.innerHTML = renderProtocol(protocol, data.protocol_id);
        resultDiv.style.display = 'block';
        resultDiv.scrollIntoView({ behavior: 'smooth', block: 'start' });
        
    } catch (err) {
        resultDiv.innerHTML = `
            <div class="protocol-container" style="border-color: var(--danger-color);">
                <div class="protocol-body">
                    <div class="protocol-block warning">
                        <h4>Системная ошибка</h4>
                        <p style="color: var(--danger-color);">${err.message}</p>
                    </div>
                </div>
            </div>`;
        resultDiv.style.display = 'block';
    } finally {
        loading.style.display = 'none';
        btn.disabled = false;
        btn.querySelector('.btn-text').textContent = 'Запустить AI-Анализ';
    }
}

async function runDeepAnalysis(patientId) {
    const btn = document.getElementById('analyze-history-btn');
    const originalText = btn.querySelector('.btn-text').textContent;
    
    btn.disabled = true;
    btn.querySelector('.btn-text').textContent = 'Инициализация...';
    
    // Create and show overlay
    const overlay = document.createElement('div');
    overlay.className = 'loading-overlay';
    overlay.style.position = 'fixed';
    overlay.style.top = '0';
    overlay.style.left = '0';
    overlay.style.width = '100vw';
    overlay.style.height = '100vh';
    overlay.style.zIndex = '9999';
    overlay.style.display = 'flex';
    
    overlay.innerHTML = `
        <div class="spinner"></div>
        <div class="loading-text" style="font-size: 1.5rem; margin-top: 1rem;">Глубокий анализ истории...</div>
        <p style="color: var(--text-secondary); margin-top: 0.5rem; font-size: 1rem;">Сбор лонгитюдных данных и поиск по клиническим базам (ESMO)</p>
        <div id="deep-analysis-status" style="margin-top: 2rem; font-family: var(--font-mono); font-size: 0.85rem; color: var(--primary-color);"></div>
    `;
    document.body.appendChild(overlay);

    const statusDiv = document.getElementById('deep-analysis-status');
    const statuses = [
        "Подключение к ChromaDB...",
        "Извлечение истории визитов...",
        "Перевод данных (Translate API)...",
        "Поиск релевантных гайдлайнов...",
        "Генерация отчета MedGemma..."
    ];

    let i = 0;
    const interval = setInterval(() => {
        if (i < statuses.length) {
            statusDiv.innerHTML += `> ${statuses[i]}<br>`;
            i++;
        }
    }, 1200);

    try {
        const response = await fetch('/api/v1/cdss/deep-analyze/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({ patient_id: patientId })
        });
        
        clearInterval(interval);
        
        if (!response.ok) throw new Error('Ошибка при выполнении глубокого анализа');
        
        const data = await response.json();
        
        // Remove overlay and alert success for now (you can change this to redirect or render)
        document.body.removeChild(overlay);
        
        // Reload page to show new protocol
        window.location.reload();
        
    } catch (err) {
        clearInterval(interval);
        document.body.removeChild(overlay);
        alert(`Ошибка: ${err.message}`);
    } finally {
        btn.disabled = false;
        btn.querySelector('.btn-text').textContent = originalText;
    }
}

function renderProtocol(p, protocolId) {
    const riskClass = p.risk_level ? `risk-${p.risk_level.toLowerCase()}` : 'risk-unknown';
    
    return `
    <div class="a4-protocol-container" style="background: white; max-width: 210mm; margin: 2rem auto; box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04); position: relative; overflow: hidden; font-family: 'IBM Plex Sans', sans-serif;">
        <div style="position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%) rotate(-45deg); font-size: 8rem; font-weight: 900; color: rgba(226, 232, 240, 0.4); pointer-events: none; z-index: 0; white-space: nowrap; font-family: 'IBM Plex Mono', monospace;">CDSS RAG AI</div>
        
        <div style="position: relative; z-index: 1; padding: 3rem 4rem 2rem; border-bottom: 2px solid var(--primary-color); display: flex; justify-content: space-between; align-items: flex-start; background: #fff;">
            <div>
                <div style="font-family: 'IBM Plex Mono', monospace; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--text-secondary); margin-bottom: 1rem;">
                    Медицинское заключение CDSS
                </div>
                <h2 style="font-size: 2rem; font-weight: 700; color: var(--text-primary); margin: 0 0 1.5rem 0; letter-spacing: -0.02em;">
                    Протокол исследования
                </h2>
            </div>
            <div style="text-align: right; display: flex; flex-direction: column; align-items: flex-end; gap: 1rem;">
                <div>
                    <div style="font-family: 'IBM Plex Mono', monospace; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--text-secondary); margin-bottom: 0.25rem;">
                        Вероятный диагноз (МКБ-10)
                    </div>
                    <div style="background: #f1f5f9; padding: 0.5rem 1rem; border-radius: 4px; border: 1px solid #cbd5e1; display: inline-block;">
                        <strong style="color: var(--primary-color); font-size: 1.25rem;">${p.icd_10_code || '—'}</strong>
                        <div style="font-size: 0.8rem; color: var(--text-secondary); margin-top: 0.2rem; max-width: 200px; line-height: 1.2;">
                            ${p.icd_10_name || 'Код не определен'}
                        </div>
                    </div>
                </div>
                
                <div>
                    <div style="font-family: 'IBM Plex Mono', monospace; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--text-secondary); margin-bottom: 0.25rem;">
                        Категория риска
                    </div>
                    <div class="risk-indicator ${riskClass}" style="display: inline-block; padding: 0.4rem 1.5rem; border: 2px solid currentColor; border-radius: 4px;">
                        ${(p.risk_level || 'НЕИЗВЕСТНО').toUpperCase()}
                    </div>
                </div>
            </div>
        </div>

        <div style="position: relative; z-index: 1; padding: 3rem 4rem;">
            
            <div style="margin-bottom: 3rem;">
                <h2 style="font-size: 1rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); border-bottom: 2px solid #f1f5f9; padding-bottom: 0.5rem; margin-bottom: 1rem; display: flex; align-items: center; gap: 0.5rem;">
                    Клиническое резюме
                </h2>
                <p style="font-size: 1.1rem; line-height: 1.8; color: var(--text-primary); font-weight: 400; background: #f8fafc; padding: 1.5rem; border-left: 4px solid var(--primary-color); border-radius: 0 8px 8px 0; margin: 0;">
                    ${p.summary || 'Нет данных.'}
                </p>
            </div>
            
            <div style="display: grid; grid-template-columns: repeat(12, 1fr); gap: 3rem;">
                <div style="grid-column: span 6;">
                    ${renderNewSection('Немедленные действия', p.immediate_actions, 'styled-list')}
                    ${renderNewSection('Стратегия лечения', p.treatment_plan, 'styled-list')}
                </div>
                <div style="grid-column: span 6;">
                    ${renderNewSection('Диагностический план', p.diagnostics_needed, 'numbered-list')}
                    ${renderNewSection('Фармакологический аудит', p.medications_review, 'audit-list')}
                </div>
            </div>
            
            ${p.warnings?.length ? `
            <div style="margin-top: 2rem; padding: 1.5rem 2rem; background: #fef2f2; border: 1px solid #fecaca; border-radius: 8px;">
                <h2 style="font-size: 0.95rem; text-transform: uppercase; letter-spacing: 0.1em; color: #dc2626; margin-bottom: 1rem; display: flex; align-items: center; gap: 0.5rem;">
                    Критические предупреждения
                </h2>
                <ul style="list-style: none; padding: 0; margin: 0;">
                    ${p.warnings.map(w => `
                    <li style="padding-left: 1.5rem; position: relative; line-height: 1.6; margin-bottom: 0.75rem; color: #7f1d1d;">
                        <span style="position: absolute; left: 0; top: 0; font-weight: bold; color: #dc2626;">&mdash;</span>
                        ${w}
                    </li>`).join('')}
                </ul>
            </div>` : ''}
            
            ${p.follow_up ? `
            <div style="margin-top: 2rem; padding: 1.5rem; background: #f8fafc; border: 1px dashed #cbd5e1; border-radius: 8px;">
                <h2 style="font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--text-secondary); margin-bottom: 0.5rem;">План наблюдения</h2>
                <div style="color: var(--text-primary); font-weight: 500; font-size: 1.05rem; line-height: 1.6;">${p.follow_up}</div>
            </div>` : ''}
        </div>
        
        <div style="position: relative; z-index: 1; padding: 2rem 4rem; background: #f8fafc; border-top: 1px dashed var(--border-color); display: flex; justify-content: space-between; align-items: center;">
            <a href="/cdss/protocol/${protocolId}/" class="btn btn-secondary">Полноэкранный режим</a>
            <button onclick="window.print()" class="btn btn-primary" style="padding: 0.6rem 2rem; border-radius: 4px; box-shadow: 0 4px 6px rgba(2, 132, 199, 0.2);">Распечатать А4</button>
        </div>
    </div>`;
}

function renderNewSection(title, items, listClass) {
    if (!items?.length) return '';
    
    let itemsHtml = '';
    if (listClass === 'styled-list') {
        itemsHtml = `<ul style="list-style: none; padding: 0; margin: 0;">` + 
            items.map(i => `<li style="position: relative; padding-left: 1.5rem; margin-bottom: 1rem; line-height: 1.6; color: var(--text-primary);"><span style="position: absolute; left: 0; top: 0.5rem; width: 6px; height: 6px; border-radius: 50%; background: var(--primary-color);"></span>${i}</li>`).join('') + 
            `</ul>`;
    } else if (listClass === 'numbered-list') {
        itemsHtml = `<ol style="padding-left: 1.2rem; margin: 0; color: var(--text-primary);">` + 
            items.map(i => `<li style="margin-bottom: 1rem; line-height: 1.6; padding-left: 0.5rem;">${i}</li>`).join('') + 
            `</ol>`;
    } else if (listClass === 'audit-list') {
        itemsHtml = `<ul style="list-style: none; padding: 0; margin: 0;">` + 
            items.map(i => `<li style="padding: 0.8rem 1rem; background: #f8fafc; border-left: 3px solid #94a3b8; margin-bottom: 0.8rem; line-height: 1.5; color: var(--text-primary); font-size: 0.95rem;">${i}</li>`).join('') + 
            `</ul>`;
    }

    return `
    <div style="margin-bottom: 2.5rem;">
        <h2 style="font-size: 1rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); border-bottom: 2px solid #f1f5f9; padding-bottom: 0.5rem; margin-bottom: 1rem; display: flex; align-items: center; gap: 0.5rem;">
            ${title}
        </h2>
        ${itemsHtml}
    </div>`;
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}