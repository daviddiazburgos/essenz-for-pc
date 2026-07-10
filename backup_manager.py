"""
Essenz — backup_manager.py
Sistema completo de backup y recuperación del legado.
"""

import json
import os
import zipfile
import shutil
from datetime import datetime, timedelta
from googleapiclient.http import MediaInMemoryUpload, MediaIoBaseDownload
import io

class BackupManager:
    def __init__(self, drive_manager):
        self.dm = drive_manager
        self.config = drive_manager.config

    # ─── RECUPERACIÓN AUTOMÁTICA ────────────────────────────────

    def verificar_y_recuperar(self):
        """
        Al arrancar la app, verifica si existe legado en Drive.
        Si existe pero no hay config local, recupera automáticamente.
        Devuelve: ('ok', None) | ('recuperado', info) | ('no_encontrado', None)
        """
        try:
            # Busca la carpeta Mi Legado en la raíz del Drive
            resultado = self.dm.service.files().list(
                q="name='Mi Legado' and mimeType='application/vnd.google-apps.folder' and trashed=false",
                fields="files(id, name, createdTime)",
                spaces='drive'
            ).execute()

            carpetas = resultado.get('files', [])
            if not carpetas:
                return 'no_encontrado', None

            raiz_id = carpetas[0]['id']

            # Busca _sistema dentro de Mi Legado
            sistema = self.dm.service.files().list(
                q=f"name='_sistema' and '{raiz_id}' in parents and trashed=false",
                fields="files(id)"
            ).execute().get('files', [])

            if not sistema:
                return 'no_encontrado', None

            sistema_id = sistema[0]['id']

            # Busca config.json en _sistema
            config_files = self.dm.service.files().list(
                q=f"name='config.json' and '{sistema_id}' in parents and trashed=false",
                fields="files(id)"
            ).execute().get('files', [])

            if not config_files:
                return 'no_encontrado', None

            # Descarga el config.json de Drive
            config_id = config_files[0]['id']
            request = self.dm.service.files().get_media(fileId=config_id)
            buffer = io.BytesIO()
            downloader = MediaIoBaseDownload(buffer, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()

            buffer.seek(0)
            config_drive = json.loads(buffer.read().decode('utf-8'))

            # Restaura config local
            with open('config_local.json', 'w', encoding='utf-8') as f:
                json.dump(config_drive, f, ensure_ascii=False, indent=2)

            # Lee el índice para mostrar estadísticas al usuario
            indice, _ = self.dm.leer_indice()
            total_momentos = len(indice.get('momentos', []))
            nombre = indice.get('owner', {}).get('name', 'usuario')

            return 'recuperado', {
                'nombre': nombre,
                'total_momentos': total_momentos,
                'fecha_creacion': carpetas[0].get('createdTime', '')[:10]
            }

        except Exception as e:
            return 'error', str(e)

    # ─── BACKUP AUTOMÁTICO ──────────────────────────────────────

    def necesita_backup(self):
        """Verifica si han pasado más de 7 días desde el último backup."""
        try:
            indice, _ = self.dm.leer_indice()
            ultimo = indice.get('ultimo_backup')
            if not ultimo:
                return True
            fecha_ultimo = datetime.fromisoformat(ultimo)
            return (datetime.now() - fecha_ultimo) > timedelta(days=7)
        except Exception:
            return True

    def hacer_backup_automatico(self):
        """
        Guarda una copia de seguridad del índice en Drive.
        Mantiene solo los últimos 3 backups.
        Se llama silenciosamente en segundo plano.
        """
        try:
            indice, file_id = self.dm.leer_indice()
            sistema_id = self.config['carpetas']['sistema_id']

            # Nombre con fecha
            fecha = datetime.now().strftime('%Y-%m-%d')
            nombre_backup = f"legado_backup_{fecha}.json"

            # Elimina backups viejos (más de 3)
            self._limpiar_backups_viejos(sistema_id)

            # Sube el backup
            datos = json.dumps(indice, ensure_ascii=False, indent=2)
            media = MediaInMemoryUpload(
                datos.encode('utf-8'),
                mimetype='application/json'
            )
            metadata = {'name': nombre_backup, 'parents': [sistema_id]}
            self.dm.service.files().create(
                body=metadata,
                media_body=media,
                fields='id'
            ).execute()

            # Actualiza fecha del último backup en el índice
            indice['ultimo_backup'] = datetime.now().isoformat()
            self.dm.escribir_indice(indice, file_id)

            print(f"  ✓ Backup automático guardado: {nombre_backup}")
            return True

        except Exception as e:
            print(f"  ⚠️ Backup automático falló: {e}")
            return False

    def _limpiar_backups_viejos(self, sistema_id, max_backups=3):
        """Elimina backups viejos dejando solo los más recientes."""
        try:
            resultado = self.dm.service.files().list(
                q=f"name contains 'legado_backup_' and '{sistema_id}' in parents and trashed=false",
                fields="files(id, name, createdTime)",
                orderBy="createdTime desc"
            ).execute()

            backups = resultado.get('files', [])
            # Elimina los que exceden el límite
            for backup in backups[max_backups:]:
                self.dm.service.files().delete(fileId=backup['id']).execute()
                print(f"  🗑️ Backup antiguo eliminado: {backup['name']}")
        except Exception:
            pass

    def listar_backups(self):
        """Lista los backups disponibles en Drive."""
        try:
            sistema_id = self.config['carpetas']['sistema_id']
            resultado = self.dm.service.files().list(
                q=f"name contains 'legado_backup_' and '{sistema_id}' in parents and trashed=false",
                fields="files(id, name, createdTime, size)",
                orderBy="createdTime desc"
            ).execute()
            return resultado.get('files', [])
        except Exception:
            return []

    def restaurar_backup(self, backup_file_id):
        """Restaura el índice desde un backup específico."""
        try:
            request = self.dm.service.files().get_media(fileId=backup_file_id)
            buffer = io.BytesIO()
            downloader = MediaIoBaseDownload(buffer, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()

            buffer.seek(0)
            indice_backup = json.loads(buffer.read().decode('utf-8'))

            # Obtiene el file_id del índice actual para sobreescribirlo
            _, index_file_id = self.dm.leer_indice()
            self.dm.escribir_indice(indice_backup, index_file_id)

            print(f"  ✓ Índice restaurado desde backup")
            return True, len(indice_backup.get('momentos', []))

        except Exception as e:
            return False, str(e)

    # ─── EXPORTAR LEGADO COMPLETO ───────────────────────────────

    def exportar_legado(self, ruta_destino, callback_progreso=None):
        """
        Exporta el legado completo a un archivo .zip portable.
        Incluye: índice JSON + transcripciones + audios locales + resumen HTML.
        """
        try:
            indice, _ = self.dm.leer_indice()
            nombre_usuario = indice.get('owner', {}).get('name', 'mi_legado')
            fecha = datetime.now().strftime('%Y-%m-%d')
            nombre_zip = f"Essenz_{nombre_usuario}_{fecha}.zip"
            ruta_zip = os.path.join(ruta_destino, nombre_zip)

            momentos = indice.get('momentos', [])
            total = len(momentos)

            with zipfile.ZipFile(ruta_zip, 'w', zipfile.ZIP_DEFLATED) as zf:

                # 1. El índice completo
                zf.writestr(
                    'legado_index.json',
                    json.dumps(indice, ensure_ascii=False, indent=2)
                )

                # 2. Transcripciones como archivos .txt individuales
                os.makedirs('audios_locales', exist_ok=True)
                for i, momento in enumerate(momentos):
                    if callback_progreso:
                        callback_progreso(i + 1, total, momento.get('titulo', ''))

                    # Busca transcripción local
                    for audio_path in momento.get('archivos', {}).get('audios', []):
                        txt_path = audio_path.replace('.wav', '_transcripcion.txt')
                        if os.path.exists(txt_path):
                            zf.write(txt_path, f"transcripciones/{os.path.basename(txt_path)}")

                    # Guarda también la transcripción del JSON
                    transcripcion = momento.get('transcripcion', '') or momento.get('texto_libre', '')
                    if transcripcion:
                        nombre_txt = f"transcripciones/{momento['id']}.txt"
                        contenido = f"# {momento.get('titulo', '')}\n"
                        contenido += f"Fecha: {momento.get('fecha', '')}\n"
                        contenido += f"Lugar: {momento.get('lugar', {}).get('texto', '')}\n\n"
                        contenido += transcripcion
                        zf.writestr(nombre_txt, contenido)

                # 3. Resumen HTML legible sin app
                html = self._generar_html_resumen(indice)
                zf.writestr('mi_legado.html', html)

                # 4. README de recuperación
                zf.writestr('COMO_RECUPERAR.txt', self._generar_readme())

            tamaño_mb = os.path.getsize(ruta_zip) / (1024 * 1024)
            print(f"  ✓ Legado exportado: {nombre_zip} ({tamaño_mb:.1f} MB)")
            return True, ruta_zip

        except Exception as e:
            return False, str(e)

    def _generar_html_resumen(self, indice):
        """Genera un HTML estático con todos los recuerdos — funciona sin app ni internet."""
        owner = indice.get('owner', {})
        nombre = owner.get('name', 'Mi Legado')
        momentos = indice.get('momentos', [])

        cards_html = ""
        for m in sorted(momentos, key=lambda x: x.get('fecha', ''), reverse=True):
            transcripcion = m.get('transcripcion', '') or m.get('texto_libre', '') or ''
            preview = transcripcion[:300] + "..." if len(transcripcion) > 300 else transcripcion
            tags_html = "".join(
                f'<span class="tag">{t}</span>' for t in m.get('tags', []))

            cards_html += f"""
            <div class="card">
                <div class="card-date">{m.get('fecha', '')} · {m.get('lugar', {}).get('texto', '') or '—'}</div>
                <div class="card-title">{m.get('titulo', 'Sin título')}</div>
                <div class="card-text">{preview}</div>
                <div class="card-tags">{tags_html}</div>
            </div>"""

        return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>El legado de {nombre}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: Georgia, serif; background: #fafaf8; color: #2c2c2c; padding: 40px 20px; }}
  .header {{ text-align: center; margin-bottom: 48px; padding-bottom: 32px; border-bottom: 1px solid #e0e0e0; }}
  .header h1 {{ font-size: 2.4em; font-weight: normal; margin-bottom: 8px; }}
  .header p {{ color: #888; font-size: 1.1em; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 24px; max-width: 1200px; margin: 0 auto; }}
  .card {{ background: white; border-radius: 12px; padding: 24px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }}
  .card-date {{ font-size: 0.85em; color: #999; margin-bottom: 8px; }}
  .card-title {{ font-size: 1.2em; font-weight: 600; margin-bottom: 12px; color: #1a1a1a; }}
  .card-text {{ font-size: 0.95em; line-height: 1.7; color: #555; margin-bottom: 14px; }}
  .card-tags {{ display: flex; gap: 6px; flex-wrap: wrap; }}
  .tag {{ background: #f0f0f0; color: #666; font-size: 0.75em; padding: 3px 10px; border-radius: 20px; }}
  .footer {{ text-align: center; margin-top: 60px; color: #bbb; font-size: 0.85em; }}
</style>
</head>
<body>
<div class="header">
  <h1>El legado de {nombre}</h1>
  <p>{len(momentos)} recuerdo(s) · Exportado el {datetime.now().strftime('%d de %B de %Y')}</p>
</div>
<div class="grid">{cards_html}</div>
<div class="footer">
  <p>Generado por Essenz · Este archivo funciona sin internet ni aplicaciones adicionales.</p>
</div>
</body>
</html>"""

    def _generar_readme(self):
        return """CÓMO RECUPERAR TU LEGADO DE ESSENZ
====================================

Este archivo ZIP contiene una copia completa de tu legado.

CONTENIDO:
- legado_index.json  → El índice completo con todos tus recuerdos
- transcripciones/   → Textos de cada recuerdo grabado
- mi_legado.html     → Versión visual que puedes abrir en cualquier navegador
- COMO_RECUPERAR.txt → Este archivo

CÓMO RECUPERAR:
1. Descarga e instala Essenz desde la página web
2. Al abrir por primera vez, Essenz detectará automáticamente
   tu legado existente en Google Drive
3. Si no lo detecta: ve a Ajustes → Recuperar legado → 
   selecciona legado_index.json de este ZIP

TU LEGADO TAMBIÉN ESTÁ EN GOOGLE DRIVE:
Aunque pierdas este ZIP, tus recuerdos siguen en:
Mi Drive → Mi Legado → _sistema → legado_index.json

SOPORTE:
Si necesitas ayuda escríbenos a soporte@essenz.app

Con cariño,
El equipo de Essenz
"""