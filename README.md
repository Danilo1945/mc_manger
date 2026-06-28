# Minecraft Bedrock Server Manager

Interfaz web para configurar, desplegar y gestionar un servidor Minecraft Bedrock usando la imagen Docker [`itzg/minecraft-bedrock-server`](https://hub.docker.com/r/itzg/minecraft-bedrock-server).

---

## Stack Tecnológico

| Capa | Tecnología |
|---|---|
| Backend | **Django 5.2** + **Django REST Framework 3.17** |
| Frontend | **Bootstrap 5.3.8** (CDN) + JavaScript vanilla |
| Tiempo real | **Django Channels 4** (WebSocket para consola) |
| Docker API | **docker-py 7.1** (Docker SDK for Python) |
| Base de datos | **SQLite** (archivo `db.sqlite3`) |
| Servidor ASGI/WSGI | **Gunicorn 26** (WSGI) + **Daphne 4** (ASGI para Channels) |
| Contenedor MC | `itzg/minecraft-bedrock-server:latest` |

---

## Estructura del Proyecto

```
minecraft-bedrock-manager/
│
├── docker-compose.yml          # Orquestación: manager + volumen mc-data
├── Dockerfile                   # Python 3.11-slim + dependencias
├── entrypoint.sh                # Script de arranque (migrate → collectstatic → gunicorn)
├── requirements.txt             # Python packages
├── .gitignore
├── manage.py                    # Django CLI
│
├── config/                      # Proyecto Django (settings, urls, wsgi, asgi)
│   ├── settings.py              # Config general, apps, middleware, base de datos
│   ├── urls.py                  # Rutas raíz: /admin/, /accounts/, /
│   ├── wsgi.py                  # Entrypoint WSGI (Gunicorn)
│   └── asgi.py                  # Entrypoint ASGI (Channels WebSocket)
│
├── accounts/                    # App de autenticación (Aternos-style)
│   ├── models.py                # User extendido: avatar, discord_tag, dark_mode
│   ├── views.py                 # signup(), profile()
│   ├── forms.py                 # SignUpForm, ProfileForm
│   ├── urls.py                  # login, logout, signup, profile, password
│   ├── admin.py
│   ├── templates/accounts/
│   │   ├── login.html           # Login oscuro con tarjeta centrada y gradientes
│   │   ├── signup.html          # Registro de usuario
│   │   ├── profile.html         # Editar perfil (avatar, bio, discord, dark mode)
│   │   ├── password_change.html
│   │   ├── password_reset.html
│   │   └── password_reset_done.html
│   └── static/accounts/css/auth.css
│
├── manager/                     # App principal (core del proyecto)
│   ├── models.py                # ServerConfig, World, Backup, ServerUser
│   ├── serializers.py           # DRF serializers para los modelos
│   ├── consumers.py             # WebSocket consumer para consola en vivo
│   ├── routing.py               # Enrutamiento WebSocket (/ws/console/)
│   ├── urls.py                  # 17 rutas: dashboard + API REST
│   ├── admin.py
│   │
│   ├── services/                # Lógica de negocio
│   │   ├── docker_service.py    # CRUD contenedor MC via docker-py
│   │   ├── compose_service.py   # Genera docker-compose.yml desde la config
│   │   ├── world_service.py     # Importa .mcworld/.zip, escanea mundos
│   │   └── backup_service.py    # Crea/restaura/elimina backups .zip
│   │
│   ├── views/                   # Vistas (API + Dashboard)
│   │   ├── dashboard.py         # GET /dashboard/ → template protegido
│   │   ├── config_api.py        # GET/PUT /api/config/
│   │   ├── server_api.py        # Start/Stop/Restart/Status/Logs/Command
│   │   ├── worlds_api.py        # List/Upload/Activate/Delete mundos
│   │   ├── backups_api.py       # List/Create/Restore/Delete backups
│   │   └── compose_api.py       # GET /api/compose/ → preview YAML
│   │
│   ├── templates/manager/
│   │   ├── base.html            # Layout con sidebar + topbar + usuario
│   │   ├── sidebar.html         # Sidebar fijo (escritorio)
│   │   ├── sidebar_mobile.html  # Offcanvas sidebar (móvil)
│   │   ├── dashboard.html       # Página principal con tabs y secciones
│   │   └── tabs/
│   │       ├── general.html     # Nombre, versión, seed, EULA
│   │       ├── gameplay.html    # Gamemode, difficulty, cheats
│   │       ├── network.html     # Puertos, online mode, LAN, IPv6 fix
│   │       ├── players.html     # Máx jugadores, OPS, allow list
│   │       ├── performance.html # View distance, threads, compresión
│   │       ├── anticheat.html   # Movimiento autoritativo, chat
│   │       ├── packs.html       # MC_PACK, texturepack required
│   │       ├── debug.html       # Watchdog, thresholds de memoria
│   │       ├── advanced.html    # SSH, logs, skins, UID/GID
│   │       ├── worlds_content.html
│   │       ├── backups_content.html
│   │       ├── console_content.html
│   │       └── files_content.html
│   │
│   └── static/manager/
│       ├── css/style.css        # Estilos sidebar, tabs, consola, cards
│       └── js/
│           ├── dashboard.js     # checkStatus, saveConfig, serverAction, previewCompose
│           ├── worlds.js        # loadWorlds, uploadWorld, activateWorld, deleteWorld
│           ├── backups.js       # loadBackups, createBackup, restoreBackup, deleteBackup
│           └── console.js       # WebSocket client, sendConsoleCommand, fetchInitialLogs
│
├── static/                      # Static files globales (para collectstatic)
├── media/avatars/               # Avatars subidos por usuarios
└── backups/                     # Backups .zip (montado como volumen)
```

---

## Modelos de Datos

### `accounts.User` (hereda de `AbstractUser`)

```python
- avatar: ImageField           # Foto de perfil
- bio: CharField(255)          # Biografía
- discord_tag: CharField(100)  # Tag de Discord
- dark_mode: BooleanField(default=True)
- max_servers: IntegerField(default=1)
- is_verified: BooleanField(default=False)
```

### `manager.ServerConfig`

Configuración completa del servidor MC (OneToOneField con User):

| # | Grupo | Campos |
|---|-------|--------|
| 1 | Container | `eula`, `version`, `tz`, `enable_ssh`, `enable_bds_v6bind_fix`, `mc_pack`, `uid`, `gid`, `ops`, `members`, `visitors`, `allow_list_users`, `stop_server_announce_delay` |
| 2 | Server Props | `server_name`, `gamemode`, `force_gamemode`, `difficulty`, `allow_cheats`, `max_players`, `online_mode`, `view_distance`, `tick_distance`, `player_idle_timeout`, `max_threads`, `level_name`, `level_seed`, `level_type`, `default_player_permission_level`, `texturepack_required`, `server_port`, `server_port_v6`, `enable_lan_visibility` |
| 3 | Anti-Cheat | `server_authoritative_movement`, `correct_player_movement`, `player_movement_score_threshold`, `player_movement_distance_threshold`, `player_movement_duration_threshold_in_ms`, `chat_restriction`, `disable_player_interaction`, `server_authoritative_block_breaking` |
| 4 | Avanzado | `content_log_file_enabled`, `content_log_console_output_enabled`, `content_log_level`, `compression_threshold`, `compression_algorithm`, `disable_custom_skins`, `block_network_ids_are_hashes`, `client_side_chunk_generation_enabled` |
| 5 | Watchdog | `script_watchdog_enable`, `script_watchdog_hang_threshold`, `script_watchdog_spike_threshold`, `script_watchdog_slow_threshold`, `script_watchdog_memory_warning`, `script_watchdog_memory_limit` |

### `manager.World`

```python
- user: FK → User
- name: CharField, folder: CharField, path: CharField
- is_active: BooleanField(default=False)
- seed: CharField, game_mode: CharField
- player_count: IntegerField, size_bytes: BigIntegerField
- created_at, updated_at: DateTimeField
```

### `manager.Backup`

```python
- user: FK → User
- filename: CharField, filepath: CharField
- backup_type: ChoiceField('full' | 'worlds')
- size_bytes: BigIntegerField
- worlds_included: TextField  # JSON list
- created_at: DateTimeField
```

### `manager.ServerUser` (compartir acceso)

```python
- server_config: FK → ServerConfig
- user: FK → User
- role: ChoiceField('owner' | 'co_owner' | 'viewer')
- invited_by: FK → User (nullable)
- created_at: DateTimeField
```

---

## API REST Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| **GET/PUT** | `/api/config/` | Obtener/guardar configuración |
| **GET** | `/api/compose/` | Previsualizar docker-compose.yml |
| **GET** | `/api/server/status/` | Estado del contenedor MC |
| **POST** | `/api/server/start/` | Iniciar servidor MC |
| **POST** | `/api/server/stop/` | Detener servidor MC |
| **POST** | `/api/server/restart/` | Reiniciar servidor MC |
| **POST** | `/api/server/command/` | Enviar comando (send-command) |
| **GET** | `/api/server/logs/?tail=N` | Últimas N líneas de log |
| **GET** | `/api/worlds/` | Listar mundos |
| **POST** | `/api/worlds/upload/` | Subir .mcworld/.zip (multipart) |
| **POST** | `/api/worlds/<folder>/activate/` | Activar mundo |
| **DELETE** | `/api/worlds/<folder>/delete/` | Eliminar mundo |
| **GET** | `/api/backups/` | Listar backups |
| **POST** | `/api/backups/create/` | Crear backup (body: `{"type":"full"|"worlds"}`) |
| **POST** | `/api/backups/<filename>/restore/` | Restaurar backup (stop→extract→start) |
| **DELETE** | `/api/backups/<filename>/delete/` | Eliminar backup |

### Frontend

| Ruta | Descripción |
|------|-------------|
| `/` o `/dashboard/` | Dashboard principal (requiere login) |
| `/accounts/login/` | Login Aternos-style |
| `/accounts/signup/` | Registro |
| `/accounts/profile/` | Perfil de usuario |
| `/accounts/password/change/` | Cambiar contraseña |
| `/admin/` | Admin de Django |

---

## Servicios (capa de negocio)

### `docker_service.py`
- `get_client()` → Conecta con Docker daemon via socket
- `get_status()` → Estado del contenedor (running/stopped/error)
- `start_server(config)` → Crea y arranca el contenedor con env vars
- `stop_server()` → Detiene el contenedor (timeout 30s)
- `restart_server()` → Reinicia el contenedor
- `send_command(cmd)` → Ejecuta `send-command` dentro del contenedor
- `get_logs(tail=100)` → Obtiene logs del contenedor con parseo de niveles
- `remove_container()` → Elimina el contenedor
- `_build_env_vars(config)` → Mapea 40+ campos del modelo a variables de entorno Docker

### `compose_service.py`
- `generate_compose_yaml(config)` → Genera YAML de docker-compose para el servidor MC

### `world_service.py`
- `scan_worlds()` → Escanea `/data/worlds/` y retorna lista con metadatos
- `import_world(file_obj)` → Extrae .zip/.mcworld en `/data/worlds/`
- `delete_world(folder)` → Elimina directorio del mundo
- `set_active_world(folder)` → Valida que exista level.dat

### `backup_service.py`
- `create_backup(type)` → Comprime `/data/` o `/data/worlds/` en `/backups/`
- `list_backups()` → Escanea `/backups/` y retorna lista
- `restore_backup(filename)` → Extrae .zip en `/data/`
- `delete_backup(filename)` → Elimina archivo .zip

---

## Consola WebSocket

El manager ofrece una consola en tiempo real usando Django Channels.

### Flujo:
1. El JS del dashboard se conecta vía WebSocket a `ws://<host>/ws/console/`
2. El consumer `ConsoleConsumer` inicia un `asyncio.create_task` que cada 2 segundos consulta `docker_service.get_logs()` y envía las líneas al cliente
3. El cliente renderiza los logs con colores por nivel (INFO=gris, WARN=amarillo, ERROR=rojo, PLAYER=cian, CHAT=verde)

### Para enviar comandos:
- El input de la consola envía un POST a `/api/server/command/` con `{"command": "..."}`
- El backend ejecuta `docker exec <container> send-command <args>`

---

## docker-compose.yml

```yaml
services:
  manager:
    build: .
    container_name: mc-manager
    ports:
      - "8080:8000"
    volumes:
      - mc-data:/data                # Mismo volumen que el MC server
      - ./backups:/backups           # Backups persistentes en el host
      - /var/run/docker.sock:/var/run/docker.sock  # Para gestionar Docker
    environment:
      - DJANGO_SECRET_KEY=change-this-to-a-secure-random-key
      - DJANGO_DEBUG=False
      - DJANGO_ALLOWED_HOSTS=*
    restart: unless-stopped

volumes:
  mc-data:
```

> El contenedor `mc-bedrock-server` NO está en el compose. El manager lo crea bajo demanda vía docker-py cuando el usuario hace click en **Start** en la UI.

---

## Dockerfile

```dockerfile
FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y gcc libc6-dev && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /data /backups /app/staticfiles /app/media/avatars
RUN chmod +x entrypoint.sh
EXPOSE 8000
ENV DJANGO_SECRET_KEY=change-this-secret-key-in-production
ENV DJANGO_DEBUG=False
ENV DJANGO_ALLOWED_HOSTS=*
CMD ["./entrypoint.sh"]
```

### entrypoint.sh
```bash
#!/bin/bash
set -e
python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec gunicorn --bind 0.0.0.0:8000 --workers 4 --timeout 120 config.wsgi:application
```

---

## Despliegue

```bash
# 1. Clonar/ir al proyecto
cd minecraft-bedrock-manager

# 2. Construir y levantar
docker compose up -d --build

# 3. Abrir en el navegador
http://localhost:8080/

# 4. Crear usuario admin (primer uso)
docker exec -it mc-manager python manage.py createsuperuser

# 5. Ver logs
docker logs mc-manager -f
```

### Usuario por defecto (creado durante desarrollo)
- **Usuario:** `admin`
- **Contraseña:** `admin123`

---

## Variables de Entorno (Docker)

| Variable | Default | Descripción |
|----------|---------|-------------|
| `DJANGO_SECRET_KEY` | `change-this...` | Clave secreta de Django (cambiar en producción) |
| `DJANGO_DEBUG` | `False` | Modo debug (True para desarrollo) |
| `DJANGO_ALLOWED_HOSTS` | `*` | Hosts permitidos (separados por coma) |

---

## Estado Actual (v1.1 — MVP Mejorado)

### ✅ Completado
- **Login/registro premium**: Optimizado con diseño moderno de glassmorphism, tipografía Google Fonts Outfit, inputs estilizados y efectos visuales de orbes luminosos animados.
- **Dashboard Overview**: Vista general interactiva con sidebar responsive y 9 pestañas de configuración.
- **API REST completa**: Control y edición de la configuración de Minecraft Bedrock.
- **Servicio Docker robusto**: Crea/inicia/detiene y elimina la instancia del contenedor de Minecraft. Las acciones de parar y reiniciar eliminan de forma limpia el contenedor viejo para recrearlo con las nuevas propiedades sin perder datos (volumen compartido).
- **Visibilidad adaptativa de controles**: Los botones Iniciar, Detener y Reiniciar se ocultan o muestran dinámicamente según el estado del servicio en tiempo real.
- **Vista previa de docker-compose.yml**: Generador de configuraciones dinámicas.
- **Gestión de mundos**: Subida de archivos `.mcworld/.zip`, listado de mundos activos, eliminación y activación inmediata con autoreinicio del servidor si está encendido.
- **Explorador de archivos**: Listado, subida, descarga de archivos y directorios del volumen con protección contra directory traversal y un **editor de archivos de texto integrado** en la web.
- **Estadísticas de rendimiento**: Monitoreo dinámico de CPU y memoria RAM consumidos por el contenedor de Minecraft presentados en barras de progreso en el Dashboard.
- **Backups**: Creación de respaldos de mundos o del servidor completo, restauración directa y eliminación.
- **Consola en tiempo real vía WebSocket**: Corregido bug de duplicación de líneas mediante filtrado cronológico utilizando timestamps.
- **Envío de comandos**: Ejecución de comandos del servidor MC desde la web.
- **Perfil de usuario**: Configuración de avatar, biografía, etiqueta de Discord.
- **Doble Capa de Red**: Servidor ASGI con **Daphne** para admitir WebSockets y HTTP, asistido por **WhiteNoise** para la compresión y entrega rápida de archivos estáticos.

### ❌ Pendiente / Por mejorar
- **Multi-servidor** (un usuario con múltiples instancias)
- **Autenticación por token** para API (actualmente solo session)
- **Pruebas unitarias y de integración**
- **Internacionalización (i18n)** — actualmente solo español
- **Modo oscuro/light toggle** desde el perfil (ya está el campo, falta aplicar en tiempo real)
- **Notificaciones toast** mejoradas
- **Logs de backup** (registro histórico de operaciones)
- **Paginación en logs de la consola**
- **Filtros en la tabla de backups** (por tipo, fecha)
- **Drag & drop** para subida de mundos
- **Compatibilidad con Docker rootless** (el socket montado requiere permisos)

### Bugs conocidos
- Al crear un backup con el servidor corriendo, los archivos abiertos pueden no respaldarse correctamente (detener antes)
- Si Docker no está disponible, el dashboard muestra "error" permanentemente (podría ser más amigable)

---

## Arquitectura General

```
┌──────────┐     HTTP/WS      ┌──────────────┐     docker-py     ┌──────────────────┐
│ Browser  │ ◄──────────────► │  Django App  │ ◄──────────────► │  Docker Engine   │
│ :8080    │                  │  :8000        │                  │  mc-bedrock-server│
└──────────┘                  │               │                  └──────────────────┘
                              │  ┌─────────┐  │                  ┌──────────────────┐
                              │  │ SQLite  │  │                  │  /data (volumen)  │
                              │  └─────────┘  │                  │  worlds/          │
                              │               │                  │  server.properties│
                              │  ┌─────────┐  │                  └──────────────────┘
                              │  │Channels │  │                  ┌──────────────────┐
                              │  │ WebSock │  │                  │  /backups (bind)  │
                              │  └─────────┘  │                  │  backups.zip      │
                              └──────────────┘                  └──────────────────┘
```

### Flujo de inicio del servidor MC

```
Usuario click [Start]
  → POST /api/server/start/
  → docker_service.start_server(config)
  → docker.containers.run(
      image="itzg/minecraft-bedrock-server",
      environment=_build_env_vars(config),  # 40+ env vars
      ports={"19132/udp": config.server_port},
      volumes={"/data": "/data"},
      detach=True
    )
  → Se crea el contenedor "mc-bedrock-server"
  → El servidor se descarga la versión de Bedrock y arranca
```

### Mapeo Config → Env Vars Docker

Cada campo de `ServerConfig` se mapea a una variable de entorno Docker. Ejemplos:

| Modelo | Env Var | Ejemplo valor |
|--------|---------|---------------|
| `eula` | `EULA` | `TRUE` |
| `gamemode` | `GAMEMODE` | `survival` |
| `difficulty` | `DIFFICULTY` | `easy` |
| `max_players` | `MAX_PLAYERS` | `10` |
| `ops` | `OPS` | `1234567890,jugador1` |
| `level_seed` | `LEVEL_SEED` | `12345` |
| `server_authoritative_movement` | `SERVER_AUTHORITATIVE_MOVEMENT` | `server-auth` |

## Características Implementadas Recientemente

El proyecto cuenta con las siguientes características añadidas y verificadas:

1. **Explorador de Archivos Completo**: Navegación intuitiva de carpetas (incluyendo regresar al directorio padre `..`), protección anti-directory traversal y edición/creación de archivos del servidor en tiempo real.
2. **Sistema de Mods y Texturas (Addons)**:
   - Permite subir archivos en formato `.mcpack`, `.mcaddon` y `.zip`.
   - Soporte para **mods globales** (disponibles para cualquier mundo) y **mods locales específicos** (detecta y gestiona los packs internos que vienen embebidos en mundos importados).
   - Activación/desactivación dinámica modificando los JSON de configuración del mundo.
3. **Mapeo y Persistencia Directa en el Host**:
   - Todo el almacenamiento de datos (`/data/`) está mapeado a un volumen de tipo bind mount `./data:/data` en el host.
   - La base de datos SQLite se almacena en `data/db.sqlite3`, asegurando persistencia de credenciales de usuario (ej. `admin` / `admin123`) frente a reinicios y recreaciones de contenedores.
4. **Tienda de Complementos (Store)**:
   - Panel visual premium para descargar e instalar mundos (`.mcworld`), mods y texturas directamente con un click a partir de un catálogo remoto JSON configurable.
5. **Suite de Pruebas Unitarias e Integración**:
   - 11 pruebas automatizadas que verifican de manera aislada (usando mocks) el correcto comportamiento de APIs, descargas, explorador de archivos y persistencia de mundos.

---

## Comandos útiles para desarrollo:

### Ejecutar Pruebas Automatizadas:
```bash
docker exec mc-manager python manage.py test
```

```bash
# Desarrollo local (sin Docker)
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8080

# Shell de Django
python manage.py shell

# Crear migraciones después de cambiar modelos
python manage.py makemigrations
python manage.py migrate

# Reconstruir Docker
docker compose down && docker compose build && docker compose up -d

# Ver logs en vivo
docker logs mc-manager -f

# Acceder al contenedor
docker exec -it mc-manager bash
```

---

## Notas de Configuración de Docker

### Para ejecutar Docker sin sudo:

```bash
sudo groupadd docker                  # Crear grupo docker
sudo usermod -aG docker $USER         # Agregar usuario al grupo
newgrp docker                         # Aplicar en sesión actual
# O cerrar sesión y volver a entrar
```

> En sistemas con Docker instalado via Snap, el grupo `docker` puede no existir. Crearlo manualmente y reiniciar el servicio: `sudo snap restart docker`

### Permisos del socket Docker:

```bash
ls -la /var/run/docker.sock
# Debe mostrar: srw-rw---- 1 root docker
# Si es root:root, ejecutar: sudo chgrp docker /var/run/docker.sock
```
