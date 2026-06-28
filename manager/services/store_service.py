import os
import json
import urllib.request
import tempfile
import shutil
from . import addon_service, world_service

CATALOG_URL = 'https://raw.githubusercontent.com/danilo-project-temp/bedrock-assets/main/store_catalog.json'

DEFAULT_CATALOG = [
    {
        'id': 'worldedit_be',
        'name': 'WorldEdit Bedrock Edition',
        'description': 'Una recreación completa de WorldEdit para Minecraft Bedrock. Permite copiar, pegar, rellenar y esculpir el terreno en tiempo real usando comandos y brochas especiales para constructores.',
        'version': '1.20.0',
        'type': 'addon',
        'download_url': 'https://github.com/SIsilicon/WorldEdit-BE/releases/latest/download/WorldEdit.mcaddon',
        'thumbnail': 'https://raw.githubusercontent.com/SIsilicon/WorldEdit-BE/master/icon.png'
    },
    {
        'id': 'canopy',
        'name': 'Canopy',
        'description': 'Complemento técnico para servidores Bedrock. Añade herramientas avanzadas para administradores, teletransporte, logs, visualización de spawns y reglas avanzadas para optimizar el juego.',
        'version': '0.2.14',
        'type': 'addon',
        'download_url': 'https://github.com/ForestOfLight/Canopy/releases/latest/download/canopy.mcaddon',
        'thumbnail': 'https://raw.githubusercontent.com/ForestOfLight/Canopy/main/pack_icon.png'
    },
    {
        'id': 'bedrock_bridge',
        'name': 'Bedrock Bridge',
        'description': 'Conecta el chat de tu servidor de Minecraft Bedrock con un canal de Discord en tiempo real. Permite enviar mensajes, ver quién se conecta/desconecta y comandos de administración.',
        'version': '2.1.2',
        'type': 'addon',
        'download_url': 'https://github.com/dvnxvll/BedrockBridge/releases/download/v2.1.2/BedrockBridge.mcaddon',
        'thumbnail': 'https://raw.githubusercontent.com/dvnxvll/BedrockBridge/main/icon.png'
    },
    {
        'id': 'skyblock_classic',
        'name': 'SkyBlock Classic World',
        'description': 'El mapa de supervivencia clásica en el aire más famoso de todos los tiempos. Empiezas en una pequeña isla flotante de tierra con un solo árbol y un cofre. ¿Podrás llegar al portal del End?',
        'version': '1.0.0',
        'type': 'world',
        'download_url': 'https://github.com/Breeze1074/VoidWorld_v0/raw/main/VoidWorld_CrazyBreeze.mcworld',
        'thumbnail': 'https://raw.githubusercontent.com/mojang/bedrock-samples/main/resource_pack/pack_icon.png'
    },
    {
        'id': 'one_block_survival',
        'name': 'One Block Survival World',
        'description': 'Supervivencia extrema donde comienzas en un solo bloque flotante en el vacío. Cada vez que rompes el bloque, este se regenera con un material nuevo de diferentes fases y biomas.',
        'version': '1.1.0',
        'type': 'world',
        'download_url': 'https://github.com/Breeze1074/VoidWorld_v0/raw/main/VoidWorld_CrazyBreeze.mcworld',
        'thumbnail': 'https://raw.githubusercontent.com/mojang/bedrock-samples/main/resource_pack/pack_icon.png'
    }
]


def get_store_catalog():
    try:
        req = urllib.request.Request(
            CATALOG_URL,
            headers={'User-Agent': 'Minecraft-Bedrock-Manager'}
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode('utf-8'))
            if isinstance(data, list):
                return data
    except Exception:
        pass
    return DEFAULT_CATALOG


def install_store_item(item_id):
    catalog = get_store_catalog()
    item = None
    for x in catalog:
        if x.get('id') == item_id:
            item = x
            break
            
    if not item:
        return {'success': False, 'error': 'El artículo de la tienda no existe'}
        
    download_url = item.get('download_url')
    item_type = item.get('type')
    
    if not download_url:
        return {'success': False, 'error': 'URL de descarga no especificada para este artículo'}
        
    try:
        # Create a temporary file name based on url extension
        ext = os.path.splitext(download_url.split('?')[0])[1] or '.zip'
        if ext.lower() not in ('.zip', '.mcpack', '.mcaddon', '.mctemplate'):
            ext = '.zip'
            
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp_file:
            tmp_path = tmp_file.name
            
        # Download the file
        req = urllib.request.Request(
            download_url,
            headers={'User-Agent': 'Minecraft-Bedrock-Manager'}
        )
        with urllib.request.urlopen(req, timeout=60) as response, open(tmp_path, 'wb') as out_file:
            shutil.copyfileobj(response, out_file)
            
        # Create a Django-like File object wrapper so we can pass it to services
        class MockFile:
            def __init__(self, filepath, name):
                self.filepath = filepath
                self.name = name
                
            def chunks(self):
                with open(self.filepath, 'rb') as f:
                    while True:
                        chunk = f.read(1024 * 1024)  # 1MB chunks
                        if not chunk:
                            break
                        yield chunk
                        
        # Force a supported extension if the url basename has an unsupported one (e.g. placeholder URL)
        filename = os.path.basename(download_url.split('?')[0]) or f'downloaded_file{ext}'
        if os.path.splitext(filename)[1].lower() not in ('.zip', '.mcworld', '.mctemplate', '.mcaddon'):
            filename = os.path.splitext(filename)[0] + ext
        mock_file = MockFile(tmp_path, filename)
        
        # Call the corresponding service
        if item_type == 'world':
            res = world_service.import_world(mock_file)
        else:
            res = addon_service.import_addon(mock_file)
            
        # Clean up temporary file
        try:
            os.remove(tmp_path)
        except Exception:
            pass
            
        return res
        
    except Exception as e:
        return {'success': False, 'error': f'Error al descargar e instalar el complemento: {str(e)}'}
