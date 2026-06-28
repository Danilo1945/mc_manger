let currentFilePath = '';
let textFileEditorModal = null;
let currentEditingPath = '';

async function loadFiles(path = '') {
    currentFilePath = path;
    const tbody = document.getElementById('filesBody');
    if (!tbody) return;

    // Render breadcrumbs
    renderBreadcrumbs(path);

    try {
        const result = await apiFetch(`${API.files || '/api/files/'}?path=${encodeURIComponent(path)}`);
        
        if (result.error) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="4" class="text-center text-danger py-4">
                        <i class="bi bi-exclamation-triangle display-6 d-block mb-2"></i>
                        ${result.error}
                    </td>
                </tr>
            `;
            return;
        }

        const items = result.items || [];
        if (items.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="4" class="text-center text-secondary py-4">
                        <i class="bi bi-folder display-6 d-block mb-2"></i>
                        Esta carpeta está vacía.
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = '';

        // Add parent directory (..) option if not at root
        if (path) {
            const parts = path.split('/');
            parts.pop();
            const parentPath = parts.join('/');
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>
                    <div class="d-flex align-items-center">
                        <i class="bi bi-arrow-up-circle-fill text-secondary me-2 fs-5"></i>
                        <a href="javascript:void(0)" class="text-decoration-none fw-semibold" onclick="loadFiles('${parentPath}')">..</a>
                    </div>
                </td>
                <td>-</td>
                <td>-</td>
                <td>-</td>
            `;
            tbody.appendChild(tr);
        }

        items.forEach(item => {
            const tr = document.createElement('tr');
            
            // Name & Icon
            const icon = item.is_dir ? '<i class="bi bi-folder-fill text-warning me-2 fs-5"></i>' : '<i class="bi bi-file-earmark-code text-info me-2 fs-5"></i>';
            const nameEl = item.is_dir 
                ? `<a href="javascript:void(0)" class="text-decoration-none fw-semibold" onclick="loadFiles('${joinPaths(path, item.name)}')">${item.name}</a>` 
                : `<span class="fw-normal text-light">${item.name}</span>`;

            // Size
            const size = item.is_dir ? '-' : formatSize(item.size);

            // Date
            const modified = new Date(item.modified * 1000).toLocaleString('es-ES');

            // Actions
            let actions = '';
            if (item.is_dir) {
                actions = `
                    <button class="btn btn-sm btn-outline-danger" onclick="deleteFile('${joinPaths(path, item.name)}')" title="Eliminar Carpeta">
                        <i class="bi bi-trash"></i>
                    </button>
                `;
            } else {
                const isEditable = isEditableFile(item.name);
                const editButton = isEditable 
                    ? `<button class="btn btn-sm btn-outline-primary me-1" onclick="openFileEditor('${joinPaths(path, item.name)}')" title="Editar Archivo">
                           <i class="bi bi-pencil-square"></i>
                       </button>` 
                    : '';
                actions = `
                    <div class="d-flex">
                        ${editButton}
                        <a href="/api/files/download/?path=${encodeURIComponent(joinPaths(path, item.name))}" class="btn btn-sm btn-outline-success me-1" title="Descargar" download>
                            <i class="bi bi-download"></i>
                        </a>
                        <button class="btn btn-sm btn-outline-danger" onclick="deleteFile('${joinPaths(path, item.name)}')" title="Eliminar">
                            <i class="bi bi-trash"></i>
                        </button>
                    </div>
                `;
            }

            tr.innerHTML = `
                <td><div class="d-flex align-items-center">${icon}${nameEl}</div></td>
                <td>${size}</td>
                <td>${modified}</td>
                <td>${actions}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        tbody.innerHTML = '<tr><td colspan="4" class="text-center text-danger">Error al conectar con la API de archivos</td></tr>';
    }
}

function joinPaths(parent, child) {
    if (!parent) return child;
    return `${parent}/${child}`;
}

function renderBreadcrumbs(path) {
    const breadcrumb = document.getElementById('filesBreadcrumb');
    if (!breadcrumb) return;

    breadcrumb.innerHTML = '';
    
    // Root level
    const rootLi = document.createElement('li');
    rootLi.className = 'breadcrumb-item';
    if (!path) {
        rootLi.className += ' active text-secondary';
        rootLi.textContent = 'Raíz (/data)';
    } else {
        rootLi.innerHTML = `<a href="javascript:void(0)" class="text-success text-decoration-none" onclick="loadFiles('')">Raíz (/data)</a>`;
    }
    breadcrumb.appendChild(rootLi);

    if (path) {
        const parts = path.split('/');
        let currentBuildPath = '';
        
        parts.forEach((part, index) => {
            currentBuildPath = joinPaths(currentBuildPath, part);
            const li = document.createElement('li');
            li.className = 'breadcrumb-item';
            
            if (index === parts.length - 1) {
                li.className += ' active text-secondary';
                li.textContent = part;
            } else {
                const clickPath = currentBuildPath;
                li.innerHTML = `<a href="javascript:void(0)" class="text-success text-decoration-none" onclick="loadFiles('${clickPath}')">${part}</a>`;
            }
            breadcrumb.appendChild(li);
        });
    }
}

function isEditableFile(name) {
    const editableExtensions = ['.json', '.properties', '.txt', '.conf', '.yml', '.yaml', '.sh', '.py'];
    return editableExtensions.some(ext => name.toLowerCase().endsWith(ext));
}

async function createFolder() {
    const name = prompt('Ingresa el nombre de la nueva carpeta:');
    if (!name || !name.trim()) return;

    const result = await apiFetch('/api/files/create-folder/', {
        method: 'POST',
        body: JSON.stringify({
            path: currentFilePath,
            name: name.trim()
        })
    });

    if (result.success) {
        showToast(result.message, 'success');
        loadFiles(currentFilePath);
    } else {
        showToast(result.error || 'Error al crear la carpeta', 'danger');
    }
}

async function uploadFile() {
    const input = document.getElementById('fileUploadInput');
    if (!input || !input.files.length) return;

    const file = input.files[0];
    const formData = new FormData();
    formData.append('file', file);
    formData.append('path', currentFilePath);

    const spinner = document.getElementById('filesUploadSpinner');
    if (spinner) spinner.classList.remove('d-none');

    try {
        const response = await fetch('/api/files/upload/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: formData
        });
        const result = await response.json();

        if (result.success) {
            showToast(result.message, 'success');
            loadFiles(currentFilePath);
        } else {
            showToast(result.error || 'Error al subir el archivo', 'danger');
        }
    } catch (e) {
        showToast('Error al conectar con el servidor', 'danger');
    } finally {
        if (spinner) spinner.classList.add('d-none');
        input.value = '';
    }
}

async function deleteFile(path) {
    if (!confirm(`¿Estás seguro de que deseas eliminar "${path}"? Esta acción no se puede deshacer.`)) return;

    const result = await apiFetch(`/api/files/delete/?path=${encodeURIComponent(path)}`, {
        method: 'DELETE'
    });

    if (result.success) {
        showToast(result.message, 'success');
        loadFiles(currentFilePath);
    } else {
        showToast(result.error || 'Error al eliminar', 'danger');
    }
}

async function openFileEditor(path) {
    currentEditingPath = path;
    const modalEl = document.getElementById('fileEditorModal');
    if (!modalEl) return;

    const titleEl = document.getElementById('fileEditorTitle');
    const textarea = document.getElementById('fileEditorTextarea');
    
    if (titleEl) titleEl.textContent = `Editar: ${path}`;
    if (textarea) textarea.value = 'Cargando contenido...';

    textFileEditorModal = new bootstrap.Modal(modalEl);
    textFileEditorModal.show();

    try {
        const result = await apiFetch(`/api/files/content/?path=${encodeURIComponent(path)}`);
        if (result.success) {
            textarea.value = result.content;
        } else {
            textarea.value = `Error: ${result.error}`;
        }
    } catch (e) {
        textarea.value = 'Error al cargar contenido del archivo';
    }
}

async function saveEditedFile() {
    if (!currentEditingPath) return;

    const textarea = document.getElementById('fileEditorTextarea');
    const content = textarea ? textarea.value : '';

    const saveBtn = document.getElementById('fileEditorSaveBtn');
    if (saveBtn) {
        saveBtn.disabled = true;
        saveBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Guardando...';
    }

    try {
        const result = await apiFetch('/api/files/content/', {
            method: 'PUT',
            body: JSON.stringify({
                path: currentEditingPath,
                content: content
            })
        });

        if (result.success) {
            showToast(result.message, 'success');
            if (textFileEditorModal) textFileEditorModal.hide();
            loadFiles(currentFilePath);
        } else {
            showToast(result.error || 'Error al guardar el archivo', 'danger');
        }
    } catch (e) {
        showToast('Error al conectar con el servidor', 'danger');
    } finally {
        if (saveBtn) {
            saveBtn.disabled = false;
            saveBtn.innerHTML = '<i class="bi bi-floppy me-1"></i>Guardar';
        }
    }
}
