import docker
import time
import os
import socket
from django.conf import settings

MC_IMAGE = 'itzg/minecraft-bedrock-server'
CONTAINER_NAME = 'mc-bedrock-server'
DATA_DIR = '/data'

def get_manager_volume_name():
    try:
        client = docker.from_env()
        hostname = socket.gethostname()
        self_container = client.containers.get(hostname)
        for mount in self_container.attrs.get('Mounts', []):
            if mount.get('Destination') == '/data':
                if mount.get('Type') == 'bind':
                    return mount.get('Source')
                return mount.get('Name') or mount.get('Source') or 'minecraft-bedrock-manager_mc-data'
    except Exception:
        pass
    
    # Fallback for local dev environment outside container on Danilo's machine
    local_data_path = '/home/danilo/Documentos/pruebas/minecraft-bedrock-manager/data'
    if os.path.isdir(local_data_path):
        return local_data_path
    return 'minecraft-bedrock-manager_mc-data'
BACKUPS_DIR = getattr(settings, 'BACKUPS_DIR', '/backups')


def get_client():
    try:
        return docker.from_env()
    except docker.errors.DockerException as e:
        return None


def container_exists(client=None):
    if client is None:
        client = get_client()
    if client is None:
        return False
    try:
        client.containers.get(CONTAINER_NAME)
        return True
    except docker.errors.NotFound:
        return False


def get_container(client=None):
    if client is None:
        client = get_client()
    if client is None:
        return None
    try:
        return client.containers.get(CONTAINER_NAME)
    except docker.errors.NotFound:
        return None


def get_status():
    client = get_client()
    if client is None:
        return {'status': 'error', 'message': 'No se pudo conectar con Docker'}

    try:
        container = client.containers.get(CONTAINER_NAME)
        return {
            'status': container.status,
            'message': {
                'running': 'El servidor está en ejecución',
                'exited': 'El servidor está detenido',
                'paused': 'El servidor está en pausa',
                'restarting': 'El servidor se está reiniciando',
            }.get(container.status, container.status),
            'container_id': container.short_id[:12],
        }
    except docker.errors.NotFound:
        return {
            'status': 'stopped',
            'message': 'El servidor no está creado',
        }


def start_server(config):
    client = get_client()
    if client is None:
        return {'success': False, 'error': 'No se pudo conectar con Docker'}

    if container_exists(client):
        try:
            container = get_container(client)
            if container:
                container.remove(force=True)
        except Exception as e:
            return {'success': False, 'error': f'No se pudo remover el contenedor existente: {str(e)}'}

    env_vars = _build_env_vars(config)

    volume_name = get_manager_volume_name()

    try:
        container = client.containers.run(
            image=MC_IMAGE,
            name=CONTAINER_NAME,
            environment=env_vars,
            ports={'19132/udp': config.server_port},
            volumes={
                volume_name: {'bind': '/data', 'mode': 'rw'},
            },
            stdin_open=True,
            tty=True,
            detach=True,
            restart_policy={'Name': 'unless-stopped'},
        )
        return {'success': True, 'message': 'Servidor creado e iniciado', 'container_id': container.short_id[:12]}
    except docker.errors.APIError as e:
        return {'success': False, 'error': str(e)}


def stop_server():
    client = get_client()
    if client is None:
        return {'success': False, 'error': 'No se pudo conectar con Docker'}

    container = get_container(client)
    if container is None:
        return {'success': False, 'error': 'El servidor no existe'}

    try:
        container.stop(timeout=15)
        container.remove(force=True)
        return {'success': True, 'message': 'Servidor detenido'}
    except docker.errors.APIError as e:
        return {'success': False, 'error': str(e)}


def restart_server(config):
    stop_res = stop_server()
    if not stop_res.get('success') and stop_res.get('error') != 'El servidor no existe':
        return stop_res
    return start_server(config)


def send_command(command_text):
    client = get_client()
    if client is None:
        return {'success': False, 'error': 'No se pudo conectar con Docker'}

    container = get_container(client)
    if container is None or container.status != 'running':
        return {'success': False, 'error': 'El servidor no está en ejecución'}

    try:
        exit_code, output = container.exec_run(
            ['send-command'] + command_text.split(),
            demux=True
        )
        stdout, stderr = output
        return {
            'success': exit_code == 0,
            'output': (stdout or '').decode() if stdout else '',
            'error': (stderr or '').decode() if stderr else '',
        }
    except docker.errors.APIError as e:
        return {'success': False, 'error': str(e)}


