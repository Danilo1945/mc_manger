async function loadWorlds() {
    const container = document.getElementById('worldsList');
    if (!container) return;

    try {
        const worlds = await apiFetch(API.worlds);
        if (!worlds.length) {
            container.innerHTML = `
                <div class="col-12 text-center text-secondary py-5">
                    <i class="bi bi-globe display-4 d-block mb-3"></i>
                    <p>No hay mundos disponibles. ¡Sube tu primer mundo!</p>
                </div>
            `;
            return;
        }

        container.innerHTML = '';
        worlds.forEach(w => {
            const size = formatSize(w.size_bytes);
            const col = document.createElement('div');
            col.className = 'col-md-6 col-lg-4';
            col.innerHTML = `
                <div class="card world-card h-100 border ${w.is_active ? 'active-world border-success' : ''}">
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-start mb-2">
                            <h6 class="mb-0 fw-semibold">${w.name}</h6>
                            ${w.is_active ? '<span class="badge bg-success">Activo</span>' : ''}
                        </div>
                        <small class="text-secondary d-block mb-2">
                            <i class="bi bi-folder me-1"></i>${w.folder}
                        </small>
                        <small class="text-secondary d-block">
                            <i class="bi bi-hdd me-1"></i>${size}
                            <span class="mx-2">|</span>
                            <i class="bi bi-people me-1"></i>${w.player_count || 0} jugadores
                        </small>
                        <div class="mt-3 d-flex gap-1">
                            ${!w.is_active ? `
                                <button class="btn btn-outline-success btn-sm flex-grow-1" onclick="activateWorld('${w.folder}', this)">
                                    <i class="bi bi-check-lg me-1"></i>Activar
                                </button>
                            ` : ''}
                            <button class="btn btn-outline-danger btn-sm" onclick="deleteWorld('${w.folder}', this)">
                                <i class="bi bi-trash"></i>
                            </button>
                        </div>
                    </div>
                </div>
            `;
            container.appendChild(col);
        });
    } catch (e) {
        container.innerHTML = '<div class="col-12 text-center text-danger">Error al cargar mundos</div>';
    }
}

async function uploadWorld() {
    const input = document.getElementById('worldUploadInput');
    if (!input.files.length) return;

    const formData = new FormData();
    formData.append('file', input.files[0]);

    const progress = document.getElementById('worldUploadProgress');
    progress.classList.remove('d-none');

    const result = await fetch(API.worldUpload, {
        method: 'POST',
        headers: { 'X-CSRFToken': getCookie('csrftoken') },
        body: formData,
    }).then(r => r.json());

    progress.classList.add('d-none');

    if (result.success) {
        showToast(result.message, 'success');
        bootstrap.Modal.getInstance(document.getElementById('worldUploadModal')).hide();
        input.value = '';
        loadWorlds();
    } else {
        showToast(result.error || 'Error al subir mundo', 'danger');
    }
}

async function activateWorld(folder, btn) {
    let originalHTML = '';
    if (btn) {
        const allButtons = document.querySelectorAll('#worldsList button');
        allButtons.forEach(b => b.disabled = true);
        originalHTML = btn.innerHTML;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status"></span>Activando...';
    }

    try {
        const result = await apiFetch(`/api/worlds/${folder}/activate/`, { method: 'POST' });
        if (result.success) {
            showToast(result.message, 'success');
            await loadWorlds();
            if (typeof loadServerStatus === 'function') loadServerStatus();
        } else {
            showToast(result.error || 'Error al activar mundo', 'danger');
            const allButtons = document.querySelectorAll('#worldsList button');
            allButtons.forEach(b => b.disabled = false);
            if (btn) btn.innerHTML = originalHTML;
        }
    } catch (e) {
        showToast('Error de red al activar el mundo', 'danger');
        const allButtons = document.querySelectorAll('#worldsList button');
        allButtons.forEach(b => b.disabled = false);
        if (btn) btn.innerHTML = originalHTML;
    }
}

async function deleteWorld(folder, btn) {
    if (!confirm(`¿Eliminar el mundo "${folder}"? Esta acción no se puede deshacer.`)) return;

    let originalHTML = '';
    if (btn) {
        const allButtons = document.querySelectorAll('#worldsList button');
        allButtons.forEach(b => b.disabled = true);
        originalHTML = btn.innerHTML;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status"></span>';
    }

    try {
        const result = await apiFetch(`/api/worlds/${folder}/delete/`, { method: 'DELETE' });
        if (result.success) {
            showToast(result.message, 'success');
            await loadWorlds();
        } else {
            showToast(result.error || 'Error al eliminar mundo', 'danger');
            const allButtons = document.querySelectorAll('#worldsList button');
            allButtons.forEach(b => b.disabled = false);
            if (btn) btn.innerHTML = originalHTML;
        }
    } catch (e) {
        showToast('Error de red al eliminar el mundo', 'danger');
        const allButtons = document.querySelectorAll('#worldsList button');
        allButtons.forEach(b => b.disabled = false);
        if (btn) btn.innerHTML = originalHTML;
    }
}

function formatSize(bytes) {
    if (!bytes || bytes === 0) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return (bytes / Math.pow(1024, i)).toFixed(1) + ' ' + units[i];
}
