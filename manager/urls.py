from django.urls import path
from .views import dashboard, config_api, server_api, worlds_api, backups_api, compose_api, files_api, addons_api, store_api

urlpatterns = [
    path('', dashboard.dashboard, name='dashboard'),
    path('dashboard/', dashboard.dashboard, name='dashboard'),

    path('api/config/', config_api.config_detail, name='api-config'),
    path('api/compose/', compose_api.compose_preview, name='api-compose'),

    path('api/server/status/', server_api.server_status, name='api-server-status'),
    path('api/server/start/', server_api.server_start, name='api-server-start'),
    path('api/server/stop/', server_api.server_stop, name='api-server-stop'),
    path('api/server/restart/', server_api.server_restart, name='api-server-restart'),
    path('api/server/command/', server_api.server_command, name='api-server-command'),
    path('api/server/logs/', server_api.server_logs, name='api-server-logs'),

    path('api/worlds/', worlds_api.world_list, name='api-worlds-list'),
    path('api/worlds/upload/', worlds_api.world_upload, name='api-worlds-upload'),
    path('api/worlds/<str:folder>/activate/', worlds_api.world_activate, name='api-worlds-activate'),
    path('api/worlds/<str:folder>/delete/', worlds_api.world_delete, name='api-worlds-delete'),

    path('api/backups/', backups_api.backup_list, name='api-backups-list'),
    path('api/backups/create/', backups_api.backup_create, name='api-backups-create'),
    path('api/backups/<str:filename>/restore/', backups_api.backup_restore, name='api-backups-restore'),
    path('api/backups/<str:filename>/delete/', backups_api.backup_delete, name='api-backups-delete'),

    path('api/files/', files_api.files_list, name='api-files-list'),
    path('api/files/create-folder/', files_api.create_folder, name='api-files-create-folder'),
    path('api/files/upload/', files_api.file_upload, name='api-files-upload'),
    path('api/files/download/', files_api.file_download, name='api-files-download'),
    path('api/files/delete/', files_api.file_delete, name='api-files-delete'),
    path('api/files/content/', files_api.file_content, name='api-files-content'),

    path('api/addons/', addons_api.addon_list, name='api-addons-list'),
    path('api/addons/upload/', addons_api.addon_upload, name='api-addons-upload'),
    path('api/addons/toggle/', addons_api.addon_toggle, name='api-addons-toggle'),

    path('api/store/', store_api.store_catalog, name='api-store-catalog'),
    path('api/store/install/', store_api.store_install, name='api-store-install'),
]
