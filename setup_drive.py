"""
Mi Legado — setup_drive.py
Conecta con Google Drive y crea la estructura inicial de carpetas y el índice.
"""

import json
import os
from datetime import datetime
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# Permisos que pedimos a Google Drive
SCOPES = ['https://www.googleapis.com/auth/drive.file']

def conectar_drive():
    """Autentica con Google Drive y devuelve el servicio."""
    creds = None
    
    # Si ya nos autenticamos antes, reutiliza el token
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    # Si no hay token válido, pide al usuario que se autentique
    if not creds or not creds.valid:
        try:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                raise Exception("Requiere login interactivo")
        except Exception:
            # Si el refresh token expiró o falló, borramos el token viejo y pedimos login de cero
            if os.path.exists('token.json'):
                try:
                    os.remove('token.json')
                except Exception:
                    pass
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Guarda el token para la próxima vez
        with open('token.json', 'w') as f:
            f.write(creds.to_json())
    
    return build('drive', 'v3', credentials=creds)

def crear_carpeta(service, nombre, padre_id=None):
    """Crea una carpeta en Drive y devuelve su ID."""
    metadata = {
        'name': nombre,
        'mimeType': 'application/vnd.google-apps.folder'
    }
    if padre_id:
        metadata['parents'] = [padre_id]
    
    carpeta = service.files().create(body=metadata, fields='id').execute()
    print(f"  ✓ Carpeta creada: {nombre} (id: {carpeta['id']})")
    return carpeta['id']

def subir_json(service, nombre, contenido, padre_id):
    """Sube un archivo JSON a Drive."""
    from googleapiclient.http import MediaInMemoryUpload
    
    datos = json.dumps(contenido, ensure_ascii=False, indent=2)
    media = MediaInMemoryUpload(datos.encode('utf-8'), mimetype='application/json')
    
    metadata = {'name': nombre, 'parents': [padre_id]}
    archivo = service.files().create(
        body=metadata,
        media_body=media,
        fields='id'
    ).execute()
    print(f"  ✓ Archivo creado: {nombre} (id: {archivo['id']})")
    return archivo['id']

def crear_indice_inicial(nombre_usuario):
    """Crea el legado_index.json vacío con la estructura correcta."""
    return {
        "schema_version": "1.0",
        "owner": {
            "name": nombre_usuario,
            "born": "",
            "bio_libre": ""
        },
        "momentos": [],
        "colecciones": [],
        "conocimientos": [],
        "stats": {
            "total_momentos": 0,
            "total_fotos": 0,
            "total_audios_min": 0,
            "ultima_sincronizacion": datetime.now().isoformat()
        }
    }

def setup_completo():
    print("\n🌟 Mi Legado — Configuración inicial")
    print("=" * 40)
    
    nombre = input("\n¿Cuál es tu nombre? ").strip()
    
    print("\nConectando con Google Drive...")
    print("(Se abrirá una ventana en tu navegador para autorizar el acceso)\n")
    
    service = conectar_drive()
    print("✓ Conexión exitosa con Google Drive\n")
    
    # Crear estructura de carpetas
    print("Creando estructura de carpetas en Drive...")
    raiz_id      = crear_carpeta(service, "Mi Legado")
    sistema_id   = crear_carpeta(service, "_sistema",     raiz_id)
    momentos_id  = crear_carpeta(service, "momentos",     raiz_id)
    conocim_id   = crear_carpeta(service, "conocimientos",raiz_id)
    fotos_id     = crear_carpeta(service, "fotos",        raiz_id)
    compartido_id= crear_carpeta(service, "compartido",   raiz_id)
    
    # Crear el índice inicial
    print("\nCreando legado_index.json...")
    indice = crear_indice_inicial(nombre)
    subir_json(service, "legado_index.json", indice, sistema_id)
    
    # Crear config.json
    config = {
        "nombre_usuario": nombre,
        "idioma": "es",
        "carpetas": {
            "raiz_id": raiz_id,
            "sistema_id": sistema_id,
            "momentos_id": momentos_id,
            "conocimientos_id": conocim_id,
            "fotos_id": fotos_id,
            "compartido_id": compartido_id
        },
        "creado": datetime.now().isoformat()
    }
    subir_json(service, "config.json", config, sistema_id)
    
    # Guardar config local también
    with open('config_local.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    print("\n" + "=" * 40)
    print(f"✅ ¡Listo, {nombre}!")
    print("Tu legado ya vive en Google Drive.")
    print("\nPuedes abrir Drive y ver la carpeta 'Mi Legado'.")
    print("Mañana construimos el primer recuerdo.\n")

if __name__ == "__main__":
    setup_completo()