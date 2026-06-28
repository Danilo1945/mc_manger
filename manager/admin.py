from django.contrib import admin
from .models import ServerConfig, World, Backup, ServerUser

@admin.register(ServerConfig)
class ServerConfigAdmin(admin.ModelAdmin):
    list_display = ('server_name', 'gamemode', 'difficulty', 'max_players', 'updated_at')
    search_fields = ('server_name',)

@admin.register(World)
class WorldAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'size_bytes', 'created_at')
    list_filter = ('is_active',)

@admin.register(Backup)
class BackupAdmin(admin.ModelAdmin):
    list_display = ('filename', 'backup_type', 'size_bytes', 'created_at')
    list_filter = ('backup_type',)

@admin.register(ServerUser)
class ServerUserAdmin(admin.ModelAdmin):
    list_display = ('user', 'server_config', 'role')
    list_filter = ('role',)