def get_logs(tail=100):
    client = get_client()
    if client is None:
        return []

    container = get_container(client)
    if container is None:
        return []

    try:
        logs = container.logs(tail=tail, timestamps=True)
        lines = logs.decode().split('\n') if logs else []
        result = []
        for line in lines:
            if line.strip():
                parts = line.split(' ', 1)
                timestamp = parts[0] if len(parts) > 1 else ''
                content = parts[1] if len(parts) > 1 else parts[0]
                level = 'INFO'
                if '[ERROR]' in content or 'ERROR' in content:
                    level = 'ERROR'
                elif '[WARN]' in content or 'WARN' in content:
                    level = 'WARN'
                elif 'joined' in content or 'left' in content:
                    level = 'PLAYER'
                result.append({
                    'timestamp': timestamp,
                    'content': content.strip(),
                    'level': level,
                })
        return result
    except docker.errors.APIError:
        return []


def remove_container():
    client = get_client()
    if client is None:
        return {'success': False, 'error': 'No se pudo conectar con Docker'}

    container = get_container(client)
    if container is None:
        return {'success': True, 'message': 'No hay contenedor que eliminar'}

    try:
        container.remove(force=True)
        return {'success': True, 'message': 'Contenedor eliminado'}
    except docker.errors.APIError as e:
        return {'success': False, 'error': str(e)}


def get_stats():
    client = get_client()
    if client is None:
        return {'cpu_pct': 0.0, 'ram_used': 0, 'ram_limit': 0, 'ram_pct': 0.0}

    container = get_container(client)
    if container is None or container.status != 'running':
        return {
            'cpu_pct': 0.0,
            'ram_used': 0,
            'ram_limit': 0,
            'ram_pct': 0.0,
        }

    try:
        stats = container.stats(stream=False)
        
        cpu_stats = stats.get('cpu_stats', {})
        precpu_stats = stats.get('precpu_stats', {})

        cpu_usage = cpu_stats.get('cpu_usage', {})
        precpu_usage = precpu_stats.get('cpu_usage', {})

        cpu_delta = cpu_usage.get('total_usage', 0) - precpu_usage.get('total_usage', 0)
        system_delta = cpu_stats.get('system_cpu_usage', 0) - precpu_stats.get('system_cpu_usage', 0)

        online_cpus = cpu_stats.get('online_cpus', len(cpu_usage.get('percpu_usage', []))) or 1

        cpu_pct = 0.0
        if system_delta > 0 and cpu_delta > 0:
            cpu_pct = (cpu_delta / system_delta) * online_cpus * 100.0
            cpu_pct = round(cpu_pct, 2)

        memory_stats = stats.get('memory_stats', {})
        ram_used = memory_stats.get('usage', 0)
        ram_limit = memory_stats.get('limit', 1)
        stats_details = memory_stats.get('stats', {})
        cache = stats_details.get('cache', 0)
        if cache:
            ram_used -= cache

        ram_pct = round((ram_used / ram_limit) * 100.0, 2) if ram_limit > 0 else 0.0

        return {
            'cpu_pct': cpu_pct,
            'ram_used': ram_used,
            'ram_limit': ram_limit,
            'ram_pct': ram_pct,
        }
    except Exception:
        return {
            'cpu_pct': 0.0,
            'ram_used': 0,
            'ram_limit': 0,
            'ram_pct': 0.0,
        }


