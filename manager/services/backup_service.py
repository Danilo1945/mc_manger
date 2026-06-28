import os
import zipfile
import shutil
import datetime
from pathlib import Path

DATA_DIR = '/data'
BACKUPS_DIR = '/backups'
WORLDS_DIR = os.path.join(DATA_DIR, 'worlds')


def _ensure_backups_dir():
    os.makedirs(BACKUPS_DIR, exist_ok=True)


def create_backup(backup_type='full'):
    _ensure_backups_dir()
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')

    if backup_type == 'full':
        filename = f'{timestamp}_completo.zip'
        filepath = os.path.join(BACKUPS_DIR, filename)

        if not os.path.isdir(DATA_DIR):
            return {'success': False, 'error': 'No hay datos del servidor para respaldar'}

        with zipfile.ZipFile(filepath, 'w', zipfile.ZIP_DEFLATED) as zf:
            for dirpath, _, filenames in os.walk(DATA_DIR):
                for fn in filenames:
                    abs_path = os.path.join(dirpath, fn)
                    arcname = os.path.relpath(abs_path, DATA_DIR)
                    zf.write(abs_path, arcname)

        worlds_included = _get_worlds_list()
        message = 'Backup completo creado'
    else:
        filename = f'{timestamp}_worlds.zip'
        filepath = os.path.join(BACKUPS_DIR, filename)

        if not os.path.isdir(WORLDS_DIR):
            return {'success': False, 'error': 'No hay mundos para respaldar'}

        with zipfile.ZipFile(filepath, 'w', zipfile.ZIP_DEFLATED) as zf:
            for dirpath, _, filenames in os.walk(WORLDS_DIR):
                for fn in filenames:
                    abs_path = os.path.join(dirpath, fn)
                    arcname = os.path.relpath(abs_path, WORLDS_DIR)
                    zf.write(abs_path, arcname)

        worlds_included = _get_worlds_list()
        message = 'Backup de mundos creado'

    size = os.path.getsize(filepath)

    return {
        'success': True,
        'message': message,
        'backup': {
            'filename': filename,
            'filepath': filepath,
            'backup_type': backup_type,
            'size_bytes': size,
            'worlds_included': ','.join(worlds_included) if worlds_included else '',
        },
    }


def list_backups():
    _ensure_backups_dir()
    backups = []
    for fn in sorted(os.listdir(BACKUPS_DIR), reverse=True):
        fp = os.path.join(BACKUPS_DIR, fn)
        if os.path.isfile(fp) and fn.endswith('.zip'):
            backup_type = 'worlds' if '_worlds_' in fn else 'full'
            backups.append({
                'filename': fn,
                'filepath': fp,
                'backup_type': backup_type,
                'size_bytes': os.path.getsize(fp),
                'created_at': datetime.datetime.fromtimestamp(
                    os.path.getctime(fp)
                ).isoformat(),
            })
    return backups


def restore_backup(filename):
    filepath = os.path.join(BACKUPS_DIR, filename)
    if not os.path.isfile(filepath):
        return {'success': False, 'error': 'El archivo de backup no existe'}

    backup_type = 'worlds' if '_worlds_' in filename else 'full'

    try:
        if backup_type == 'full':
            restore_path = DATA_DIR
        else:
            restore_path = WORLDS_DIR

        with zipfile.ZipFile(filepath, 'r') as zf:
            zf.extractall(restore_path)

        return {
            'success': True,
            'message': f'Backup "{filename}" restaurado correctamente',
        }
    except zipfile.BadZipFile:
        return {'success': False, 'error': 'El archivo de backup está corrupto'}
    except Exception as e:
        return {'success': False, 'error': str(e)}


def delete_backup(filename):
    filepath = os.path.join(BACKUPS_DIR, filename)
    if not os.path.isfile(filepath):
        return {'success': False, 'error': 'El archivo de backup no existe'}

    os.remove(filepath)
    return {'success': True, 'message': f'Backup "{filename}" eliminado'}


def _get_worlds_list():
    if not os.path.isdir(WORLDS_DIR):
        return []
    return sorted([
        d for d in os.listdir(WORLDS_DIR)
        if os.path.isdir(os.path.join(WORLDS_DIR, d))
    ])
