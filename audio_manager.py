"""
Mi Legado — audio_manager.py
Graba audio del micrófono y lo transcribe con Whisper.
"""

import os
import threading
from datetime import datetime

# Configuración de grabación
SAMPLE_RATE = 16000  # Whisper funciona mejor con 16kHz
CHANNELS = 1         # Mono es suficiente

class AudioManager:
    def __init__(self):
        self.grabando = False
        self.frames = []
        self.modelo_whisper = None
        print("  ℹ️  AudioManager listo")

    def cargar_whisper(self):
        """Carga el modelo Faster-Whisper (solo la primera vez, luego queda en memoria)."""
        if self.modelo_whisper is None:
            print("  ⏳ Cargando modelo Faster-Whisper (solo esta vez)...")
            from faster_whisper import WhisperModel
            # "small" en CPU con cómputo int8 = rápido y liviano en RAM
            self.modelo_whisper = WhisperModel("small", device="cpu", compute_type="int8")
            print("  ✓ Faster-Whisper listo")
        return self.modelo_whisper

    # ─── GRABACIÓN ──────────────────────────────────────────────

    def iniciar_grabacion(self):
        """Inicia la grabación del micrófono en un hilo separado."""
        self.frames = []
        self.grabando = True
        print("  🎙️  Grabando... (llama a detener_grabacion() para parar)")

        def _grabar():
            import sounddevice as sd
            with sd.InputStream(samplerate=SAMPLE_RATE, channels=CHANNELS, dtype='float32') as stream:
                while self.grabando:
                    chunk, _ = stream.read(1024)
                    self.frames.append(chunk)

        self.hilo = threading.Thread(target=_grabar, daemon=True)
        self.hilo.start()

    def detener_grabacion(self, ruta_archivo):
        """Detiene la grabación y guarda el audio en un archivo .wav."""
        self.grabando = False
        self.hilo.join(timeout=2)

        if not self.frames:
            print("  ⚠️  No se grabó audio")
            return None

        import numpy as np
        import soundfile as sf
        audio = np.concatenate(self.frames, axis=0)
        os.makedirs(os.path.dirname(ruta_archivo), exist_ok=True)
        sf.write(ruta_archivo, audio, SAMPLE_RATE)

        duracion = len(audio) / SAMPLE_RATE
        print(f"  ✓ Audio guardado: {ruta_archivo} ({duracion:.1f} segundos)")
        return ruta_archivo

    # ─── TRANSCRIPCIÓN ──────────────────────────────────────────

    def transcribir(self, ruta_audio):
        """Transcribe un archivo de audio a texto usando Faster-Whisper."""
        if not os.path.exists(ruta_audio):
            raise FileNotFoundError(f"No se encuentra el audio: {ruta_audio}")

        modelo = self.cargar_whisper()
        print(f"  ⏳ Transcribiendo {ruta_audio}...")

        # Faster-Whisper devuelve un generador de segmentos, no un texto directo
        segmentos, info = modelo.transcribe(
            ruta_audio,
            language="es",
            task="transcribe"
        )

        texto = " ".join(segmento.text.strip() for segmento in segmentos)
        texto = texto.strip()

        print(f"  ✓ Transcripción completa ({len(texto)} caracteres)")
        return texto

    # ─── GUARDAR TRANSCRIPCIÓN ──────────────────────────────────

    def guardar_transcripcion(self, texto, ruta_txt):
        """Guarda la transcripción en un archivo .txt."""
        os.makedirs(os.path.dirname(ruta_txt), exist_ok=True)
        with open(ruta_txt, 'w', encoding='utf-8') as f:
            f.write(texto)
        print(f"  ✓ Transcripción guardada: {ruta_txt}")

    # ─── TEXTO A VOZ ────────────────────────────────────────────

    def hablar(self, texto, callback_terminado=None):
        """Lee el texto en voz alta usando el motor de voz de Windows."""

        def _hablar():
            import pyttsx3
            motor = pyttsx3.init()
            motor.setProperty('rate', 165)    # velocidad de habla, un poco más lenta = más cálida
            motor.setProperty('volume', 0.9)

            # Intenta usar una voz en español si está disponible
            voces = motor.getProperty('voices')
            for voz in voces:
                if 'spanish' in voz.name.lower() or 'español' in voz.name.lower() or 'es-' in voz.id.lower():
                    motor.setProperty('voice', voz.id)
                    break

            motor.say(texto)
            motor.runAndWait()

            if callback_terminado:
                callback_terminado()

        threading.Thread(target=_hablar, daemon=True).start()