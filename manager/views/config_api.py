from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from ..models import ServerConfig
from ..serializers import ServerConfigSerializer


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def config_detail(request):
    config, created = ServerConfig.objects.get_or_create(user=request.user)

    if request.method == 'GET':
        serializer = ServerConfigSerializer(config)
        return Response(serializer.data)

    elif request.method == 'PUT':
        serializer = ServerConfigSerializer(config, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)
