from django.db import models
from django.conf import settings


class ServerConfig(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='server_config', null=True, blank=True
    )

    eula = models.BooleanField(default=True)
    version = models.CharField(max_length=50, default='LATEST')
    tz = models.CharField(max_length=50, blank=True, default='')
    enable_ssh = models.BooleanField(default=False)
    enable_bds_v6bind_fix = models.BooleanField(default=False)
    mc_pack = models.CharField(max_length=500, blank=True, default='')
    uid = models.IntegerField(null=True, blank=True)
    gid = models.IntegerField(null=True, blank=True)
    ops = models.TextField(blank=True, default='')
    members = models.TextField(blank=True, default='')
    visitors = models.TextField(blank=True, default='')
    allow_list_users = models.TextField(blank=True, default='')
    stop_server_announce_delay = models.IntegerField(default=0)

    server_name = models.CharField(max_length=100, default='Dedicated Server')
    gamemode = models.CharField(max_length=20, default='survival')
    force_gamemode = models.BooleanField(default=False)
    difficulty = models.CharField(max_length=20, default='easy')
    allow_cheats = models.BooleanField(default=False)
    max_players = models.IntegerField(default=10)
    online_mode = models.BooleanField(default=True)
    view_distance = models.IntegerField(default=32)
    tick_distance = models.IntegerField(default=4)
    player_idle_timeout = models.IntegerField(default=30)
    max_threads = models.IntegerField(default=8)
    level_name = models.CharField(max_length=100, default='Bedrock level')
    level_seed = models.CharField(max_length=255, blank=True, default='')
    level_type = models.CharField(max_length=50, default='default')
    default_player_permission_level = models.CharField(max_length=20, default='member')
    texturepack_required = models.BooleanField(default=False)
    server_port = models.IntegerField(default=19132)
    server_port_v6 = models.IntegerField(default=19133)
    enable_lan_visibility = models.BooleanField(default=True)

    server_authoritative_movement = models.CharField(max_length=50, default='server-auth')
    correct_player_movement = models.BooleanField(default=False)
    player_movement_score_threshold = models.IntegerField(default=20)
    player_movement_distance_threshold = models.FloatField(default=0.5)
    player_movement_duration_threshold_in_ms = models.IntegerField(default=500)
    chat_restriction = models.CharField(max_length=20, default='None')
    disable_player_interaction = models.BooleanField(default=False)
    server_authoritative_block_breaking = models.BooleanField(default=False)

    content_log_file_enabled = models.BooleanField(default=False)
    content_log_console_output_enabled = models.BooleanField(default=False)
    content_log_level = models.CharField(max_length=20, default='info')
    compression_threshold = models.IntegerField(default=1)
    compression_algorithm = models.CharField(max_length=20, default='zlib')
    disable_custom_skins = models.BooleanField(default=False)
    block_network_ids_are_hashes = models.BooleanField(default=True)
    client_side_chunk_generation_enabled = models.BooleanField(default=True)

    script_watchdog_enable = models.BooleanField(default=True)
    script_watchdog_hang_threshold = models.IntegerField(default=10000)
    script_watchdog_spike_threshold = models.IntegerField(default=100)
    script_watchdog_slow_threshold = models.IntegerField(default=10)
    script_watchdog_memory_warning = models.IntegerField(default=100)
    script_watchdog_memory_limit = models.IntegerField(default=250)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Configuración del servidor'
        verbose_name_plural = 'Configuraciones del servidor'

    def __str__(self):
        return f'Config: {self.server_name}'


class World(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='worlds', null=True, blank=True
    )
    name = models.CharField(max_length=255)
    folder = models.CharField(max_length=255)
    path = models.CharField(max_length=500)
    is_active = models.BooleanField(default=False)
    seed = models.CharField(max_length=100, blank=True)
    game_mode = models.CharField(max_length=50, blank=True)
    player_count = models.IntegerField(default=0)
    size_bytes = models.BigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Mundo'
        verbose_name_plural = 'Mundos'

    def __str__(self):
        return self.name


class Backup(models.Model):
    TYPE_CHOICES = [
        ('full', 'Completo (data + config)'),
        ('worlds', 'Solo mundos'),
    ]
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='backups', null=True, blank=True
    )
    filename = models.CharField(max_length=255)
    filepath = models.CharField(max_length=500)
    backup_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    size_bytes = models.BigIntegerField(default=0)
    worlds_included = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Backup'
        verbose_name_plural = 'Backups'
        ordering = ['-created_at']

    def __str__(self):
        return self.filename


class ServerUser(models.Model):
    ROLE_CHOICES = [
        ('owner', 'Owner'),
        ('co_owner', 'Co-owner'),
        ('viewer', 'Viewer'),
    ]
    server_config = models.ForeignKey(
        ServerConfig, on_delete=models.CASCADE, related_name='shared_users'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='servers_shared'
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='viewer')
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='invitations_sent'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Usuario del servidor'
        verbose_name_plural = 'Usuarios del servidor'
        unique_together = ('server_config', 'user')

    def __str__(self):
        return f'{self.user.username} - {self.role}'
