/**
 * GrowthPilot AI — Modules Helper Script
 * ========================================
 * Frontend interactions for forms, file uploads, chat, content rendering.
 */

// Global function to handle generic form generation requests
async function generateContent(formId, endpoint, resultId) {
    const form = document.getElementById(formId);
    if (!form) return;

    const btn = form.querySelector('button[type="submit"]');
    const origBtnHtml = btn ? btn.innerHTML : 'Submit';
    const resultArea = document.getElementById(resultId);
    const resultContent = document.getElementById(resultId + 'Content') || document.getElementById('resultContent');
    const loadingState = document.getElementById('loadingState');
    const emptyState = document.getElementById('emptyState');

    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Processing...';
    }

    if (loadingState) loadingState.classList.remove('d-none');
    if (emptyState) emptyState.classList.add('d-none');
    if (resultArea) resultArea.classList.add('d-none');

    const formData = new FormData(form);

    try {
        const response = await fetch(endpoint, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            let resultToShow = data.result;
            // Render result
            if (resultContent) {
                renderAIResult(resultContent, resultToShow);
            }
            if (resultArea) resultArea.classList.remove('d-none');
            showToast('Generation successful!', 'success');
        } else {
            showToast(data.error || 'Request failed', 'danger');
            if (emptyState) emptyState.classList.remove('d-none');
        }
    } catch (error) {
        showToast('Network error: ' + error.message, 'danger');
        if (emptyState) emptyState.classList.remove('d-none');
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = origBtnHtml;
        }
        if (loadingState) loadingState.classList.add('d-none');
    }
}

// Format the AI response (supports simple Markdown conversions)
function renderAIResult(container, result) {
    let html = '';
    
    if (typeof result === 'string') {
        html = `<div class="ai-rendered-content">${formatMarkdown(result)}</div>`;
    } else if (typeof result === 'object' && result !== null) {
        // If it's a structured JSON result, render it in tabs or grids
        html = renderStructuredJSON(result);
    } else {
        html = `<p class="text-muted">No result content returned.</p>`;
    }

    container.innerHTML = html;
}

