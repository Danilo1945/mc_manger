from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from ..services import docker_service
from ..models import ServerConfig


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def server_status(request):
    status = docker_service.get_status()
    if status.get('status') == 'running':
        status['stats'] = docker_service.get_stats()
    return Response(status)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def server_start(request):
    config, created = ServerConfig.objects.get_or_create(user=request.user)
    result = docker_service.start_server(config)
    return Response(result, status=200 if result.get('success') else 400)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def server_stop(request):
    result = docker_service.stop_server()
    return Response(result, status=200 if result.get('success') else 400)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def server_restart(request):
    config, created = ServerConfig.objects.get_or_create(user=request.user)
    result = docker_service.restart_server(config)
    return Response(result, status=200 if result.get('success') else 400)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def server_command(request):
    command = request.data.get('command', '')
    if not command:
        return Response({'success': False, 'error': 'Comando vacío'}, status=400)
    result = docker_service.send_command(command)
    return Response(result, status=200 if result.get('success') else 400)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def server_logs(request):
    tail = request.GET.get('tail', 50)
    try:
        tail = int(tail)
    except ValueError:
        tail = 50
    logs = docker_service.get_logs(tail=tail)
    return Response(logs)
