"""
Mi Legado — drive_manager.py
Módulo central para leer y escribir en Google Drive.
"""

import json
from datetime import datetime
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaInMemoryUpload, MediaIoBaseDownload
import io
import os

SCOPES = ['https://www.googleapis.com/auth/drive.file']

class DriveManager:
    def __init__(self):
        self.service = self._conectar()
        self.config = self._cargar_config_local()

    def _conectar(self):
        creds = None
        if os.path.exists('token.json'):
            creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        if not creds or not creds.valid:
            try:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    raise Exception("Requiere login interactivo")
            except Exception:
                if os.path.exists('token.json'):
                    try:
                        os.remove('token.json')
                    except Exception:
                        pass
                flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
                creds = flow.run_local_server(port=0)
            with open('token.json', 'w') as f:
                f.write(creds.to_json())
        return build('drive', 'v3', credentials=creds)

    def _cargar_config_local(self):
        with open('config_local.json', 'r', encoding='utf-8') as f:
            return json.load(f)

    # ─── LEER ÍNDICE ───────────────────────────────────────────

    def leer_indice(self):
        """Lee el legado_index.json desde Drive y lo devuelve como dict."""
        sistema_id = self.config['carpetas']['sistema_id']

        # Busca el archivo en la carpeta _sistema
        resultado = self.service.files().list(
            q=f"name='legado_index.json' and '{sistema_id}' in parents and trashed=false",
            fields="files(id, name)"
        ).execute()

        archivos = resultado.get('files', [])
        if not archivos:
            raise FileNotFoundError("No se encontró legado_index.json en Drive")

        file_id = archivos[0]['id']

        # Descarga el contenido
        request = self.service.files().get_media(fileId=file_id)
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()

        buffer.seek(0)
        return json.loads(buffer.read().decode('utf-8')), file_id

    # ─── ESCRIBIR ÍNDICE ────────────────────────────────────────

    def escribir_indice(self, indice, file_id):
        """Escribe el legado_index.json actualizado en Drive."""
        indice['stats']['ultima_sincronizacion'] = datetime.now().isoformat()

        datos = json.dumps(indice, ensure_ascii=False, indent=2)
        media = MediaInMemoryUpload(datos.encode('utf-8'), mimetype='application/json')

        self.service.files().update(
            fileId=file_id,
            media_body=media
        ).execute()

    # ─── AGREGAR MOMENTO ────────────────────────────────────────

    def agregar_momento(self, titulo, fecha, lugar="", personas=None, tags=None, texto_libre=""):
        """Agrega un nuevo momento al índice y lo guarda en Drive."""
        indice, file_id = self.leer_indice()

        # Genera ID único
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        momento_id = f"mom_{timestamp}"

        nuevo_momento = {
            "id": momento_id,
            "titulo": titulo,
            "fecha": fecha,
            "lugar": {"texto": lugar, "lat": None, "lon": None},
            "personas": personas or [],
            "tags": tags or [],
            "archivos": {"fotos": [], "audios": []},
            "transcripcion": None,
            "texto_libre": texto_libre or None,
            "embedding_id": None,
            "colecciones": [],
            "creado": datetime.now().isoformat(),
            "modificado": datetime.now().isoformat()
        }

        indice['momentos'].append(nuevo_momento)
        indice['stats']['total_momentos'] = len(indice['momentos'])

        self.escribir_indice(indice, file_id)
        print(f"  ✓ Momento guardado: {titulo} ({momento_id})")
        return momento_id

    # ─── LISTAR MOMENTOS ────────────────────────────────────────

    def listar_momentos(self):
        """Muestra todos los momentos guardados."""
        indice, _ = self.leer_indice()
        momentos = indice.get('momentos', [])

        if not momentos:
            print("  (No hay momentos guardados aún)")
            return []

        print(f"\n  📚 {len(momentos)} momento(s) en tu legado:\n")
        for m in momentos:
            personas = ", ".join(m['personas']) if m['personas'] else "—"
            tags = ", ".join(m['tags']) if m['tags'] else "—"
            print(f"  [{m['fecha']}] {m['titulo']}")
            print(f"           Lugar: {m['lugar']['texto'] or '—'} | Personas: {personas} | Tags: {tags}")
            print()
            return momentos
            
    def subir_foto(self, ruta_local, momento_id, padre_id=None):
        """Sube una foto al Drive y la vincula al momento."""
        from googleapiclient.http import MediaFileUpload
        import mimetypes

        if padre_id is None:
            padre_id = self.config['carpetas']['fotos_id']

        nombre_archivo = os.path.basename(ruta_local)
        mime_type, _ = mimetypes.guess_type(ruta_local)
        mime_type = mime_type or 'image/jpeg'

        metadata = {
            'name': f"{momento_id}_{nombre_archivo}",
            'parents': [padre_id]
        }

        media = MediaFileUpload(ruta_local, mimetype=mime_type, resumable=True)
        archivo = self.service.files().create(
            body=metadata,
            media_body=media,
            fields='id, webViewLink'
        ).execute()

        file_id = archivo['id']

        # Hace la foto accesible con link directo
        self.service.permissions().create(
            fileId=file_id,
            body={'type': 'anyone', 'role': 'reader'}
        ).execute()

        url_directa = f"https://drive.google.com/uc?id={file_id}"
        print(f"  ✓ Foto subida: {nombre_archivo} → {url_directa}")
        return file_id, url_directa

    def vincular_foto_a_momento(self, momento_id, file_id, url):
        """Agrega la referencia de la foto al momento en el índice."""
        indice, index_file_id = self.leer_indice()

        for m in indice['momentos']:
            if m['id'] == momento_id:
                m['archivos']['fotos'].append({
                    'file_id': file_id,
                    'url': url,
                    'nombre': f"{momento_id}_{file_id}"
                })
                m['modificado'] = datetime.now().isoformat()
                break

        self.escribir_indice(indice, index_file_id)
        print(f"  ✓ Foto vinculada al momento {momento_id}")

    def listar_carpeta(self, carpeta_id="root"):
        """Lista carpetas e imágenes dentro de una carpeta de Drive."""
        resultados = self.service.files().list(
            q=f"'{carpeta_id}' in parents and trashed=false",
            fields="files(id, name, mimeType, thumbnailLink, webContentLink, webViewLink)",
            orderBy="name",
            pageSize=100
        ).execute()

        archivos = resultados.get('files', [])

        carpetas = [f for f in archivos
                    if f['mimeType'] == 'application/vnd.google-apps.folder']
        fotos = [f for f in archivos
                 if f['mimeType'].startswith('image/')]

        return carpetas, fotos

    def obtener_url_foto(self, file_id):
        """Devuelve la URL directa de una foto ya existente en Drive (sin copiarla)."""
        # Primero verifica si ya tiene permiso de lectura pública
        try:
            self.service.permissions().create(
                fileId=file_id,
                body={'type': 'anyone', 'role': 'reader'}
            ).execute()
        except Exception:
            pass  # Si ya tiene permiso, continúa sin error

        return f"https://drive.google.com/uc?id={file_id}"

    def vincular_foto_existente(self, momento_id, file_id, nombre):
        """Vincula una foto que ya existe en Drive a un momento, sin copiarla."""
        url = self.obtener_url_foto(file_id)
        indice, index_file_id = self.leer_indice()

        for m in indice['momentos']:
            if m['id'] == momento_id:
                m['archivos']['fotos'].append({
                    'file_id': file_id,
                    'url': url,
                    'nombre': nombre,
                    'origen': 'drive'  # marca que es referencia, no copia
                })
                m['modificado'] = datetime.now().isoformat()
                break

        self.escribir_indice(indice, index_file_id)
        print(f"  ✓ Foto de Drive vinculada: {nombre}")
        return url
        