// Convert markdown headers, lists, code, and bold text to styled HTML tags
function formatMarkdown(text) {
    if (!text) return '';
    
    // Safety escape
    let safe = text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");

    return safe
        .replace(/^# (.*$)/gim, '<h3 class="text-primary fw-bold border-bottom pb-2 mt-4 mb-3">$1</h3>')
        .replace(/^## (.*$)/gim, '<h4 class="text-info fw-bold mt-4 mb-2">$1</h4>')
        .replace(/^### (.*$)/gim, '<h5 class="text-light fw-semibold mt-3 mb-2">$1</h5>')
        .replace(/\*\*(.*?)\*\*/g, '<strong class="text-bright fw-bold">$1</strong>')
        .replace(/\*(.*?)\*/g, '<em class="text-secondary">$1</em>')
        .replace(/`([^`]+)`/g, '<code class="bg-dark text-warning px-2 py-1 rounded small">$1</code>')
        .replace(/\n- (.*$)/gim, '<li class="my-1 text-light"><span class="text-primary me-2">▸</span>$1</li>')
        .replace(/\n\d+\.\s+(.*$)/gim, '<li class="my-1 text-light"><span class="badge bg-primary bg-opacity-25 text-primary me-2">$1</span></li>')
        .replace(/\n/g, '<br>');
}

// Convert structured JSON to visual HTML cards
function renderStructuredJSON(obj) {
    let html = '<div class="row g-3">';
    
    for (const [key, value] of Object.entries(obj)) {
        // Format key label
        const label = key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
        
        if (typeof value === 'object' && value !== null) {
            if (Array.isArray(value)) {
                html += `
                    <div class="col-12">
                        <div class="card bg-dark bg-opacity-50 border-secondary border-opacity-25">
                            <div class="card-header bg-transparent"><h6 class="fw-bold mb-0 text-info">${label}</h6></div>
                            <div class="card-body p-3">
                                <ul class="list-unstyled mb-0">
                                    ${value.map(item => `<li class="mb-2 text-secondary"><i class="bi bi-circle-fill text-primary me-2" style="font-size: 8px;"></i>${typeof item === 'object' ? JSON.stringify(item) : item}</li>`).join('')}
                                </ul>
                            </div>
                        </div>
                    </div>`;
            } else {
                html += `
                    <div class="col-12">
                        <div class="card bg-dark bg-opacity-50 border-secondary border-opacity-25">
                            <div class="card-header bg-transparent"><h6 class="fw-bold mb-0 text-info">${label}</h6></div>
                            <div class="card-body p-3">${renderStructuredJSON(value)}</div>
                        </div>
                    </div>`;
            }
        } else {
            html += `
                <div class="col-md-6 col-12">
                    <div class="card bg-dark bg-opacity-50 border-secondary border-opacity-25 h-100">
                        <div class="card-body p-3">
                            <small class="text-secondary text-uppercase fw-semibold d-block mb-1">${label}</small>
                            <div class="text-light fs-6" style="white-space: pre-line">${value}</div>
                        </div>
                    </div>
                </div>`;
        }
    }
    
    html += '</div>';
    return html;
}

// ── Lead Scoring Priority Badges ─────────────────────────────────────
function getLeadStatusBadge(status) {
    status = status.toLowerCase();
    if (status === 'hot') return '<span class="badge bg-danger bg-opacity-25 text-danger border border-danger border-opacity-25 px-2 py-1"><i class="bi bi-fire me-1"></i>Hot</span>';
    if (status === 'warm') return '<span class="badge bg-warning bg-opacity-25 text-warning border border-warning border-opacity-25 px-2 py-1"><i class="bi bi-thermometer-half me-1"></i>Warm</span>';
    return '<span class="badge bg-info bg-opacity-25 text-info border border-info border-opacity-25 px-2 py-1"><i class="bi bi-snow me-1"></i>Cold</span>';
}

// ── Chat Interface implementation ────────────────────────────────────
let chatHistory = [];
function initChat(containerId, inputId, sendBtnId, endpoint) {
    const container = document.getElementById(containerId);
    const input = document.getElementById(inputId);
    const sendBtn = document.getElementById(sendBtnId);
    if (!container || !input || !sendBtn) return;

    const sendMessage = async () => {
        const text = input.value.trim();
        if (!text) return;

        // Construct FormData before clearing input
        const formData = new FormData(input.form || undefined);
        if (!formData.has('message')) {
            formData.append('message', text);
        } else {
            formData.set('message', text);
        }

        // Append user bubble
        appendChatBubble(container, text, 'user');
        input.value = '';
        input.disabled = true;
        sendBtn.disabled = true;

        // Append typing indicator
        const typing = appendTypingIndicator(container);
        container.scrollTop = container.scrollHeight;

        try {
            const resp = await fetch(endpoint, {
                method: 'POST',
                body: formData
            });

            const data = await resp.json();
            typing.remove();

            if (data.success) {
                appendChatBubble(container, data.result || data.response || data.message, 'assistant');
            } else {
                appendChatBubble(container, 'Error: ' + (data.error || 'Failed to generate response'), 'assistant', true);
            }
        } catch (err) {
            typing.remove();
            appendChatBubble(container, 'Network error: ' + err.message, 'assistant', true);
        } finally {
            input.disabled = false;
            sendBtn.disabled = false;
            input.focus();
            container.scrollTop = container.scrollHeight;
        }
    };

    sendBtn.addEventListener('click', sendMessage);
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
}

function appendChatBubble(container, text, sender, isError = false) {
    const bubble = document.createElement('div');
    bubble.className = `d-flex mb-3 ${sender === 'user' ? 'justify-content-end' : 'justify-content-start'}`;
    
    const avatar = sender === 'user' 
        ? '<div class="avatar bg-primary text-white ms-2 rounded-circle d-flex align-items-center justify-content-center" style="width:36px;height:36px"><i class="bi bi-person"></i></div>'
        : '<div class="avatar bg-indigo text-white me-2 rounded-circle d-flex align-items-center justify-content-center" style="width:36px;height:36px;background:#6366f1"><i class="bi bi-robot"></i></div>';

    const cardBg = sender === 'user' ? 'bg-primary text-white' : 'bg-dark bg-opacity-75 text-light border border-secondary border-opacity-25';
    const errorClass = isError ? 'border-danger text-danger' : '';

    const contentHtml = sender === 'user' ? text : formatMarkdown(text);

    bubble.innerHTML = `
        ${sender === 'assistant' ? avatar : ''}
        <div class="card border-0 max-vw-75 ${cardBg} ${errorClass}" style="max-width: 75%; border-radius: 16px;">
            <div class="card-body py-2 px-3">
                <div style="font-size: 14.5px; line-height: 1.6; word-break: break-word">${contentHtml}</div>
            </div>
        </div>
        ${sender === 'user' ? avatar : ''}
    `;

    container.appendChild(bubble);
}

function appendTypingIndicator(container) {
    const bubble = document.createElement('div');
    bubble.className = 'd-flex mb-3 justify-content-start';
    bubble.innerHTML = `
        <div class="avatar bg-indigo text-white me-2 rounded-circle d-flex align-items-center justify-content-center" style="width:36px;height:36px;background:#6366f1"><i class="bi bi-robot"></i></div>
        <div class="card border-0 bg-dark bg-opacity-75 text-light border border-secondary border-opacity-25" style="border-radius: 16px;">
            <div class="card-body py-2 px-3 d-flex align-items-center">
                <span class="spinner-grow spinner-grow-sm text-secondary me-1" role="status" style="animation-duration: 0.75s"></span>
                <span class="spinner-grow spinner-grow-sm text-secondary me-1" role="status" style="animation-duration: 0.75s; animation-delay: 0.15s"></span>
                <span class="spinner-grow spinner-grow-sm text-secondary" role="status" style="animation-duration: 0.75s; animation-delay: 0.3s"></span>
            </div>
        </div>
    `;
    container.appendChild(bubble);
    return bubble;
}

// ── Quick chip suggestion helper ─────────────────────────────────────
function insertSuggestion(inputId, text) {
    const input = document.getElementById(inputId);
    if (input) {
        input.value = text;
        input.focus();
    }
}

// ── Content Calendar Renderer ────────────────────────────────────────
function renderCalendar(containerId, calendarData) {
    const container = document.getElementById(containerId);
    if (!container) return;

    let html = `
        <div class="table-responsive">
            <table class="table table-bordered border-secondary border-opacity-25 text-light align-middle">
                <thead>
                    <tr class="bg-secondary bg-opacity-10 text-info">
                        <th style="width: 120px">Day / Date</th>
                        <th style="width: 140px">Platforms</th>
                        <th>Topic / Content Focus</th>
                        <th>Format & CTA</th>
                    </tr>
                </thead>
                <tbody>
    `;

    const items = Array.isArray(calendarData) ? calendarData : (calendarData.calendar || []);
    if (!items || items.length === 0) {
        container.innerHTML = '<div class="text-center py-4 text-muted">No calendar entries available.</div>';
        return;
    }

    items.forEach(item => {
        const platBadges = (item.platforms || item.platform || '').split(',').map(p => 
            `<span class="badge bg-primary bg-opacity-25 text-primary me-1 my-1">${p.trim()}</span>`
        ).join('');

        html += `
            <tr>
                <td class="fw-bold">${item.day || item.date || 'Day'}</td>
                <td>${platBadges}</td>
                <td>
                    <div class="fw-semibold text-bright">${item.topic || item.title || ''}</div>
                    <small class="text-secondary">${item.details || item.description || ''}</small>
                </td>
                <td>
                    <div class="small"><span class="text-info">Format:</span> ${item.format || item.content_type || 'Post'}</div>
                    <div class="small"><span class="text-success">CTA:</span> ${item.cta || 'N/A'}</div>
                </td>
            </tr>
        `;
    });

    html += `
                </tbody>
            </table>
        </div>
    `;

    container.innerHTML = html;
}

// ── Generic Delete Item Helper ───────────────────────────────────────
async function deleteItem(module, id, el) {
    if (!confirm('Are you sure you want to delete this item? This action cannot be undone.')) return;
    try {
        const resp = await fetch(`/${module}/${id}`, { method: 'DELETE' });
        const data = await resp.json();
        if (data.success) {
            el.closest('.col-md-6, .col-xl-4, tr')?.remove();
            showToast('Item deleted successfully.', 'success');
        } else {
            showToast(data.error || 'Failed to delete item', 'danger');
        }
    } catch (err) {
        showToast('Error sending request: ' + err.message, 'danger');
    }
}

// ── loadHistoryItem ──────────────────────────────────────────────────
function loadHistoryItem(id, type) {
    const dataEl = document.getElementById('history-data-' + id);
    if (!dataEl) return;
    
    try {
        const item = JSON.parse(dataEl.textContent);
        let result = item.content || item.strategy || item.persona_data;
        
        if (typeof result === 'string') {
            try {
                result = JSON.parse(result);
            } catch(e) {}
        }
        
        const resultArea = document.getElementById('resultArea');
        if (resultArea) resultArea.classList.remove('d-none');
        
        const emptyState = document.getElementById('emptyState');
        if (emptyState) emptyState.classList.add('d-none');

        if (type === 'campaign') {
            renderCampaignResult(result);
        } else if (type === 'persona') {
            renderPersonaResult(result);
        } else if (type === 'social') {
            renderResult(result);
        } else if (type === 'email') {
            renderEmailResult(result);
        } else if (type === 'ad') {
            if (typeof renderAdResult === 'function') {
                renderAdResult(result);
            } else {
                const contentContainer = document.getElementById('resultContent');
                if (contentContainer) renderAIResult(contentContainer, result);
            }
        } else if (type === 'landing' || type === 'landing_page') {
            if (typeof renderLandingResult === 'function') {
                renderLandingResult(result);
            } else {
                const contentContainer = document.getElementById('resultContent');
                if (contentContainer) renderAIResult(contentContainer, result);
            }
        } else {
            const contentContainer = document.getElementById('resultContent');
            if (contentContainer) {
                renderAIResult(contentContainer, result);
            }
        }
        
        const target = document.getElementById('resultArea') || document.getElementById('resultContent');
        if (target) {
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
        
        showToast('Loaded history item successfully', 'success');
    } catch(err) {
        showToast('Error loading history item: ' + err.message, 'danger');
    }
}
