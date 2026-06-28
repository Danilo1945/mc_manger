let currentAddonWorld = '';

async function loadAddons(world = '') {
    const worldSelect = document.getElementById('addonWorldSelect');
    const behaviorList = document.getElementById('behaviorPacksList');
    const resourceList = document.getElementById('resourcePacksList');
    
    if (!behaviorList || !resourceList) return;
    
    try {
        const url = `/api/addons/${world ? '?world=' + encodeURIComponent(world) : ''}`;
        const result = await apiFetch(url);
        
        if (result.error) {
            behaviorList.innerHTML = `<div class="col-12 text-center text-danger py-4">${result.error}</div>`;
            resourceList.innerHTML = `<div class="col-12 text-center text-danger py-4">${result.error}</div>`;
            return;
        }
        
        currentAddonWorld = result.target_world;
        
        // Render world select options if they are not already filled or when reloading
        if (worldSelect) {
            worldSelect.innerHTML = '';
            result.worlds.forEach(w => {
                const opt = document.createElement('option');
                opt.value = w.folder;
                opt.textContent = w.name + (w.folder === result.active_world ? ' (Activo actualmente)' : '');
                if (w.folder === currentAddonWorld) {
                    opt.selected = true;
                }
                worldSelect.appendChild(opt);
            });
        }
        
        // Update help text
        const helpText = document.getElementById('addonActiveWorldHelp');
        if (helpText) {
            if (currentAddonWorld === result.active_world) {
                helpText.innerHTML = '<span class="text-success fw-semibold"><i class="bi bi-info-circle me-1"></i>Mundo activo seleccionado.</span> Las modificaciones en este mundo reiniciarán el servidor si está encendido.';
            } else {
                helpText.innerHTML = '<span class="text-warning"><i class="bi bi-info-circle me-1"></i>Mundo inactivo seleccionado.</span> Las modificaciones se aplicarán cuando actives este mundo.';
            }
        }
        
        const behaviors = result.addons.filter(a => a.type === 'behavior');
        const resources = result.addons.filter(a => a.type === 'resource');
        
        // Render Behaviors
        renderAddonList(behaviorList, behaviors, 'behavior');
        
        // Render Resources
        renderAddonList(resourceList, resources, 'resource');
        
    } catch (e) {
        behaviorList.innerHTML = `<div class="col-12 text-center text-danger py-4">Error al conectar con la API de complementos</div>`;
        resourceList.innerHTML = `<div class="col-12 text-center text-danger py-4">Error al conectar con la API de complementos</div>`;
    }
}

