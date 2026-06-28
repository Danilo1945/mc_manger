const API = {
    config: '/api/config/',
    compose: '/api/compose/',
    status: '/api/server/status/',
    start: '/api/server/start/',
    stop: '/api/server/stop/',
    restart: '/api/server/restart/',
    command: '/api/server/command/',
    logs: '/api/server/logs/',
    worlds: '/api/worlds/',
    worldUpload: '/api/worlds/upload/',
    backups: '/api/backups/',
    backupCreate: '/api/backups/create/',
};

let csrftoken = '';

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

async function apiFetch(url, options = {}) {
    const defaultHeaders = {
        'X-CSRFToken': getCookie('csrftoken'),
        ...options.headers,
    };
    if (options.body && !(options.body instanceof FormData)) {
        defaultHeaders['Content-Type'] = 'application/json';
    }
    const resp = await fetch(url, {
        ...options,
        headers: defaultHeaders,
    });
    return resp.json();
}

async function saveConfig() {
    const fields = document.querySelectorAll('.config-field');
    const data = {};
    fields.forEach(f => {
        const id = f.id;
        if (f.type === 'checkbox') {
            data[id] = f.checked;
        } else if (f.type === 'number') {
            data[id] = parseFloat(f.value) || 0;
        } else {
            data[id] = f.value;
        }
    });

    const result = await apiFetch(API.config, {
        method: 'PUT',
        body: JSON.stringify(data),
    });

    if (result && result.server_name !== undefined) {
        showToast('Configuración guardada correctamente', 'success');
    } else {
        showToast('Error al guardar la configuración', 'danger');
    }
}

function formatSize(bytes) {
    if (!bytes || bytes === 0) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return (bytes / Math.pow(1024, i)).toFixed(1) + ' ' + units[i];
}

function setButtonsVisibility(state) {
    const playBtn = document.getElementById('btnStart');
    const stopBtn = document.getElementById('btnStop');
    const restartBtn = document.getElementById('btnRestart');
    
    if (!playBtn || !stopBtn || !restartBtn) return;
    
    if (state === 'running') {
        playBtn.classList.add('d-none');
        stopBtn.classList.remove('d-none');
        restartBtn.classList.remove('d-none');
        
        playBtn.disabled = true;
        stopBtn.disabled = false;
        restartBtn.disabled = false;
    } else if (state === 'stopped' || state === 'exited') {
        playBtn.classList.remove('d-none');
        stopBtn.classList.add('d-none');
        restartBtn.classList.add('d-none');
        
        playBtn.disabled = false;
        stopBtn.disabled = true;
        restartBtn.disabled = true;
    } else {
        playBtn.classList.add('d-none');
        stopBtn.classList.add('d-none');
        restartBtn.classList.add('d-none');
        
        playBtn.disabled = true;
        stopBtn.disabled = true;
        restartBtn.disabled = true;
    }
}

