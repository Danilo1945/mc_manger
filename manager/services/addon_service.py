import os
import json
import zipfile
import shutil
import tempfile

DATA_DIR = '/data'
BEHAVIOR_DIR = os.path.join(DATA_DIR, 'behavior_packs')
RESOURCE_DIR = os.path.join(DATA_DIR, 'resource_packs')
WORLDS_DIR = os.path.join(DATA_DIR, 'worlds')


def clean_filename(name):
    return "".join(c for c in name if c.isalnum() or c in (' ', '_', '-')).rstrip()


def get_pack_info(pack_path, pack_type):
    """
    Reads manifest.json from a pack directory and returns a dict with info.
    """
    manifest_path = os.path.join(pack_path, 'manifest.json')
    info = {
        'name': os.path.basename(pack_path),
        'description': '',
        'uuid': '',
        'version': [1, 0, 0],
        'type': pack_type,
        'folder': os.path.basename(pack_path)
    }
    
    if os.path.isfile(manifest_path):
        try:
            with open(manifest_path, 'r', encoding='utf-8', errors='replace') as f:
                data = json.load(f)
                header = data.get('header', {})
                info['name'] = header.get('name', info['name'])
                info['description'] = header.get('description', '')
                info['uuid'] = header.get('uuid', '')
                version = header.get('version', [1, 0, 0])
                if isinstance(version, str):
                    try:
                        version = [int(x) for x in version.split('.')]
                    except ValueError:
                        version = [1, 0, 0]
                elif not isinstance(version, list):
                    version = [1, 0, 0]
                info['version'] = version
        except Exception:
            pass
            
    return info


def scan_addons(world_folder=None):
    os.makedirs(BEHAVIOR_DIR, exist_ok=True)
    os.makedirs(RESOURCE_DIR, exist_ok=True)
    
    addons = []
    seen_uuids = set()
    
    # 1. Scan world-specific packs first if a world is selected
    if world_folder:
        world_path = os.path.join(WORLDS_DIR, world_folder)
        world_behavior_dir = os.path.join(world_path, 'behavior_packs')
        world_resource_dir = os.path.join(world_path, 'resource_packs')
        
        # Scan world behavior packs
        if os.path.isdir(world_behavior_dir):
            for folder in sorted(os.listdir(world_behavior_dir)):
                folder_path = os.path.join(world_behavior_dir, folder)
                if os.path.isdir(folder_path):
                    info = get_pack_info(folder_path, 'behavior')
                    info['is_world_specific'] = True
                    info['world'] = world_folder
                    addons.append(info)
                    if info.get('uuid'):
                        seen_uuids.add(info['uuid'])
                        
        # Scan world resource packs
        if os.path.isdir(world_resource_dir):
            for folder in sorted(os.listdir(world_resource_dir)):
                folder_path = os.path.join(world_resource_dir, folder)
                if os.path.isdir(folder_path):
                    info = get_pack_info(folder_path, 'resource')
                    info['is_world_specific'] = True
                    info['world'] = world_folder
                    addons.append(info)
                    if info.get('uuid'):
                        seen_uuids.add(info['uuid'])
                        
    # 2. Scan global behavior packs
    if os.path.isdir(BEHAVIOR_DIR):
        for folder in sorted(os.listdir(BEHAVIOR_DIR)):
            folder_path = os.path.join(BEHAVIOR_DIR, folder)
            if os.path.isdir(folder_path):
                info = get_pack_info(folder_path, 'behavior')
                if info.get('uuid') not in seen_uuids:
                    info['is_world_specific'] = False
                    addons.append(info)
                    if info.get('uuid'):
                        seen_uuids.add(info['uuid'])
                        
    # 3. Scan global resource packs
    if os.path.isdir(RESOURCE_DIR):
        for folder in sorted(os.listdir(RESOURCE_DIR)):
            folder_path = os.path.join(RESOURCE_DIR, folder)
            if os.path.isdir(folder_path):
                info = get_pack_info(folder_path, 'resource')
                if info.get('uuid') not in seen_uuids:
                    info['is_world_specific'] = False
                    addons.append(info)
                    if info.get('uuid'):
                        seen_uuids.add(info['uuid'])
                        
    return addons


