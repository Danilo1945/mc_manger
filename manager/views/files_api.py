import os
import shutil
import mimetypes
from django.http import FileResponse, Http404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

DATA_DIR = os.path.abspath('/data')

def safe_join(base, relative_path):
    """
    Join paths and verify that the result is strictly inside the base path.
    """
    if not relative_path:
        return base
    # Normalize path separators
    relative_path = relative_path.lstrip('/')
    joined = os.path.join(base, relative_path)
    normalized = os.path.abspath(joined)
    
    # Check traversal
    if not normalized.startswith(base):
        raise PermissionError("Acceso no autorizado fuera del directorio de datos")
    return normalized

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def files_list(request):
    rel_path = request.GET.get('path', '')
    try:
        abs_path = safe_join(DATA_DIR, rel_path)
    except PermissionError as e:
        return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        
    if not os.path.exists(abs_path):
        # Let's ensure DATA_DIR exists
        os.makedirs(DATA_DIR, exist_ok=True)
        if not rel_path:
            abs_path = DATA_DIR
        else:
            return Response({'error': 'La ruta especificada no existe'}, status=status.HTTP_404_NOT_FOUND)
            
    if not os.path.isdir(abs_path):
        return Response({'error': 'La ruta especificada no es una carpeta'}, status=status.HTTP_400_BAD_REQUEST)
        
    items = []
    try:
        for entry in os.scandir(abs_path):
            stat = entry.stat()
            items.append({
                'name': entry.name,
                'is_dir': entry.is_dir(),
                'size': stat.st_size if entry.is_file() else 0,
                'modified': stat.st_mtime,
            })
    except Exception as e:
        return Response({'error': f'Error al leer directorio: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    # Sort: folders first, then files, both alphabetically
    items.sort(key=lambda x: (not x['is_dir'], x['name'].lower()))
    
    return Response({
        'current_path': rel_path.strip('/'),
        'items': items
    })

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_folder(request):
    rel_path = request.data.get('path', '')
    folder_name = request.data.get('name', '').strip()
    
    if not folder_name:
        return Response({'error': 'Nombre de carpeta no especificado'}, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        parent_dir = safe_join(DATA_DIR, rel_path)
        new_dir = safe_join(parent_dir, folder_name)
    except PermissionError as e:
        return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        
    if os.path.exists(new_dir):
        return Response({'error': 'La carpeta ya existe'}, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        os.makedirs(new_dir, exist_ok=True)
        return Response({'success': True, 'message': 'Carpeta creada correctamente'})
    except Exception as e:
        return Response({'error': f'No se pudo crear la carpeta: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def file_upload(request):
    rel_path = request.data.get('path', '')
    uploaded_file = request.FILES.get('file')
    
    if not uploaded_file:
        return Response({'error': 'No se recibió ningún archivo'}, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        dest_dir = safe_join(DATA_DIR, rel_path)
        dest_file = safe_join(dest_dir, uploaded_file.name)
    except PermissionError as e:
        return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        
    try:
        os.makedirs(dest_dir, exist_ok=True)
        with open(dest_file, 'wb') as f:
            for chunk in uploaded_file.chunks():
                f.write(chunk)
        return Response({'success': True, 'message': 'Archivo subido correctamente'})
    except Exception as e:
        return Response({'error': f'Error al guardar archivo: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def file_download(request):
    rel_path = request.GET.get('path', '')
    if not rel_path:
        return Response({'error': 'Ruta de archivo no especificada'}, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        abs_path = safe_join(DATA_DIR, rel_path)
    except PermissionError as e:
        return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        
    if not os.path.exists(abs_path) or os.path.isdir(abs_path):
        raise Http404("El archivo no existe")
        
    # Guess mimetype
    content_type, _ = mimetypes.guess_type(abs_path)
    if not content_type:
        content_type = 'application/octet-stream'
        
    response = FileResponse(open(abs_path, 'rb'), content_type=content_type)
    response['Content-Disposition'] = f'attachment; filename="{os.path.basename(abs_path)}"'
    return response

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def file_delete(request):
    rel_path = request.GET.get('path', '')
    if not rel_path:
        return Response({'error': 'Ruta no especificada'}, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        abs_path = safe_join(DATA_DIR, rel_path)
    except PermissionError as e:
        return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        
    if not os.path.exists(abs_path):
        return Response({'error': 'El elemento no existe'}, status=status.HTTP_404_NOT_FOUND)
        
    try:
        if os.path.isdir(abs_path):
            shutil.rmtree(abs_path)
        else:
            os.remove(abs_path)
        return Response({'success': True, 'message': 'Eliminado correctamente'})
    except Exception as e:
        return Response({'error': f'Error al eliminar: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def file_content(request):
    rel_path = request.GET.get('path', '') if request.method == 'GET' else request.data.get('path', '')
    if not rel_path:
        return Response({'error': 'Ruta de archivo no especificada'}, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        abs_path = safe_join(DATA_DIR, rel_path)
    except PermissionError as e:
        return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        
    if os.path.isdir(abs_path):
        return Response({'error': 'La ruta es un directorio'}, status=status.HTTP_400_BAD_REQUEST)
        
    # For GET, read text content
    if request.method == 'GET':
        if not os.path.exists(abs_path):
            return Response({'error': 'El archivo no existe'}, status=status.HTTP_404_NOT_FOUND)
            
        # Try to read file, check size to avoid reading massive binary files
        if os.path.getsize(abs_path) > 10 * 1024 * 1024: # 10MB limit
            return Response({'error': 'El archivo es demasiado grande para editar en el navegador'}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            with open(abs_path, 'r', encoding='utf-8', errors='replace') as f:
                content = f.read()
            return Response({'success': True, 'content': content})
        except Exception as e:
            return Response({'error': f'No se pudo leer el archivo: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)
            
    # For PUT, overwrite content
    elif request.method == 'PUT':
        content = request.data.get('content', '')
        try:
            # Ensure the directory exists
            os.makedirs(os.path.dirname(abs_path), exist_ok=True)
            with open(abs_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return Response({'success': True, 'message': 'Archivo guardado correctamente'})
        except Exception as e:
            return Response({'error': f'No se pudo guardar el archivo: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
