let selectedBackup = '';

async function loadBackups() {
    const tbody = document.getElementById('backupsBody');
    if (!tbody) return;

    try {
        const backups = await apiFetch(API.backups);
        if (!backups.length) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="5" class="text-center text-secondary py-4">
                        <i class="bi bi-archive display-6 d-block mb-2"></i>
                        No hay backups. ¡Crea tu primer backup!
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = '';
        backups.forEach(b => {
            const size = formatSize(b.size_bytes);
            const date = new Date(b.created_at).toLocaleString('es-ES');
            const typeLabel = b.backup_type === 'full' ? 'Completo' : 'Solo mundos';
            const typeBadge = b.backup_type === 'full' ? 'bg-primary' : 'bg-info';

            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><i class="bi bi-file-zip me-2"></i>${b.filename}</td>
                <td><span class="badge ${typeBadge}">${typeLabel}</span></td>
                <td>${size}</td>
                <td>${date}</td>
                <td>
                    <button class="btn btn-sm btn-outline-warning" onclick="confirmRestore('${b.filename}')" title="Restaurar">
                        <i class="bi bi-arrow-counterclockwise"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger" onclick="deleteBackup('${b.filename}')" title="Eliminar">
                        <i class="bi bi-trash"></i>
                    </button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-danger">Error al cargar backups</td></tr>';
    }
}

async function createBackup(type) {
    const result = await apiFetch(API.backupCreate, {
        method: 'POST',
        body: JSON.stringify({ type }),
    });

    if (result.success) {
        showToast(result.message, 'success');
        loadBackups();
    } else {
        showToast(result.error || 'Error al crear backup', 'danger');
    }
}

function confirmRestore(filename) {
    selectedBackup = filename;
    document.getElementById('restoreFileName').textContent = filename;
    new bootstrap.Modal(document.getElementById('restoreModal')).show();
}

async function restoreBackup() {
    if (!selectedBackup) return;
    const result = await apiFetch(`/api/backups/${encodeURIComponent(selectedBackup)}/restore/`, {
        method: 'POST',
    });

    bootstrap.Modal.getInstance(document.getElementById('restoreModal')).hide();

    if (result.success) {
        showToast(result.message, 'success');
        setTimeout(checkStatus, 2000);
        loadBackups();
    } else {
        showToast(result.error || 'Error al restaurar', 'danger');
    }
}

async function deleteBackup(filename) {
    if (!confirm(`¿Eliminar backup "${filename}"?`)) return;
    const result = await apiFetch(`/api/backups/${encodeURIComponent(filename)}/delete/`, {
        method: 'DELETE',
    });

    if (result.success) {
        showToast(result.message, 'success');
        loadBackups();
    } else {
        showToast(result.error, 'danger');
    }
}