def import_addon(file_obj):
    result = {'success': False, 'error': '', 'imported_packs': []}
    os.makedirs(BEHAVIOR_DIR, exist_ok=True)
    os.makedirs(RESOURCE_DIR, exist_ok=True)
    
    suffix = os.path.splitext(file_obj.name)[1].lower()
    if suffix not in ('.zip', '.mcpack', '.mcaddon'):
        result['error'] = 'Formato no soportado. Usa .zip, .mcpack o .mcaddon'
        return result
        
    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = os.path.join(tmpdir, file_obj.name)
        with open(zip_path, 'wb') as f:
            for chunk in file_obj.chunks():
                f.write(chunk)
                
        extract_to = os.path.join(tmpdir, 'extracted')
        os.makedirs(extract_to, exist_ok=True)
        
        try:
            with zipfile.ZipFile(zip_path, 'r') as zf:
                zf.extractall(extract_to)
        except zipfile.BadZipFile:
            result['error'] = 'El archivo no es un archivo zip válido'
            return result
            
        # Find all directories that contain a manifest.json
        manifest_dirs = []
        for dirpath, _, filenames in os.walk(extract_to):
            if 'manifest.json' in filenames:
                manifest_dirs.append(dirpath)
                
        if not manifest_dirs:
            result['error'] = 'No se encontró ningún manifest.json válido'
            return result
            
        for pack_path in manifest_dirs:
            manifest_file = os.path.join(pack_path, 'manifest.json')
            try:
                with open(manifest_file, 'r', encoding='utf-8', errors='replace') as f:
                    data = json.load(f)
                    header = data.get('header', {})
                    uuid = header.get('uuid', '')
                    name = header.get('name', 'Unnamed Pack')
                    version = header.get('version', [1, 0, 0])
                    
                    # Determine type from modules
                    modules = data.get('modules', [])
                    is_resource = False
                    for mod in modules:
                        if mod.get('type') == 'resources':
                            is_resource = True
                            break
                            
                    pack_type = 'resource' if is_resource else 'behavior'
                    target_parent = RESOURCE_DIR if is_resource else BEHAVIOR_DIR
                    
                    # Create a folder name
                    folder_name = clean_filename(name).replace(' ', '_') or 'addon_pack'
                    
                    # Let's check if a folder with the same name already exists
                    dest_path = os.path.join(target_parent, folder_name)
                    
                    # If it exists, check UUID to overwrite or make unique
                    if os.path.exists(dest_path):
                        existing_manifest = os.path.join(dest_path, 'manifest.json')
                        existing_uuid = ''
                        if os.path.isfile(existing_manifest):
                            try:
                                with open(existing_manifest, 'r') as f_exist:
                                    existing_data = json.load(f_exist)
                                    existing_uuid = existing_data.get('header', {}).get('uuid', '')
                            except Exception:
                                pass
                        
                        if existing_uuid != uuid:
                            counter = 1
                            while os.path.exists(os.path.join(target_parent, f'{folder_name}_{counter}')):
                                counter += 1
                            folder_name = f'{folder_name}_{counter}'
                            dest_path = os.path.join(target_parent, folder_name)
                        else:
                            shutil.rmtree(dest_path)
                            
                    shutil.copytree(pack_path, dest_path)
                    result['imported_packs'].append({
                        'name': name,
                        'type': pack_type,
                        'uuid': uuid,
                        'version': version,
                        'folder': folder_name
                    })
            except Exception:
                pass
                
        if not result['imported_packs']:
            result['error'] = 'No se pudo importar ningún complemento válido de las carpetas extraídas'
            return result
            
        result['success'] = True
        result['message'] = f"Importados correctamente {len(result['imported_packs'])} complementos."
        
    return result