function renderAddonList(container, items, type) {
    if (items.length === 0) {
        container.innerHTML = `
            <div class="col-12 text-center text-secondary py-5">
                <i class="bi ${type === 'behavior' ? 'bi-box-seam' : 'bi-palette'} display-5 d-block mb-2"></i>
                No hay ${type === 'behavior' ? 'mods' : 'texturas'} disponibles. ¡Sube tu primer archivo!
            </div>
        `;
        return;
    }
    
    container.innerHTML = '';
    items.forEach(item => {
        const col = document.createElement('div');
        col.className = 'col-md-6 col-lg-4';
        
        const verStr = Array.isArray(item.version) ? item.version.join('.') : item.version;
        
        col.innerHTML = `
            <div class="card h-100 border ${item.is_installed ? 'border-success bg-success bg-opacity-10' : 'bg-body-tertiary'} shadow-sm">
                <div class="card-body d-flex flex-column">
                    <div class="d-flex justify-content-between align-items-start mb-2 gap-2">
                        <h6 class="mb-0 fw-semibold text-truncate" title="${item.name}">${item.name}</h6>
                        <div>
                            ${item.is_world_specific ? '<span class="badge bg-warning text-dark me-1" title="Instalado en la carpeta de este mundo"><i class="bi bi-folder2"></i> Local</span>' : ''}
                            <span class="badge ${item.is_installed ? 'bg-success' : 'bg-secondary'} small">v${verStr}</span>
                        </div>
                    </div>
                    
                    <p class="text-secondary small flex-grow-1 mb-3" style="display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;" title="${item.description || 'Sin descripción'}">
                        ${item.description || 'Sin descripción proporcionada.'}
                    </p>
                    
                    <div class="text-secondary mb-3" style="font-size: 0.75rem;">
                        <div class="text-truncate"><strong>UUID:</strong> ${item.uuid}</div>
                        <div class="text-truncate"><strong>Carpeta:</strong> ${item.folder}</div>
                    </div>
                    
                    <div class="mt-auto pt-2 border-top border-secondary-subtle">
                        ${item.is_installed ? `
                            <button class="btn btn-danger btn-sm w-100 d-flex align-items-center justify-content-center gap-1 shadow-sm" onclick="toggleAddon('${item.uuid}', '${type}', 'disable', this)">
                                <i class="bi bi-x-circle"></i> Desactivar
                            </button>
                        ` : `
                            <button class="btn btn-outline-success btn-sm w-100 d-flex align-items-center justify-content-center gap-1" onclick="toggleAddon('${item.uuid}', '${type}', 'enable', this)">
                                <i class="bi bi-check-circle"></i> Activar
                            </button>
                        `}
                    </div>
                </div>
            </div>
        `;
        container.appendChild(col);
    });
}

function onAddonWorldChange() {
    const worldSelect = document.getElementById('addonWorldSelect');
    if (worldSelect) {
        loadAddons(worldSelect.value);
    }
}

async function toggleAddon(packUuid, packType, action, btn) {
    if (!currentAddonWorld) return;
    
    let originalHTML = '';
    if (btn) {
        const allButtons = document.querySelectorAll('#addonTabContent button');
        allButtons.forEach(b => b.disabled = true);
        originalHTML = btn.innerHTML;
        btn.innerHTML = `<span class="spinner-border spinner-border-sm me-1" role="status"></span>${action === 'enable' ? 'Activando...' : 'Desactivando...'}`;
    }
    
    try {
        const result = await apiFetch('/api/addons/toggle/', {
            method: 'POST',
            body: JSON.stringify({
                world: currentAddonWorld,
                pack_uuid: packUuid,
                pack_type: packType,
                action: action
            })
        });
        
        if (result.success) {
            showToast(result.message, 'success');
            await loadAddons(currentAddonWorld);
            if (typeof checkStatus === 'function') {
                setTimeout(checkStatus, 2000);
            }
        } else {
            showToast(result.error || 'Error al modificar complemento', 'danger');
            const allButtons = document.querySelectorAll('#addonTabContent button');
            allButtons.forEach(b => b.disabled = false);
            if (btn) btn.innerHTML = originalHTML;
        }
    } catch (e) {
        showToast('Error al conectar con el servidor', 'danger');
        const allButtons = document.querySelectorAll('#addonTabContent button');
        allButtons.forEach(b => b.disabled = false);
        if (btn) btn.innerHTML = originalHTML;
    }
}

async function uploadAddon() {
    const input = document.getElementById('addonUploadInput');
    if (!input || !input.files.length) return;
    
    const file = input.files[0];
    const formData = new FormData();
    formData.append('file', file);
    
    const spinner = document.getElementById('addonsUploadSpinner');
    if (spinner) spinner.classList.remove('d-none');
    
    try {
        const response = await fetch('/api/addons/upload/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: formData
        });
        const result = await response.json();
        
        if (result.success) {
            showToast(result.message, 'success');
            loadAddons(currentAddonWorld);
        } else {
            showToast(result.error || 'Error al subir el complemento', 'danger');
        }
    } catch (e) {
        showToast('Error al conectar con el servidor', 'danger');
    } finally {
        if (spinner) spinner.classList.add('d-none');
        input.value = '';
    }
}
