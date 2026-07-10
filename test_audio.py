"""
Mi Legado — test_audio.py
Prueba completa: graba, transcribe, y guarda en el índice.
"""

import time
import os
from audio_manager import AudioManager
from drive_manager import DriveManager

def main():
    print("\n🌟 Mi Legado — Prueba de audio y transcripción")
    print("=" * 40)

    am = AudioManager()
    dm = DriveManager()

    # ─── PASO 1: GRABAR ─────────────────────────────────────────
    print("\n📍 PASO 1: Vamos a grabar un recuerdo")
    print("Cuando presiones ENTER comenzará la grabación.")
    print("Habla con naturalidad — cuenta algo que recuerdes.")
    print("Presiona ENTER de nuevo para detener.\n")

    titulo = input("Título de este recuerdo: ").strip()
    fecha  = input("Fecha (YYYY-MM-DD, ej: 1985-12-24): ").strip()
    lugar  = input("Lugar (ej: Bogotá, Colombia): ").strip()

    # Genera ruta local para el audio
    timestamp = time.strftime('%Y%m%d_%H%M%S')
    carpeta_audio = os.path.join("audios_locales", timestamp[:4])
    ruta_audio = os.path.join(carpeta_audio, f"mom_{timestamp}.wav")
    ruta_txt   = os.path.join(carpeta_audio, f"mom_{timestamp}_transcripcion.txt")

    input("\n▶️  Presiona ENTER para comenzar a grabar...")
    am.iniciar_grabacion()

    input("⏹️  Presiona ENTER para detener la grabación...")
    am.detener_grabacion(ruta_audio)

    # ─── PASO 2: TRANSCRIBIR ────────────────────────────────────
    print("\n📍 PASO 2: Transcribiendo con Whisper...")
    texto = am.transcribir(ruta_audio)
    am.guardar_transcripcion(texto, ruta_txt)

    print(f"\n💬 Texto transcrito:\n")
    print(f"  \"{texto}\"\n")

    # ─── PASO 3: GUARDAR EN ÍNDICE ──────────────────────────────
    print("📍 PASO 3: Guardando en tu legado en Drive...")
    momento_id = dm.agregar_momento(
        titulo=titulo,
        fecha=fecha,
        lugar=lugar,
        texto_libre=texto  # La transcripción va como texto del recuerdo
    )

    # Actualiza el momento con la ruta del audio
    indice, file_id = dm.leer_indice()
    for m in indice['momentos']:
        if m['id'] == momento_id:
            m['archivos']['audios'].append(ruta_audio)
            m['transcripcion'] = texto
            break
    dm.escribir_indice(indice, file_id)

    print("\n" + "=" * 40)
    print(f"✅ Recuerdo guardado: '{titulo}'")
    print(f"   Audio:         {ruta_audio}")
    print(f"   Transcripción: {ruta_txt}")
    print(f"   En Drive:      legado_index.json actualizado")
    print("\nMañana el gemelo digital podrá contarle esto a tu familia.\n")

if __name__ == "__main__":
    main()