def _build_env_vars(config):
    mapping = {
        'eula': ('EULA', lambda v: 'TRUE' if v else 'FALSE'),
        'version': ('VERSION', lambda v: v or 'LATEST'),
        'tz': ('TZ', lambda v: v),
        'enable_ssh': ('ENABLE_SSH', lambda v: 'true' if v else 'false'),
        'enable_bds_v6bind_fix': ('ENABLE_BDS_V6BIND_FIX', lambda v: 'true' if v else 'false'),
        'mc_pack': ('MC_PACK', lambda v: v),
        'uid': ('UID', lambda v: str(v) if v else None),
        'gid': ('GID', lambda v: str(v) if v else None),
        'ops': ('OPS', lambda v: v),
        'members': ('MEMBERS', lambda v: v),
        'visitors': ('VISITORS', lambda v: v),
        'allow_list_users': ('ALLOW_LIST_USERS', lambda v: v),
        'stop_server_announce_delay': ('STOP_SERVER_ANNOUNCE_DELAY', lambda v: str(v) if v else None),
        'server_name': ('SERVER_NAME', lambda v: v),
        'gamemode': ('GAMEMODE', lambda v: v),
        'force_gamemode': ('FORCE_GAMEMODE', lambda v: 'true' if v else 'false'),
        'difficulty': ('DIFFICULTY', lambda v: v),
        'allow_cheats': ('ALLOW_CHEATS', lambda v: 'true' if v else 'false'),
        'max_players': ('MAX_PLAYERS', lambda v: str(v)),
        'online_mode': ('ONLINE_MODE', lambda v: 'true' if v else 'false'),
        'view_distance': ('VIEW_DISTANCE', lambda v: str(v)),
        'tick_distance': ('TICK_DISTANCE', lambda v: str(v)),
        'player_idle_timeout': ('PLAYER_IDLE_TIMEOUT', lambda v: str(v)),
        'max_threads': ('MAX_THREADS', lambda v: str(v)),
        'level_name': ('LEVEL_NAME', lambda v: v),
        'level_seed': ('LEVEL_SEED', lambda v: v),
        'level_type': ('LEVEL_TYPE', lambda v: v),
        'default_player_permission_level': ('DEFAULT_PLAYER_PERMISSION_LEVEL', lambda v: v),
        'texturepack_required': ('TEXTUREPACK_REQUIRED', lambda v: 'true' if v else 'false'),
        'server_port': ('SERVER_PORT', lambda v: str(v)),
        'server_port_v6': ('SERVER_PORT_V6', lambda v: str(v)),
        'enable_lan_visibility': ('ENABLE_LAN_VISIBILITY', lambda v: 'true' if v else 'false'),
        'server_authoritative_movement': ('SERVER_AUTHORITATIVE_MOVEMENT', lambda v: v),
        'correct_player_movement': ('CORRECT_PLAYER_MOVEMENT', lambda v: 'true' if v else 'false'),
        'player_movement_score_threshold': ('PLAYER_MOVEMENT_SCORE_THRESHOLD', lambda v: str(v)),
        'player_movement_distance_threshold': ('PLAYER_MOVEMENT_DISTANCE_THRESHOLD', lambda v: str(v)),
        'player_movement_duration_threshold_in_ms': ('PLAYER_MOVEMENT_DURATION_THRESHOLD_IN_MS', lambda v: str(v)),
        'chat_restriction': ('CHAT_RESTRICTION', lambda v: v),
        'disable_player_interaction': ('DISABLE_PLAYER_INTERACTION', lambda v: 'true' if v else 'false'),
        'server_authoritative_block_breaking': ('SERVER_AUTHORITATIVE_BLOCK_BREAKING', lambda v: 'true' if v else 'false'),
        'content_log_file_enabled': ('CONTENT_LOG_FILE_ENABLED', lambda v: 'true' if v else 'false'),
        'content_log_console_output_enabled': ('CONTENT_LOG_CONSOLE_OUTPUT_ENABLED', lambda v: 'true' if v else 'false'),
        'content_log_level': ('CONTENT_LOG_LEVEL', lambda v: v),
        'compression_threshold': ('COMPRESSION_THRESHOLD', lambda v: str(v)),
        'compression_algorithm': ('COMPRESSION_ALGORITHM', lambda v: v),
        'disable_custom_skins': ('DISABLE_CUSTOM_SKINS', lambda v: 'true' if v else 'false'),
        'block_network_ids_are_hashes': ('BLOCK_NETWORK_IDS_ARE_HASHES', lambda v: 'true' if v else 'false'),
        'client_side_chunk_generation_enabled': ('CLIENT_SIDE_CHUNK_GENERATION_ENABLED', lambda v: 'true' if v else 'false'),
    }

    env = {}
    for field, (env_var, transform) in mapping.items():
        value = getattr(config, field, None)
        transformed = transform(value)
        # Prevent empty lists or users from being mapped as empty strings
        if field in ('ops', 'members', 'visitors', 'allow_list_users'):
            if transformed and str(transformed).strip():
                env[env_var] = str(transformed).strip()
        elif transformed is not None:
            env[env_var] = transformed

    # Explicitly manage ALLOW_LIST to prevent client connection errors
    if config.allow_list_users and config.allow_list_users.strip():
        env['ALLOW_LIST'] = 'true'
    else:
        env['ALLOW_LIST'] = 'false'
        env.pop('ALLOW_LIST_USERS', None)

    return env
