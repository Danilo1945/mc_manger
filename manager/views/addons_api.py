from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from ..services import addon_service, world_service, docker_service
from ..models import ServerConfig


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def addon_list(request):
    config, created = ServerConfig.objects.get_or_create(user=request.user)
    active_world_folder = config.level_name
    
    # Get the target world to query installed packs for
    target_world = request.GET.get('world', active_world_folder)
    
    worlds = world_service.scan_worlds()
    addons = addon_service.scan_addons(target_world)
    
    # Find active packs in the target world
    installed = addon_service.get_installed_packs(target_world)
    installed_behaviors = installed.get('behavior', [])
    installed_resources = installed.get('resource', [])
    
    for addon in addons:
        if addon['type'] == 'behavior':
            addon['is_installed'] = (addon['uuid'] in installed_behaviors)
        else:
            addon['is_installed'] = (addon['uuid'] in installed_resources)
            
    # Include which world is currently active in the server properties/config
    for w in worlds:
        w['is_active'] = (w['folder'] == active_world_folder)
        
    return Response({
        'addons': addons,
        'worlds': worlds,
        'target_world': target_world,
        'active_world': active_world_folder
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def addon_upload(request):
    if 'file' not in request.FILES:
        return Response({'success': False, 'error': 'No se envió ningún archivo'}, status=status.HTTP_400_BAD_REQUEST)
        
    file_obj = request.FILES['file']
    result = addon_service.import_addon(file_obj)
    
    if result['success']:
        return Response(result, status=status.HTTP_200_OK)
    return Response(result, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def addon_toggle(request):
    world = request.data.get('world', '')
    pack_uuid = request.data.get('pack_uuid', '')
    pack_type = request.data.get('pack_type', '')
    action = request.data.get('action', '')
    
    if not all([world, pack_uuid, pack_type, action]):
        return Response({
            'success': False, 
            'error': 'Faltan parámetros: world, pack_uuid, pack_type y action son obligatorios'
        }, status=status.HTTP_400_BAD_REQUEST)
        
    if action not in ('enable', 'disable'):
        return Response({'success': False, 'error': 'Acción no válida. Usa enable o disable'}, status=status.HTTP_400_BAD_REQUEST)
        
    result = addon_service.toggle_addon(world, pack_uuid, pack_type, action)
    
    if result['success']:
        config, created = ServerConfig.objects.get_or_create(user=request.user)
        # If toggling on the currently active world, restart the server to apply changes immediately
        if world == config.level_name:
            client = docker_service.get_client()
            if client:
                container = docker_service.get_container(client)
                if container and container.status == 'running':
                    docker_service.restart_server(config)
                    result['message'] += ' El servidor se está reiniciando para aplicar los cambios.'
                    
        return Response(result, status=status.HTTP_200_OK)
        
    return Response(result, status=status.HTTP_400_BAD_REQUEST)