async function checkStatus() {
    try {
        const status = await apiFetch(API.status);
        const badge = document.getElementById('statusBadge');
        const text = document.getElementById('statusText');

        if (status.status === 'running') {
            badge.className = 'badge bg-success';
            badge.innerHTML = '<i class="bi bi-circle-fill me-1"></i> En ejecución';
            if (text) text.innerHTML = '<span class="badge bg-success"><i class="bi bi-circle-fill me-1"></i> En ejecución</span>';
            setButtonsVisibility('running');

            // Render stats on dashboard overview if active and stats exist
            if (status.stats) {
                const stats = status.stats;
                const cpu = stats.cpu_pct || 0;
                const ramPct = stats.ram_pct || 0;
                const ramUsed = stats.ram_used || 0;
                const ramLimit = stats.ram_limit || 1;

                const cpuEl = document.getElementById('dashboardCpu');
                const cpuBar = document.getElementById('dashboardCpuBar');
                const ramEl = document.getElementById('dashboardRam');
                const ramBar = document.getElementById('dashboardRamBar');
                const ramBytes = document.getElementById('dashboardRamBytes');

                if (cpuEl) cpuEl.textContent = `${cpu}%`;
                if (cpuBar) cpuBar.style.width = `${Math.min(cpu, 100)}%`;
                if (ramEl) ramEl.textContent = `${ramPct}%`;
                if (ramBar) ramBar.style.width = `${Math.min(ramPct, 100)}%`;
                if (ramBytes) ramBytes.textContent = `${formatSize(ramUsed)} / ${formatSize(ramLimit)}`;
            }
        } else if (status.status === 'exited' || status.status === 'stopped') {
            badge.className = 'badge bg-secondary';
            badge.innerHTML = '<i class="bi bi-circle me-1"></i> Detenido';
            if (text) text.innerHTML = '<span class="badge bg-secondary"><i class="bi bi-circle me-1"></i> Detenido</span>';
            setButtonsVisibility('stopped');

            resetStatsUI();
        } else {
            badge.className = 'badge bg-warning text-dark';
            badge.innerHTML = '<i class="bi bi-circle me-1"></i> ' + (status.status || 'Desconocido');
            if (text) text.innerHTML = '<span class="badge bg-warning text-dark"><i class="bi bi-circle me-1"></i> ' + (status.status || 'Desconocido') + '</span>';
            setButtonsVisibility('other');

            resetStatsUI();
        }
    } catch (e) {
        console.error('Error checking status:', e);
    }
}

function resetStatsUI() {
    const cpuEl = document.getElementById('dashboardCpu');
    const cpuBar = document.getElementById('dashboardCpuBar');
    const ramEl = document.getElementById('dashboardRam');
    const ramBar = document.getElementById('dashboardRamBar');
    const ramBytes = document.getElementById('dashboardRamBytes');

    if (cpuEl) cpuEl.textContent = `0.0%`;
    if (cpuBar) cpuBar.style.width = `0%`;
    if (ramEl) ramEl.textContent = `0.0%`;
    if (ramBar) ramBar.style.width = `0%`;
    if (ramBytes) ramBytes.textContent = `0 MB / 0 MB`;
}

async function loadRecentLogs() {
    const logsContainer = document.getElementById('dashboardLogs');
    if (!logsContainer) return;
    
    try {
        const logs = await apiFetch(API.logs + '?tail=15');
        if (logs.length === 0) {
            logsContainer.innerHTML = '<div class="text-secondary">No hay actividad reciente. Inicia el servidor para ver los logs.</div>';
            return;
        }
        
        logsContainer.innerHTML = '';
        logs.forEach(log => {
            const line = document.createElement('div');
            const level = (log.level || 'INFO').toLowerCase();
            const ts = log.timestamp ? log.timestamp.slice(11, 19) + ' ' : '';
            line.className = `log-line log-${level}`;
            line.textContent = ts + log.content;
            logsContainer.appendChild(line);
        });
        logsContainer.scrollTop = logsContainer.scrollHeight;
    } catch (e) {
        logsContainer.innerHTML = '<div class="text-danger">Error al cargar actividad reciente</div>';
    }
}

async function serverAction(action) {
    let endpoint;
    if (action === 'start') endpoint = API.start;
    else if (action === 'stop') endpoint = API.stop;
    else if (action === 'restart') endpoint = API.restart;
    else return;

    const result = await apiFetch(endpoint, { method: 'POST' });
    if (result.success) {
        showToast(result.message || `Servidor ${action}ado`, 'success');
        setTimeout(checkStatus, 2000);
        if (action === 'start') {
            setTimeout(loadRecentLogs, 3000);
        }
    } else {
        showToast(result.error || `Error al ${action}ar servidor`, 'danger');
    }
}

async function previewCompose() {
    const result = await apiFetch(API.compose);
    if (result.yaml) {
        document.getElementById('composePreview').textContent = result.yaml;
        new bootstrap.Modal(document.getElementById('composeModal')).show();
    }
}

function copyCompose() {
    const text = document.getElementById('composePreview').textContent;
    navigator.clipboard.writeText(text).then(() => {
        showToast('Copiado al portapapeles', 'success');
    });
}

