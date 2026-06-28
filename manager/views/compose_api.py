from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from ..services import compose_service
from ..models import ServerConfig


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def compose_preview(request):
    config, created = ServerConfig.objects.get_or_create(user=request.user)
    yaml_content = compose_service.generate_compose_yaml(config)
    return Response({'yaml': yaml_content})
