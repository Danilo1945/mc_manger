from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from ..services import store_service


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def store_catalog(request):
    catalog = store_service.get_store_catalog()
    return Response(catalog, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def store_install(request):
    item_id = request.data.get('item_id', '')
    if not item_id:
        return Response({'success': False, 'error': 'El parámetro item_id es obligatorio'}, status=status.HTTP_400_BAD_REQUEST)
        
    result = store_service.install_store_item(item_id)
    
    if result.get('success'):
        return Response(result, status=status.HTTP_200_OK)
    return Response(result, status=status.HTTP_400_BAD_REQUEST)