function showToast(message, type = 'success') {
    const container = document.getElementById('toastContainer') || (() => {
        const c = document.createElement('div');
        c.id = 'toastContainer';
        c.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        document.body.appendChild(c);
        return c;
    })();

    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-bg-${type} border-0`;
    toast.role = 'alert';
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    container.appendChild(toast);
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
    toast.addEventListener('hidden.bs.toast', () => toast.remove());
}

function showSection(section) {
    const sidebarLinks = document.querySelectorAll('.sidebar-link[data-section]');
    sidebarLinks.forEach(l => {
        if (l.dataset.section === section) {
            l.classList.add('active');
        } else {
            l.classList.remove('active');
        }
    });

    const dashboardSection = document.getElementById('section-dashboard');
    const configSection = document.getElementById('section-config');
    const worldSection = document.getElementById('section-worlds');
    const backupSection = document.getElementById('section-backups');
    const consoleSection = document.getElementById('section-console');
    const filesSection = document.getElementById('section-files');
    const addonsSection = document.getElementById('section-addons');
    const storeSection = document.getElementById('section-store');

    const allSections = [dashboardSection, configSection, worldSection, backupSection, consoleSection, filesSection, addonsSection, storeSection];
    allSections.forEach(el => {
        if (el) el.style.display = 'none';
    });

    if (section === 'dashboard' && dashboardSection) {
        dashboardSection.style.display = '';
        loadRecentLogs();
    } else if (section === 'config' && configSection) {
        configSection.style.display = '';
    } else if (section === 'worlds' && worldSection) {
        worldSection.style.display = '';
        loadWorlds();
    } else if (section === 'backups' && backupSection) {
        backupSection.style.display = '';
        loadBackups();
    } else if (section === 'console' && consoleSection) {
        consoleSection.style.display = '';
        initConsole();
        if (typeof fetchInitialLogs === 'function') fetchInitialLogs();
    } else if (section === 'files' && filesSection) {
        filesSection.style.display = '';
        loadFiles('');
    } else if (section === 'addons' && addonsSection) {
        addonsSection.style.display = '';
        if (typeof loadAddons === 'function') loadAddons('');
    } else if (section === 'store' && storeSection) {
        storeSection.style.display = '';
        if (typeof loadStore === 'function') loadStore();
    }

    if (window.innerWidth < 992) {
        const offcanvasEl = document.getElementById('sidebarCanvas');
        if (offcanvasEl) {
            const offcanvas = bootstrap.Offcanvas.getInstance(offcanvasEl);
            if (offcanvas) offcanvas.hide();
        }
    }
}

document.addEventListener('DOMContentLoaded', function() {
    csrftoken = getCookie('csrftoken');
    
    // Check initial section based on URL hash, default to dashboard
    const initialSection = window.location.hash.substring(1) || 'dashboard';
    showSection(initialSection);

    // Set up status checker
    checkStatus();
    setInterval(checkStatus, 5000); // Polling every 5s for stats

    // Set up hash change listener for navigation
    window.addEventListener('hashchange', function() {
        const section = window.location.hash.substring(1) || 'dashboard';
        showSection(section);
    });

    // Handle "Ver Consola Completa" link click
    const btnGoToConsole = document.getElementById('btnGoToConsole');
    if (btnGoToConsole) {
        btnGoToConsole.addEventListener('click', function(e) {
            e.preventDefault();
            window.location.hash = '#console';
        });
    }

    // Set up worlds file input listener
    const worldFileInput = document.getElementById('worldFileInput');
    if (worldFileInput) {
        worldFileInput.addEventListener('change', function(e) {
            if (this.files.length > 0) {
                const modal = new bootstrap.Modal(document.getElementById('worldUploadModal'));
                modal.show();
                const input = document.getElementById('worldUploadInput');
                const dt = new DataTransfer();
                dt.items.add(this.files[0]);
                input.files = dt.files;
                this.value = '';
            }
        });
    }
});