def get_installed_packs(world_folder):
    world_path = os.path.join(WORLDS_DIR, world_folder)
    if not os.path.isdir(world_path):
        return {'behavior': [], 'resource': []}
        
    behavior_json_path = os.path.join(world_path, 'world_behavior_packs.json')
    resource_json_path = os.path.join(world_path, 'world_resource_packs.json')
    
    behavior_installed = []
    resource_installed = []
    
    if os.path.isfile(behavior_json_path):
        try:
            with open(behavior_json_path, 'r') as f:
                data = json.load(f)
                if isinstance(data, list):
                    behavior_installed = [pack.get('pack_id') for pack in data if 'pack_id' in pack]
        except Exception:
            pass
            
    if os.path.isfile(resource_json_path):
        try:
            with open(resource_json_path, 'r') as f:
                data = json.load(f)
                if isinstance(data, list):
                    resource_installed = [pack.get('pack_id') for pack in data if 'pack_id' in pack]
        except Exception:
            pass
            
    return {
        'behavior': behavior_installed,
        'resource': resource_installed
    }


def toggle_addon(world_folder, pack_uuid, pack_type, action):
    world_path = os.path.join(WORLDS_DIR, world_folder)
    if not os.path.isdir(world_path):
        return {'success': False, 'error': 'El mundo especificado no existe'}
        
    # Find the pack to get its version and name
    available_addons = scan_addons(world_folder)
    pack = None
    for p in available_addons:
        if p['uuid'] == pack_uuid and p['type'] == pack_type:
            pack = p
            break
            
    if not pack and action == 'enable':
        return {'success': False, 'error': 'El complemento especificado no está disponible'}
        
    version = pack['version'] if pack else [1, 0, 0]
    name = pack['name'] if pack else 'Pack'
    
    if pack_type == 'behavior':
        packs_file = os.path.join(world_path, 'world_behavior_packs.json')
        history_file = os.path.join(world_path, 'world_behavior_pack_history.json')
    else:
        packs_file = os.path.join(world_path, 'world_resource_packs.json')
        history_file = os.path.join(world_path, 'world_resource_pack_history.json')
        
    packs_data = []
    if os.path.isfile(packs_file):
        try:
            with open(packs_file, 'r') as f:
                packs_data = json.load(f)
                if not isinstance(packs_data, list):
                    packs_data = []
        except Exception:
            packs_data = []
            
    history_data = {"packs": []}
    if os.path.isfile(history_file):
        try:
            with open(history_file, 'r') as f:
                history_data = json.load(f)
                if not isinstance(history_data, dict) or "packs" not in history_data:
                    history_data = {"packs": []}
        except Exception:
            history_data = {"packs": []}
            
    modified = False
    
    if action == 'enable':
        exists = any(item.get('pack_id') == pack_uuid for item in packs_data)
        if not exists:
            packs_data.append({
                'pack_id': pack_uuid,
                'version': version
            })
            modified = True
            
        history_exists = any(item.get('uuid') == pack_uuid for item in history_data.get('packs', []))
        if not history_exists:
            history_data['packs'].append({
                'can_be_redownloaded': True,
                'name': name,
                'uuid': pack_uuid,
                'version': version
            })
            modified = True
            
    elif action == 'disable':
        original_len = len(packs_data)
        packs_data = [item for item in packs_data if item.get('pack_id') != pack_uuid]
        if len(packs_data) != original_len:
            modified = True
            
        history_packs = history_data.get('packs', [])
        original_hist_len = len(history_packs)
        history_packs = [item for item in history_packs if item.get('uuid') != pack_uuid]
        history_data['packs'] = history_packs
        if len(history_packs) != original_hist_len:
            modified = True
            
    if modified:
        try:
            with open(packs_file, 'w') as f:
                json.dump(packs_data, f, indent=2)
            with open(history_file, 'w') as f:
                json.dump(history_data, f, indent=2)
        except Exception as e:
            return {'success': False, 'error': f'Error al guardar archivos de configuración: {str(e)}'}
            
    message = f"Complemento {'activado' if action == 'enable' else 'desactivado'} correctamente para el mundo {world_folder}."
    return {'success': True, 'message': message}
