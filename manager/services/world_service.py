import os
import zipfile
import tempfile
import shutil
import json
from pathlib import Path

DATA_DIR = '/data'
WORLDS_DIR = os.path.join(DATA_DIR, 'worlds')


def scan_worlds():
    if not os.path.isdir(WORLDS_DIR):
        return []
    worlds = []
    for folder in sorted(os.listdir(WORLDS_DIR)):
        folder_path = os.path.join(WORLDS_DIR, folder)
        if os.path.isdir(folder_path):
            info = get_world_info(folder_path)
            worlds.append({
                'folder': folder,
                'path': folder_path,
                **info,
            })
    return worlds


def get_world_info(world_path):
    info = {
        'name': os.path.basename(world_path),
        'seed': '',
        'game_mode': '',
        'player_count': 0,
        'size_bytes': 0,
    }
    level_dat = os.path.join(world_path, 'level.dat')
    if os.path.isfile(level_dat):
        info['size_bytes'] = os.path.getsize(level_dat)
    size = 0
    for dirpath, _, filenames in os.walk(world_path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if not os.path.islink(fp):
                size += os.path.getsize(fp)
    info['size_bytes'] = size
    world_behavior_packs = os.path.join(world_path, 'world_behavior_packs.json')
    if os.path.isfile(world_behavior_packs):
        try:
            with open(world_behavior_packs) as f:
                data = json.load(f)
                if isinstance(data, list) and len(data) > 0:
                    pass
        except (json.JSONDecodeError, IOError):
            pass
    return info


def import_world(file_obj, user=None):
    result = {'success': False, 'error': '', 'world': None}

    os.makedirs(WORLDS_DIR, exist_ok=True)

    suffix = os.path.splitext(file_obj.name)[1].lower()
    if suffix not in ('.zip', '.mcworld', '.mctemplate', '.mcaddon'):
        result['error'] = 'Formato no soportado. Usa .zip, .mcworld, .mctemplate o .mcaddon'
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
            result['error'] = 'El archivo no es un zip válido'
            return result

        items = os.listdir(extract_to)
        world_folder = None
        
        # Check if the zip root itself contains level.dat (common in direct .mcworld uploads)
        if os.path.isfile(os.path.join(extract_to, 'level.dat')):
            world_folder = extract_to
        else:
            for item in items:
                item_path = os.path.join(extract_to, item)
                if os.path.isdir(item_path):
                    level_dat = os.path.join(item_path, 'level.dat')
                    if os.path.isfile(level_dat):
                        world_folder = item_path
                        break
                    has_worlds_sub = os.path.join(item_path, 'worlds')
                    if os.path.isdir(has_worlds_sub):
                        for w in os.listdir(has_worlds_sub):
                            w_path = os.path.join(has_worlds_sub, w)
                            if os.path.isdir(w_path) and os.path.isfile(os.path.join(w_path, 'level.dat')):
                                world_folder = w_path
                                break

        if world_folder is None:
            if items:
                first = os.path.join(extract_to, items[0])
                if os.path.isdir(first):
                    world_folder = first

        if world_folder is None:
            result['error'] = 'No se encontró un mundo válido en el archivo'
            return result

        world_name = os.path.basename(world_folder)
        if world_name == 'extracted':
            # Try to get world name from levelname.txt
            levelname_txt = os.path.join(world_folder, 'levelname.txt')
            if os.path.isfile(levelname_txt):
                try:
                    with open(levelname_txt, 'r', encoding='utf-8', errors='replace') as f:
                        name_from_file = f.read().strip()
                        if name_from_file:
                            world_name = name_from_file
                except Exception:
                    pass
            # Fallback to the uploaded file name
            if world_name == 'extracted':
                world_name = os.path.splitext(file_obj.name)[0]
                
        # Clean special characters from world_name
        world_name = "".join(c for c in world_name if c.isalnum() or c in (' ', '_', '-')).strip().replace(' ', '_')
        if not world_name:
            world_name = 'imported_world'

        dest_path = os.path.join(WORLDS_DIR, world_name)
        counter = 1
        while os.path.exists(dest_path):
            dest_path = os.path.join(WORLDS_DIR, f'{world_name}_{counter}')
            counter += 1

        shutil.copytree(world_folder, dest_path)

        info = get_world_info(dest_path)

        world_data = {
            'folder': os.path.basename(dest_path),
            'path': dest_path,
            'name': world_name,
            **info,
        }

        result['success'] = True
        result['message'] = f'Mundo "{world_name}" importado correctamente'
        result['world'] = world_data

    return result


def delete_world(folder_name):
    world_path = os.path.join(WORLDS_DIR, folder_name)
    if not os.path.isdir(world_path):
        return {'success': False, 'error': 'El mundo no existe'}

    shutil.rmtree(world_path)
    return {'success': True, 'message': f'Mundo "{folder_name}" eliminado'}


def set_active_world(folder_name):
    world_path = os.path.join(WORLDS_DIR, folder_name)
    if not os.path.isdir(world_path):
        return {'success': False, 'error': 'El mundo no existe'}

    level_dat = os.path.join(world_path, 'level.dat')
    if not os.path.isfile(level_dat):
        return {'success': False, 'error': 'El mundo no contiene level.dat'}

    return {
        'success': True,
        'message': f'Mundo "{folder_name}" seleccionado como activo',
        'level_name': folder_name,
    }
