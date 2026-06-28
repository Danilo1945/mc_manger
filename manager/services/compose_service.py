import yaml


def generate_compose_yaml(config):
    compose = {
        'version': '3.8',
        'services': {
            'mc-server': {
                'image': 'itzg/minecraft-bedrock-server',
                'container_name': 'mc-bedrock-server',
                'restart': 'unless-stopped',
                'ports': [
                    f'{config.server_port}:19132/udp',
                ],
                'volumes': [
                    'mc-data:/data',
                ],
                'environment': _build_env_list(config),
                'stdin_open': True,
                'tty': True,
            }
        },
        'volumes': {
            'mc-data': {},
        },
    }
    return yaml.dump(compose, default_flow_style=False, allow_unicode=True)


def _build_env_list(config):
    mapping = {
        'EULA': lambda: 'TRUE' if config.eula else 'FALSE',
        'VERSION': lambda: config.version or 'LATEST',
        'SERVER_NAME': lambda: config.server_name,
        'GAMEMODE': lambda: config.gamemode,
        'DIFFICULTY': lambda: config.difficulty,
        'ALLOW_CHEATS': lambda: 'true' if config.allow_cheats else 'false',
        'MAX_PLAYERS': lambda: str(config.max_players),
        'ONLINE_MODE': lambda: 'true' if config.online_mode else 'false',
        'VIEW_DISTANCE': lambda: str(config.view_distance),
        'LEVEL_NAME': lambda: config.level_name,
        'SERVER_PORT': lambda: str(config.server_port),
        'SERVER_PORT_V6': lambda: str(config.server_port_v6),
    }

    env_list = []
    for key, func in mapping.items():
        env_list.append(f'{key}={func()}')

    if config.tz:
        env_list.append(f'TZ={config.tz}')
    if config.level_seed:
        env_list.append(f'LEVEL_SEED={config.level_seed}')
    if config.enable_ssh:
        env_list.append('ENABLE_SSH=true')
    if config.enable_bds_v6bind_fix:
        env_list.append('ENABLE_BDS_V6BIND_FIX=true')

    extra_fields = [
        ('force_gamemode', 'FORCE_GAMEMODE'),
        ('tick_distance', 'TICK_DISTANCE'),
        ('player_idle_timeout', 'PLAYER_IDLE_TIMEOUT'),
        ('max_threads', 'MAX_THREADS'),
        ('level_type', 'LEVEL_TYPE'),
        ('texturepack_required', 'TEXTUREPACK_REQUIRED'),
        ('enable_lan_visibility', 'ENABLE_LAN_VISIBILITY'),
        ('default_player_permission_level', 'DEFAULT_PLAYER_PERMISSION_LEVEL'),
        ('server_authoritative_movement', 'SERVER_AUTHORITATIVE_MOVEMENT'),
        ('correct_player_movement', 'CORRECT_PLAYER_MOVEMENT'),
        ('chat_restriction', 'CHAT_RESTRICTION'),
        ('disable_player_interaction', 'DISABLE_PLAYER_INTERACTION'),
        ('compression_algorithm', 'COMPRESSION_ALGORITHM'),
        ('content_log_level', 'CONTENT_LOG_LEVEL'),
    ]

    for field, env_var in extra_fields:
        val = getattr(config, field, None)
        if val is not None:
            if isinstance(val, bool):
                bool_str = 'true' if val else 'false'
                env_list.append(f'{env_var}={bool_str}')
            else:
                env_list.append(f'{env_var}={val}')

    if config.ops:
        env_list.append(f'OPS={config.ops}')
    if config.members:
        env_list.append(f'MEMBERS={config.members}')
    if config.visitors:
        env_list.append(f'VISITORS={config.visitors}')
    if config.allow_list_users:
        env_list.append(f'ALLOW_LIST_USERS={config.allow_list_users}')

    return env_list
