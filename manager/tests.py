import os
import json
import tempfile
import zipfile
import shutil
from unittest.mock import patch, MagicMock
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from manager.models import ServerConfig, Backup

User = get_user_model()


class ManagerAPITests(APITestCase):
    def setUp(self):
        # Create isolated temporary folders for testing files, worlds and backups
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_dir = os.path.join(self.temp_dir.name, 'data')
        self.backups_dir = os.path.join(self.temp_dir.name, 'backups')
        
        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.backups_dir, exist_ok=True)
        
        # Patch paths inside the services and views to direct them to the temporary isolated directories
        self.patches = [
            patch('manager.views.files_api.DATA_DIR', self.data_dir),
            patch('manager.services.addon_service.DATA_DIR', self.data_dir),
            patch('manager.services.addon_service.BEHAVIOR_DIR', os.path.join(self.data_dir, 'behavior_packs')),
            patch('manager.services.addon_service.RESOURCE_DIR', os.path.join(self.data_dir, 'resource_packs')),
            patch('manager.services.addon_service.WORLDS_DIR', os.path.join(self.data_dir, 'worlds')),
            patch('manager.services.world_service.DATA_DIR', self.data_dir),
            patch('manager.services.world_service.WORLDS_DIR', os.path.join(self.data_dir, 'worlds')),
            patch('manager.services.backup_service.DATA_DIR', self.data_dir),
            patch('manager.services.backup_service.BACKUPS_DIR', self.backups_dir),
            patch('manager.services.backup_service.WORLDS_DIR', os.path.join(self.data_dir, 'worlds')),
            patch('manager.services.docker_service.get_client', return_value=None),
            patch('manager.services.docker_service.get_container', return_value=None),
            patch('manager.services.docker_service.container_exists', return_value=False),
            patch('manager.services.docker_service.start_server', return_value={'success': True}),
            patch('manager.services.docker_service.stop_server', return_value={'success': True}),
            patch('manager.services.docker_service.restart_server', return_value={'success': True}),
        ]
        for p in self.patches:
            p.start()
            
        # Create test user and authenticate
        self.user = User.objects.create_user(username='testuser', password='password123')
        self.client.login(username='testuser', password='password123')
        
        # Create server configuration
        self.config = ServerConfig.objects.create(user=self.user, level_name='test_world')
        
    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.temp_dir.cleanup()

    # --- FILES EXPLORER API TESTS ---
    def test_files_list(self):
        # Create folders and files
        os.makedirs(os.path.join(self.data_dir, 'folder1'), exist_ok=True)
        with open(os.path.join(self.data_dir, 'file1.txt'), 'w') as f:
            f.write('Hello World')

        url = reverse('api-files-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        items = response.json().get('items', [])
        names = [item['name'] for item in items]
        self.assertIn('folder1', names)
        self.assertIn('file1.txt', names)

    def test_files_create_folder(self):
        url = reverse('api-files-create-folder')
        response = self.client.post(url, {'path': '', 'name': 'new_folder'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(os.path.isdir(os.path.join(self.data_dir, 'new_folder')))

    def test_files_content_read_write(self):
        file_path = os.path.join(self.data_dir, 'config.properties')
        with open(file_path, 'w') as f:
            f.write('key=value')

        # Read content
        url = reverse('api-files-content')
        response = self.client.get(f'{url}?path=config.properties')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json().get('content'), 'key=value')

        # Write content
        response = self.client.put(url, {'path': 'config.properties', 'content': 'key=new_value'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        with open(file_path, 'r') as f:
            self.assertEqual(f.read(), 'key=new_value')

    def test_files_traversal_denied(self):
        url = reverse('api-files-list')
        # Try to access a path outside the data directory
        response = self.client.get(f'{url}?path=../')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # --- WORLDS API TESTS ---
    def test_world_list_and_activate(self):
        world_dir = os.path.join(self.data_dir, 'worlds', 'my_custom_world')
        os.makedirs(world_dir, exist_ok=True)
        # Create level.dat
        with open(os.path.join(world_dir, 'level.dat'), 'wb') as f:
            f.write(b'\x00\x00\x00\x00')

        # List worlds
        url = reverse('api-worlds-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        worlds = response.json()
        self.assertEqual(len(worlds), 1)
        self.assertEqual(worlds[0]['folder'], 'my_custom_world')
        self.assertFalse(worlds[0]['is_active'])

        # Activate world
        activate_url = reverse('api-worlds-activate', kwargs={'folder': 'my_custom_world'})
        response = self.client.post(activate_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.config.refresh_from_db()
        self.assertEqual(self.config.level_name, 'my_custom_world')

    def test_world_delete(self):
        world_dir = os.path.join(self.data_dir, 'worlds', 'world_to_delete')
        os.makedirs(world_dir, exist_ok=True)

        url = reverse('api-worlds-delete', kwargs={'folder': 'world_to_delete'})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(os.path.exists(world_dir))

    # --- ADDON / MOD API TESTS ---
    def test_addon_list_and_toggle(self):
        # Create a sample behavior pack
        addon_dir = os.path.join(self.data_dir, 'behavior_packs', 'my_test_mod')
        os.makedirs(addon_dir, exist_ok=True)
        
        manifest = {
            "format_version": 2,
            "header": {
                "name": "My Test Mod",
                "description": "Mod description",
                "uuid": "test-uuid-123",
                "version": [1, 2, 3]
            },
            "modules": [
                {"type": "data", "uuid": "module-uuid-456", "version": [1, 0, 0]}
            ]
        }
        with open(os.path.join(addon_dir, 'manifest.json'), 'w') as f:
            json.dump(manifest, f)

        # Create a test world folder
        world_dir = os.path.join(self.data_dir, 'worlds', 'test_world')
        os.makedirs(world_dir, exist_ok=True)

        # Get addon list for world
        url = reverse('api-addons-list')
        response = self.client.get(f'{url}?world=test_world')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual(len(data['addons']), 1)
        self.assertEqual(data['addons'][0]['name'], 'My Test Mod')
        self.assertFalse(data['addons'][0]['is_installed'])

        # Toggle Enable addon
        toggle_url = reverse('api-addons-toggle')
        response = self.client.post(toggle_url, {
            'world': 'test_world',
            'pack_uuid': 'test-uuid-123',
            'pack_type': 'behavior',
            'action': 'enable'
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify configuration file was created and contains pack
        config_file = os.path.join(world_dir, 'world_behavior_packs.json')
        self.assertTrue(os.path.isfile(config_file))
        with open(config_file, 'r') as f:
            packs = json.load(f)
            self.assertEqual(len(packs), 1)
            self.assertEqual(packs[0]['pack_id'], 'test-uuid-123')
            self.assertEqual(packs[0]['version'], [1, 2, 3])

        # Toggle Disable addon
        response = self.client.post(toggle_url, {
            'world': 'test_world',
            'pack_uuid': 'test-uuid-123',
            'pack_type': 'behavior',
            'action': 'disable'
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        with open(config_file, 'r') as f:
            packs = json.load(f)
            self.assertEqual(len(packs), 0)

    def test_addon_upload(self):
        # Create a zip containing a valid manifest.json (simulating a behavior pack)
        with tempfile.TemporaryDirectory() as upload_tmp:
            manifest = {
                "format_version": 2,
                "header": {
                    "name": "Uploaded Mod",
                    "description": "Description",
                    "uuid": "uploaded-uuid-999",
                    "version": [1, 0, 0]
                },
                "modules": [
                    {"type": "data", "uuid": "module-uuid", "version": [1, 0, 0]}
                ]
            }
            manifest_file = os.path.join(upload_tmp, 'manifest.json')
            with open(manifest_file, 'w') as f:
                json.dump(manifest, f)
                
            zip_path = os.path.join(upload_tmp, 'mod.mcpack')
            with zipfile.ZipFile(zip_path, 'w') as zf:
                zf.write(manifest_file, 'manifest.json')

            # Upload the mcpack file
            url = reverse('api-addons-upload')
            with open(zip_path, 'rb') as f:
                response = self.client.post(url, {'file': f}, format='multipart')
                
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertTrue(os.path.isdir(os.path.join(self.data_dir, 'behavior_packs', 'Uploaded_Mod')))
            self.assertTrue(os.path.isfile(os.path.join(self.data_dir, 'behavior_packs', 'Uploaded_Mod', 'manifest.json')))

    # --- BACKUP API TESTS ---
    def test_backup_create_and_restore(self):
        # Create a world to backup
        world_dir = os.path.join(self.data_dir, 'worlds', 'test_world')
        os.makedirs(world_dir, exist_ok=True)
        with open(os.path.join(world_dir, 'level.dat'), 'w') as f:
            f.write('world data')

        # Create backup
        url = reverse('api-backups-create')
        response = self.client.post(url, {'type': 'worlds'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify db entry
        self.assertEqual(Backup.objects.count(), 1)
        backup = Backup.objects.first()
        self.assertEqual(backup.backup_type, 'worlds')
        
        # Verify zip file exists
        self.assertTrue(os.path.isfile(backup.filepath))

        # Restore backup
        restore_url = reverse('api-backups-restore', kwargs={'filename': backup.filename})
        response = self.client.post(restore_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    # --- STORE API TESTS ---
    def test_store_catalog(self):
        url = reverse('api-store-catalog')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        catalog = response.json()
        self.assertTrue(len(catalog) > 0)
        self.assertEqual(catalog[0]['id'], 'worldedit_be')

    @patch('urllib.request.urlopen')
    def test_store_install_addon(self, mock_urlopen):
        # Create a mock zip containing a valid manifest.json representing the addon
        with tempfile.TemporaryDirectory() as zip_tmp:
            manifest = {
                "format_version": 2,
                "header": {
                    "name": "Store Mod",
                    "description": "Store description",
                    "uuid": "store-uuid-777",
                    "version": [1, 0, 0]
                },
                "modules": [
                    {"type": "data", "uuid": "store-module", "version": [1, 0, 0]}
                ]
            }
            manifest_file = os.path.join(zip_tmp, 'manifest.json')
            with open(manifest_file, 'w') as f:
                json.dump(manifest, f)
                
            zip_path = os.path.join(zip_tmp, 'mod.mcpack')
            with zipfile.ZipFile(zip_path, 'w') as zf:
                zf.write(manifest_file, 'manifest.json')

            # Define a side_effect function for urlopen
            def urlopen_side_effect(req, *args, **kwargs):
                url = req.full_url if hasattr(req, 'full_url') else str(req)
                mock_resp = MagicMock()
                if 'store_catalog.json' in url:
                    # Catalog request
                    catalog_data = [{
                        'id': 'worldedit_be',
                        'name': 'WorldEdit Bedrock Edition',
                        'description': 'Description',
                        'version': '1.20.0',
                        'type': 'addon',
                        'download_url': 'https://example.com/worldedit.mcaddon',
                        'thumbnail': ''
                    }]
                    mock_resp.read.return_value = json.dumps(catalog_data).encode('utf-8')
                else:
                    # File download request
                    mock_resp.read = MagicMock(side_effect=[open(zip_path, 'rb').read(), b''])
                
                mock_context = MagicMock()
                mock_context.__enter__.return_value = mock_resp
                return mock_context

            mock_urlopen.side_effect = urlopen_side_effect

            # Install the item
            url = reverse('api-store-install')
            response = self.client.post(url, {'item_id': 'worldedit_be'}, format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertTrue(response.json().get('success'))

            # Check that behavior pack was extracted
            self.assertTrue(os.path.isdir(os.path.join(self.data_dir, 'behavior_packs', 'Store_Mod')))
            self.assertTrue(os.path.isfile(os.path.join(self.data_dir, 'behavior_packs', 'Store_Mod', 'manifest.json')))
