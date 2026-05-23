/**
 * XHS Dashboard - Shared JavaScript utilities
 */

// --- SSE Log Streaming ---
function startTaskStream(taskId, containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;

    container.innerHTML = '<div class="text-sm text-gray-400 mb-2">Connecting to log stream...</div>';

    const evtSource = new EventSource(`/api/events/task/${taskId}`);
    const logLines = [];
    let autoScroll = true;

    evtSource.addEventListener('log', (e) => {
        const data = JSON.parse(e.data);
        logLines.push(data);
        renderLogs(container, logLines, autoScroll);
    });

    evtSource.addEventListener('progress', (e) => {
        const data = JSON.parse(e.data);
        const progressBar = container.querySelector('.progress-bar');
        if (progressBar) {
            const pct = data.total > 0 ? Math.round(data.current / data.total * 100) : 0;
            progressBar.style.width = pct + '%';
            progressBar.textContent = `${data.current}/${data.total} (✓${data.success} ✗${data.failed})`;
        }
    });

    evtSource.addEventListener('complete', (e) => {
        const data = JSON.parse(e.data);
        logLines.push({level: 'success', message: `Task ${data.status || 'completed'}`, seq: -1});
        renderLogs(container, logLines, autoScroll);
        evtSource.close();
    });

    evtSource.addEventListener('error', (e) => {
        logLines.push({level: 'error', message: 'Connection lost or task error', seq: -1});
        renderLogs(container, logLines, autoScroll);
        evtSource.close();
    });

    evtSource.onerror = () => {
        // Will reconnect automatically, but if closed, stop
        if (evtSource.readyState === EventSource.CLOSED) {
            logLines.push({level: 'warn', message: 'Log stream ended', seq: -1});
            renderLogs(container, logLines, autoScroll);
        }
    };

    // Store for cleanup
    container._evtSource = evtSource;
    container._toggleScroll = () => { autoScroll = !autoScroll; };
}

function stopTaskStream(containerId) {
    const container = document.getElementById(containerId);
    if (container && container._evtSource) {
        container._evtSource.close();
    }
}

function renderLogs(container, logLines, autoScroll) {
    const colors = {
        info: 'text-gray-600',
        warn: 'text-yellow-600',
        error: 'text-red-500',
        success: 'text-green-600',
        progress: 'text-blue-500',
    };

    let html = '<div class="flex items-center justify-between mb-2"><span class="text-xs text-gray-400">Logs</span>';
    html += `<button onclick="this.closest('.log-container')._toggleScroll()" class="text-xs text-blue-500 hover:underline">Toggle Auto-scroll</button></div>`;

    // Progress bar
    html += '<div class="w-full bg-gray-200 rounded h-5 mb-2"><div class="progress-bar bg-blue-500 text-xs text-white text-center rounded h-5" style="width:0%"></div></div>';

    html += '<div class="bg-gray-900 text-green-400 font-mono text-xs p-3 rounded-lg overflow-y-auto max-h-96 space-y-0.5" id="log-lines">';
    for (const log of logLines.slice(-200)) {
        const cls = colors[log.level] || 'text-gray-400';
        const emoji = {info:'ℹ', warn:'⚠', error:'✗', success:'✓', progress:'▶'}[log.level] || '';
        html += `<div class="${cls}">${emoji} ${escapeHtml(log.message)}</div>`;
    }
    html += '</div>';

    container.innerHTML = html;
    container.classList.add('log-container');

    if (autoScroll) {
        const linesDiv = container.querySelector('#log-lines');
        if (linesDiv) linesDiv.scrollTop = linesDiv.scrollHeight;
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// --- Cancel Task ---
async function cancelTask(taskId) {
    if (!confirm('Cancel this task?')) return;
    const resp = await fetch(`/api/tasks/${taskId}/cancel`, {method: 'POST'});
    const data = await resp.json();
    if (data.cancelled) {
        alert('Task cancelled');
    }
}

// --- Account Status ---
async function refreshAccountStatus() {
    try {
        const resp = await fetch('/api/accounts/status');
        const data = await resp.json();
        const el = document.getElementById('account-status');
        if (el) {
            let html = '';
            for (const [name, info] of Object.entries(data)) {
                if (info && info.port) {
                    const dot = info.chrome_running ? (info.logged_in ? '🟢' : '🟡') : '🔴';
                    html += `<div class="flex items-center gap-2 py-1"><span>${dot}</span><span>${name}:${info.port}</span></div>`;
                }
            }
            el.innerHTML = html;
        }

        // Update Chrome status in header
        const cs = document.getElementById('chrome-status');
        if (cs) {
            const running = Object.values(data).some(v => v && v.chrome_running);
            cs.textContent = `Chrome: ${running ? '🟢 Running' : '🔴 Stopped'}`;
        }
    } catch(e) {
        console.error('Account status fetch failed:', e);
    }
}

// --- Cover Generation (shared) ---
async function generateCover(title, subtitle, points, style, imgContainerId) {
    const resp = await fetch('/api/covers/generate', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({title, subtitle, points, style})
    });
    const data = await resp.json();
    const imgEl = document.getElementById(imgContainerId);
    if (imgEl) {
        imgEl.innerHTML = `<img src="${data.url}" alt="Cover" class="max-w-sm rounded-lg shadow" /><p class="text-xs text-gray-400 mt-1">Style: ${data.style}</p>`;
    }
    return data;
}

// --- Dashboard Stats ---
async function loadDashboardStats() {
    try {
        const resp = await fetch('/api/dashboard/stats');
        const stats = await resp.json();
        document.getElementById('stat-today').textContent = stats.tasks_today || '--';
        document.getElementById('stat-comments').textContent = stats.comments_posted || '--';
        document.getElementById('stat-notes').textContent = stats.notes_published || '--';
        document.getElementById('stat-active').textContent = stats.active_tasks || '0';
    } catch(e) {}
}

// --- Initialize ---
document.addEventListener('DOMContentLoaded', () => {
    refreshAccountStatus();
    setInterval(refreshAccountStatus, 30000);
});
