let storeCatalog = [];
let storeFilterCategory = 'all';

async function loadStore() {
    const container = document.getElementById('storeItemsList');
    if (!container) return;
    
    try {
        const result = await apiFetch('/api/store/');
        
        if (result.error) {
            container.innerHTML = `<div class="col-12 text-center text-danger py-4">${result.error}</div>`;
            return;
        }
        
        storeCatalog = result || [];
        filterStore(storeFilterCategory);
        
    } catch (e) {
        container.innerHTML = `<div class="col-12 text-center text-danger py-4">Error al conectar con la API de la tienda</div>`;
    }
}

function filterStore(category, btnElement = null) {
    storeFilterCategory = category;
    
    // Manage active buttons in filters
    if (btnElement) {
        const buttons = btnElement.parentElement.querySelectorAll('button');
        buttons.forEach(btn => btn.classList.remove('active'));
        btnElement.classList.add('active');
    }
    
    const container = document.getElementById('storeItemsList');
    if (!container) return;
    
    let filtered = storeCatalog;
    if (category !== 'all') {
        filtered = storeCatalog.filter(item => item.type === category);
    }
    
    renderStoreItems(container, filtered);
}

function renderStoreItems(container, items) {
    if (items.length === 0) {
        container.innerHTML = `
            <div class="col-12 text-center text-secondary py-5">
                <i class="bi bi-shop display-4 d-block mb-3"></i>
                No se encontraron complementos en esta categoría.
            </div>
        `;
        return;
    }
    
    container.innerHTML = '';
    items.forEach(item => {
        const col = document.createElement('div');
        col.className = 'col-md-6 col-lg-4';
        
        // Define badge style based on type
        let typeBadge = '';
        if (item.type === 'world') {
            typeBadge = '<span class="badge bg-primary"><i class="bi bi-globe me-1"></i>Mundo</span>';
        } else if (item.type === 'behavior') {
            typeBadge = '<span class="badge bg-success"><i class="bi bi-gear-fill me-1"></i>Mod</span>';
        } else {
            typeBadge = '<span class="badge bg-info text-dark"><i class="bi bi-palette-fill me-1"></i>Textura</span>';
        }
        
        // Use thumbnail or fallback
        const thumbUrl = item.thumbnail || 'https://raw.githubusercontent.com/mojang/bedrock-samples/main/resource_pack/pack_icon.png';
        
        col.innerHTML = `
            <div class="card h-100 border bg-body-tertiary shadow-sm overflow-hidden">
                <div style="height: 140px; overflow: hidden; background-color: #1e1e1e; position: relative;" class="d-flex align-items-center justify-content-center">
                    <img src="${thumbUrl}" alt="${item.name}" style="width: 100%; height: 100%; object-fit: cover;" onerror="this.src='https://raw.githubusercontent.com/mojang/bedrock-samples/main/resource_pack/pack_icon.png';">
                    <div style="position: absolute; top: 10px; left: 10px;">
                        ${typeBadge}
                    </div>
                    <div style="position: absolute; top: 10px; right: 10px;">
                        <span class="badge bg-dark border border-secondary">v${item.version}</span>
                    </div>
                </div>
                <div class="card-body d-flex flex-column p-3">
                    <h6 class="fw-bold mb-2 text-truncate" title="${item.name}">${item.name}</h6>
                    <p class="text-secondary small flex-grow-1 mb-3" style="display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden;" title="${item.description}">
                        ${item.description || 'Sin descripción.'}
                    </p>
                    
                    <div class="mt-auto pt-2 border-top border-secondary-subtle">
                        <button class="btn btn-success btn-sm w-100 d-flex align-items-center justify-content-center gap-1 shadow-sm" onclick="installStoreItem('${item.id}', this)">
                            <i class="bi bi-download"></i> Instalar
                        </button>
                    </div>
                </div>
            </div>
        `;
        container.appendChild(col);
    });
}

async function installStoreItem(itemId, btn) {
    if (!btn || btn.disabled) return;
    
    const originalText = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status"></span>Instalando...';
    
    try {
        const result = await apiFetch('/api/store/install/', {
            method: 'POST',
            body: JSON.stringify({ item_id: itemId })
        });
        
        if (result.success) {
            showToast(result.message || 'Instalado correctamente', 'success');
            
            // Premium feedback change
            btn.className = 'btn btn-outline-success btn-sm w-100 d-flex align-items-center justify-content-center gap-1 disabled';
            btn.innerHTML = '<i class="bi bi-check-circle-fill"></i> ¡Instalado!';
            
            // Reload worlds list or addons list if they are active
            if (typeof loadWorlds === 'function') loadWorlds();
            if (typeof loadAddons === 'function') loadAddons();
        } else {
            showToast(result.error || 'Error al descargar e instalar el complemento', 'danger');
            btn.disabled = false;
            btn.innerHTML = originalText;
        }
    } catch (e) {
        showToast('Error de red al instalar el complemento', 'danger');
        btn.disabled = false;
        btn.innerHTML = originalText;
    }
}
