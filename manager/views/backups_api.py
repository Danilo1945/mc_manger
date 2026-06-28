from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from ..services import backup_service, docker_service
from ..models import Backup, ServerConfig


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def backup_list(request):
    backups = backup_service.list_backups()
    return Response(backups)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def backup_create(request):
    backup_type = request.data.get('type', 'full')
    if backup_type not in ('full', 'worlds'):
        return Response({'success': False, 'error': 'Tipo inválido. Use full o worlds'}, status=400)

    result = backup_service.create_backup(backup_type)
    if result['success']:
        Backup.objects.create(
            user=request.user,
            filename=result['backup']['filename'],
            filepath=result['backup']['filepath'],
            backup_type=result['backup']['backup_type'],
            size_bytes=result['backup']['size_bytes'],
            worlds_included=result['backup']['worlds_included'],
        )
    return Response(result, status=200 if result['success'] else 400)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def backup_restore(request, filename):
    stop_result = docker_service.stop_server()

    result = backup_service.restore_backup(filename)
    if result['success']:
        docker_service.start_server(
            ServerConfig.objects.filter(user=request.user).first()
        )
    return Response(result, status=200 if result['success'] else 400)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def backup_delete(request, filename):
    result = backup_service.delete_backup(filename)
    if result['success']:
        Backup.objects.filter(filename=filename).delete()
    return Response(result, status=200 if result['success'] else 400)
