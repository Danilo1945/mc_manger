from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from ..services import world_service
from ..models import ServerConfig


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def world_list(request):
    config, created = ServerConfig.objects.get_or_create(user=request.user)
    active_level = config.level_name
    worlds = world_service.scan_worlds()
    for w in worlds:
        w['is_active'] = (w['folder'] == active_level)
    return Response(worlds)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def world_upload(request):
    if 'file' not in request.FILES:
        return Response({'success': False, 'error': 'No se envió ningún archivo'}, status=400)

    file_obj = request.FILES['file']
    result = world_service.import_world(file_obj, user=request.user)

    if result['success']:
        return Response(result)
    return Response(result, status=400)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def world_activate(request, folder):
    result = world_service.set_active_world(folder)
    if result['success']:
        config, created = ServerConfig.objects.get_or_create(user=request.user)
        config.level_name = result['level_name']
        config.save()

        # Recreate container with the new LEVEL_NAME if it's currently running
        from ..services import docker_service
        client = docker_service.get_client()
        if client:
            container = docker_service.get_container(client)
            if container and container.status == 'running':
                docker_service.restart_server(config)
                result['message'] += ' y el servidor se está reiniciando para cargarlo.'
    return Response(result, status=200 if result['success'] else 400)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def world_delete(request, folder):
    result = world_service.delete_world(folder)
    return Response(result, status=200 if result['success'] else 400)
