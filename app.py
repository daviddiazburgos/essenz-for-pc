"""
Mi Legado — app.py
Interfaz principal con soporte de fotos.
"""

import customtkinter as ctk
from datetime import datetime
import threading
import os
import urllib.request
import io
from PIL import Image, ImageTk
from audio_manager import AudioManager
from tkinter import filedialog
from activacion import GestorActivacion

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
    print("  ✓ pillow_heif registrado exitosamente para imágenes HEIC/HEIF")
except Exception as e:
    print(f"  ⚠️ pillow_heif no disponible: {e}")

FILETYPES_IMAGENES = [
    ("Imágenes (JPG, PNG, HEIC, WEBP, TIFF, AVIF, BMP, GIF)", "*.jpg *.jpeg *.png *.gif *.bmp *.webp *.heic *.heif *.avif *.tiff *.tif *.ico *.ppm *.pgm *.svg"),
    ("Todos los archivos", "*.*")
]
FILETYPES_VIDEOS = [
    ("Videos (MP4, MOV, AVI, MKV, WEBM, 3GP, FLV, WMV)", "*.mp4 *.mov *.avi *.mkv *.webm *.m4v *.3gp *.flv *.wmv"),
    ("Todos los archivos", "*.*")
]
FILETYPES_AUDIOS = [
    ("Audios (MP3, M4A, WAV, AAC, FLAC, OGG, WMA, OPUS)", "*.wav *.mp3 *.m4a *.aac *.flac *.ogg *.wma *.opus"),
    ("Todos los archivos", "*.*")
]


PREGUNTAS_GUIA = [
    # Maternidad y Dulce Espera
    "¿Cómo nos enteramos de tu llegada y qué sentí en ese primer instante?",
    "¿Qué canciones o sonidos te poníamos en la pancita cuando estabas en el vientre?",
    "¿Por qué elegimos tu nombre y qué significa para nuestra familia?",
    "¿Qué deseos y consejos tengo para ti cuando cumplas la mayoría de edad?",
    "¿Quién era yo y cómo era el mundo justo antes de que nacieras?",
    # Raíces, Infancia y Juventud
    "¿Quiénes están en esta foto y qué relación tenías con ellos?",
    "¿Cómo era la casa donde creciste y qué recuerdas de tus tardes de juego?",
    "¿Cuál fue tu primer trabajo y qué hiciste con tu primer sueldo?",
    "¿Cómo conociste al amor de tu vida y cómo fueron sus primeras salidas?",
    "¿Cuál ha sido el viaje o aventura que más te marcó en la vida?",
    # Sabiduría y Reflexiones
    "¿Qué música o sonidos recuerdas con más cariño de esa época?",
    "¿Qué fue lo que más te sorprendió ese día?",
    "Si pudieras volver a ese segundo exacto, ¿qué revivirías con más emoción?",
    "¿Cuál ha sido la lección más valiosa que la vida te ha enseñado hasta hoy?",
    "¿Qué consejo le darías a tus hijos o nietos para cuando tengan un día difícil?",
    "¿Qué le dirías hoy a la persona que eras en ese momento?",
    "¿Qué cambió para siempre en tu vida después de este momento?",
]

# Paleta de colores Essenz (Marca e identidad visual)
COLOR_CREMA = "#FAF6F0"           # Fondo principal claro/cálido
COLOR_SIDEBAR = "#F3EDE6"         # Fondo del Sidebar
COLOR_SIDEBAR_SELECTED = "#E6DFD5" # Botón del sidebar seleccionado o hover activo
COLOR_TEXTO_MARRON = "#2C221E"    # Color de texto principal (Marrón café)
COLOR_TERRACOTA = "#C05C46"       # Botones de acción principales (Guardar, etc.)
COLOR_TERRACOTA_HOVER = "#A54C37" # Hover de Terracota
COLOR_ORO = "#D1A153"             # Botones de acciones secundarias (Preguntar, etc.)
COLOR_ORO_HOVER = "#B2873E"       # Hover de Oro viejo

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class MiLegadoApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Mi Legado")
        self.geometry("960x660")
        self.minsize(800, 560)
        self.configure(fg_color=COLOR_CREMA)

        self.dm = None
        self.am = AudioManager()
        self.gemelo = None
        self.historial_chat = []
        self.gestor = GestorActivacion()
        self._ultima_respuesta_gemelo = None
        self.grabando = False
        self._ruta_audio = None
        self._fotos_pendientes = []   # rutas locales antes de guardar
        self._foto_labels = []        # referencias para no perder imágenes en memoria

        self._build_sidebar()
        self._build_main()
        self._conectar_drive()

    # ─── SIDEBAR ────────────────────────────────────────────────

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0, fg_color=COLOR_SIDEBAR)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(
            self.sidebar,
            text="❤️ Mi Legado",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLOR_TEXTO_MARRON
        ).pack(pady=(24, 20), padx=16)

        self.nav_buttons = {}
        nav_items = [
            ("🏠  Inicio",               "inicio"),
            ("➕  Nuevo recuerdo",        "nuevo"),
            ("💬  Hablar con el gemelo",  "gemelo"),
            ("📚  Mis recuerdos",         "recuerdos"),
        ]
        for label, vista in nav_items:
            btn = ctk.CTkButton(
                self.sidebar, text=label, anchor="w",
                fg_color="transparent",
                text_color=COLOR_TEXTO_MARRON,
                hover_color=COLOR_SIDEBAR_SELECTED,
                height=36,
                command=lambda v=vista: self._mostrar_vista(v)
            )
            btn.pack(fill="x", padx=8, pady=2)
            self.nav_buttons[vista] = btn
            
        self.lbl_prueba = ctk.CTkLabel(
                    self.sidebar,
                    text="",
                    font=ctk.CTkFont(size=12, weight="bold"),
                    text_color=COLOR_TEXTO_MARRON,
                    wraplength=180,
                    justify="center",
                    cursor="hand2"
        )
        self.lbl_prueba.pack(side="bottom", pady=(0, 6), padx=8)
        self.lbl_prueba.bind("<Button-1>", lambda e: self._mostrar_activacion("manual"))

        self.lbl_estado = ctk.CTkLabel(
            self.sidebar, text="⏳ Conectando...",
            font=ctk.CTkFont(size=11), text_color="gray"
        )
        self.lbl_estado.pack(side="bottom", pady=(0, 8))

        self.lbl_prueba = ctk.CTkLabel(
            self.sidebar,
            text="",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_TEXTO_MARRON,
            wraplength=180,
            justify="center",
            cursor="hand2"
        )
        self.lbl_prueba.pack(side="bottom", pady=(0, 6), padx=8)
        self.lbl_prueba.bind("<Button-1>", lambda e: self._mostrar_activacion("manual"))

        self.btn_backup_sidebar = ctk.CTkButton(
            self.sidebar,
            text="🛡️  Proteger legado",
            anchor="w",
            fg_color="transparent",
            text_color=COLOR_TEXTO_MARRON,
            hover_color=COLOR_SIDEBAR_SELECTED,
            height=36,
            state="disabled",
            command=self._abrir_backup
        )
        self.btn_backup_sidebar.pack(side="bottom", fill="x", padx=8, pady=(0, 2))

    # ─── MAIN ───────────────────────────────────────────────────

    def _build_main(self):
        self.main = ctk.CTkFrame(self, corner_radius=0, fg_color=COLOR_CREMA)
        self.main.pack(side="right", fill="both", expand=True)

        self.vistas = {}
        self.vistas["inicio"]    = self._build_vista_inicio()
        self.vistas["nuevo"]     = self._build_vista_nuevo()
        self.vistas["gemelo"]    = self._build_vista_gemelo()
        self.vistas["recuerdos"] = self._build_vista_recuerdos()

        self._mostrar_vista("inicio")

    def _mostrar_vista(self, nombre):
        for v in self.vistas.values():
            v.pack_forget()
        self.vistas[nombre].pack(fill="both", expand=True, padx=20, pady=20)
        for k, btn in self.nav_buttons.items():
            btn.configure(fg_color=(COLOR_SIDEBAR_SELECTED if k == nombre else "transparent"))
        if nombre == "recuerdos" and self.dm:
            self._cargar_recuerdos()

    # ─── VISTA INICIO ───────────────────────────────────────────

    def _build_vista_inicio(self):
        frame = ctk.CTkFrame(self.main, fg_color="transparent")

        ctk.CTkLabel(frame, text="Buenos días",
                     font=ctk.CTkFont(size=24, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON).pack(anchor="w", pady=(0,4))

        self.lbl_subtitulo = ctk.CTkLabel(
            frame, text="Conectando con tu legado...",
            font=ctk.CTkFont(size=13), text_color=COLOR_TEXTO_MARRON
        )
        self.lbl_subtitulo.pack(anchor="w", pady=(0,24))

        stats_frame = ctk.CTkFrame(frame, fg_color="transparent")
        stats_frame.pack(fill="x", pady=(0,24))

        self.stat_momentos     = self._stat_card(stats_frame, "0", "Recuerdos")
        self.stat_momentos.pack(side="left", padx=(0,10))
        self.stat_audios       = self._stat_card(stats_frame, "0", "Fotos guardadas")
        self.stat_audios.pack(side="left", padx=(0,10))
        self.stat_conocimientos= self._stat_card(stats_frame, "0", "Conocimientos")
        self.stat_conocimientos.pack(side="left")

        ctk.CTkLabel(frame, text="Pregúntale a tu gemelo",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON).pack(anchor="w", pady=(0,8))

        quick = ctk.CTkFrame(frame, fg_color=COLOR_SIDEBAR)
        quick.pack(fill="x", pady=(0,20))
        self.entry_quick = ctk.CTkEntry(
            quick, placeholder_text="¿Cómo fue el viaje a...?", height=40,
            fg_color=COLOR_CREMA, text_color=COLOR_TEXTO_MARRON, border_color=COLOR_SIDEBAR_SELECTED)
        self.entry_quick.pack(side="left", fill="x", expand=True, padx=(12,8), pady=12)
        self.entry_quick.bind("<Return>", self._quick_pregunta)
        ctk.CTkButton(quick, text="Preguntar", width=90, height=40,
                      fg_color=COLOR_ORO, hover_color=COLOR_ORO_HOVER, text_color="#FFFFFF",
                      command=self._quick_pregunta).pack(side="right", padx=(0,12), pady=12)

        ctk.CTkButton(frame, text="➕  Agregar nuevo recuerdo", height=44,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      fg_color=COLOR_TERRACOTA, hover_color=COLOR_TERRACOTA_HOVER, text_color="#FFFFFF",
                      command=lambda: self._mostrar_vista("nuevo")).pack(fill="x")
        return frame

    def _stat_card(self, parent, valor, etiqueta):
        card = ctk.CTkFrame(parent, width=140, height=80, fg_color=COLOR_SIDEBAR)
        card.pack_propagate(False)
        ctk.CTkLabel(card, text=valor,
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON).pack(pady=(14,0))
        ctk.CTkLabel(card, text=etiqueta,
                     font=ctk.CTkFont(size=11), text_color=COLOR_TEXTO_MARRON).pack()
        return card

    # ─── VISTA NUEVO RECUERDO ───────────────────────────────────

    def _build_vista_nuevo(self):
        frame_exterior = ctk.CTkFrame(self.main, fg_color="transparent")
        frame = ctk.CTkScrollableFrame(frame_exterior, fg_color="transparent")
        frame.pack(fill="both", expand=True)

        ctk.CTkLabel(frame, text="Nuevo recuerdo",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON).pack(anchor="w", pady=(0,4))
        ctk.CTkLabel(frame, text="Cuéntalo como si se lo contaras a un amigo.",
                     font=ctk.CTkFont(size=13), text_color=COLOR_TEXTO_MARRON).pack(anchor="w", pady=(0,16))

        # Campos
        campos = ctk.CTkFrame(frame, fg_color=COLOR_SIDEBAR)
        campos.pack(fill="x", pady=(0,12))

        ctk.CTkLabel(campos, text="Título", font=ctk.CTkFont(size=12), text_color=COLOR_TEXTO_MARRON).grid(
            row=0, column=0, sticky="w", padx=12, pady=(12,2))
        self.entry_titulo = ctk.CTkEntry(
            campos, placeholder_text="Ej: Primer día en Lisboa", height=36,
            fg_color=COLOR_CREMA, text_color=COLOR_TEXTO_MARRON, border_color=COLOR_SIDEBAR_SELECTED)
        self.entry_titulo.grid(row=1, column=0, sticky="ew", padx=12, pady=(0,8))

        ctk.CTkLabel(campos, text="Fecha", font=ctk.CTkFont(size=12), text_color=COLOR_TEXTO_MARRON).grid(
            row=0, column=1, sticky="w", padx=12, pady=(12,2))
        self.entry_fecha = ctk.CTkEntry(
            campos, placeholder_text="YYYY-MM-DD", height=36,
            fg_color=COLOR_CREMA, text_color=COLOR_TEXTO_MARRON, border_color=COLOR_SIDEBAR_SELECTED)
        self.entry_fecha.grid(row=1, column=1, sticky="ew", padx=12, pady=(0,8))
        self.entry_fecha.insert(0, datetime.now().strftime("%Y-%m-%d"))

        ctk.CTkLabel(campos, text="Lugar", font=ctk.CTkFont(size=12), text_color=COLOR_TEXTO_MARRON).grid(
            row=2, column=0, sticky="w", padx=12, pady=(4,2))
        self.entry_lugar = ctk.CTkEntry(
            campos, placeholder_text="Ej: Bogotá, Colombia", height=36,
            fg_color=COLOR_CREMA, text_color=COLOR_TEXTO_MARRON, border_color=COLOR_SIDEBAR_SELECTED)
        self.entry_lugar.grid(row=3, column=0, columnspan=2, sticky="ew", padx=12, pady=(0,12))

        campos.grid_columnconfigure(0, weight=1)
        campos.grid_columnconfigure(1, weight=1)

        # Fotos y Videos
        fotos_frame = ctk.CTkFrame(frame, fg_color=COLOR_SIDEBAR)
        fotos_frame.pack(fill="x", pady=(0,12))

        ctk.CTkLabel(fotos_frame, text="🖼️ / 🎬  Fotos y Videos",
                     font=ctk.CTkFont(size=13, weight="bold"), text_color=COLOR_TEXTO_MARRON).pack(anchor="w", padx=12, pady=(12,4))

        self.fotos_strip = ctk.CTkFrame(fotos_frame, fg_color="transparent", height=90)
        self.fotos_strip.pack(fill="x", padx=12, pady=(0,8))
        self.fotos_strip.pack_propagate(False)

        botones_fotos = ctk.CTkFrame(fotos_frame, fg_color="transparent")
        botones_fotos.pack(anchor="w", padx=12, pady=(0,12))

        ctk.CTkButton(
            botones_fotos,
            text="📷 Seleccionar fotos (HEIC, JPG, PNG...)",
            width=220, height=32,
            fg_color="transparent", border_width=1,
            text_color=COLOR_TEXTO_MARRON,
            border_color=COLOR_SIDEBAR_SELECTED,
            hover_color=COLOR_SIDEBAR_SELECTED,
            command=self._seleccionar_fotos
        ).pack(side="left", padx=(0,6))

        ctk.CTkButton(
            botones_fotos,
            text="🎬 Seleccionar videos (MP4, MOV...)",
            width=210, height=32,
            fg_color="transparent", border_width=1,
            text_color=COLOR_TEXTO_MARRON,
            border_color=COLOR_SIDEBAR_SELECTED,
            hover_color=COLOR_SIDEBAR_SELECTED,
            command=self._seleccionar_videos
        ).pack(side="left")

        # Sección de audio con pregunta guía e instrucciones claras
        audio_frame = ctk.CTkFrame(frame, fg_color=COLOR_SIDEBAR)
        audio_frame.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(audio_frame, text="🎙️  Audio y Voz",
                     font=ctk.CTkFont(size=13, weight="bold"), text_color=COLOR_TEXTO_MARRON).pack(anchor="w", padx=12, pady=(12,2))

        lbl_guia_audio = ctk.CTkLabel(
            audio_frame,
            text="💡 Instrucción: Presiona ⏺ Grabar para hablar o 📁 Seleccionar audio de PC (.mp3, .m4a, .wav). Al presionar ⏹ Detener o adjuntar el archivo, la transcripción se iniciará automáticamente en tiempo real.",
            font=ctk.CTkFont(size=11, slant="italic"),
            text_color="gray30",
            wraplength=640,
            justify="left"
        )
        lbl_guia_audio.pack(anchor="w", padx=12, pady=(0, 8))

        # Caja de la pregunta guía
        self.guia_frame = ctk.CTkFrame(audio_frame, fg_color=COLOR_CREMA, border_width=1, border_color=COLOR_SIDEBAR_SELECTED)
        self.guia_frame.pack(fill="x", padx=12, pady=(0,10))

        self.lbl_pregunta_guia = ctk.CTkLabel(
            self.guia_frame,
            text="💡  ¿No sabes qué contar? Pide una pregunta para inspirarte.",
            font=ctk.CTkFont(size=12, slant="italic"),
            text_color=COLOR_TEXTO_MARRON,
            wraplength=480,
            justify="left"
        )
        self.lbl_pregunta_guia.pack(side="left", padx=12, pady=10, fill="x", expand=True)

        ctk.CTkButton(
            self.guia_frame,
            text="🎲 Inspírame",
            width=110,
            height=30,
            fg_color="transparent",
            border_width=1,
            text_color=COLOR_TEXTO_MARRON,
            border_color=COLOR_SIDEBAR_SELECTED,
            hover_color=COLOR_SIDEBAR_SELECTED,
            font=ctk.CTkFont(size=11),
            command=self._nueva_pregunta_guia
        ).pack(side="right", padx=12, pady=10)

        botones_audio = ctk.CTkFrame(audio_frame, fg_color="transparent")
        botones_audio.pack(fill="x", padx=12, pady=(0,12))

        self.btn_grabar = ctk.CTkButton(
            botones_audio, text="⏺  Grabar",
            fg_color="#e53935", hover_color="#c62828",
            width=110, height=36,
            command=self._toggle_grabacion
        )
        self.btn_grabar.pack(side="left", padx=(0,8))

        ctk.CTkButton(
            botones_audio, text="📁  Seleccionar audio",
            fg_color="transparent", border_width=1,
            text_color=COLOR_TEXTO_MARRON,
            border_color=COLOR_SIDEBAR_SELECTED,
            hover_color=COLOR_SIDEBAR_SELECTED,
            width=160, height=36,
            command=self._seleccionar_audio_archivo
        ).pack(side="left", padx=(0,10))

        self.lbl_timer = ctk.CTkLabel(
            botones_audio, text="0:00",
            font=ctk.CTkFont(size=16, weight="bold"), text_color=COLOR_TEXTO_MARRON
        )
        self.lbl_timer.pack(side="left", padx=(0,10))

        self.lbl_audio_estado = ctk.CTkLabel(
            botones_audio, text="Listo para grabar o cargar",
            font=ctk.CTkFont(size=11), text_color=COLOR_TEXTO_MARRON
        )
        self.lbl_audio_estado.pack(side="left")


        # Texto libre
        ctk.CTkLabel(frame, text="O escribe aquí (opcional)",
                     font=ctk.CTkFont(size=12), text_color=COLOR_TEXTO_MARRON).pack(anchor="w", pady=(0,4))
        self.txt_libre = ctk.CTkTextbox(
            frame, height=70, fg_color=COLOR_CREMA, text_color=COLOR_TEXTO_MARRON,
            border_width=1, border_color=COLOR_SIDEBAR_SELECTED)
        self.txt_libre.pack(fill="x", pady=(0,12))

        # Guardar
        self.btn_guardar = ctk.CTkButton(
            frame, text="💾  Guardar recuerdo",
            height=44, font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=COLOR_TERRACOTA, hover_color=COLOR_TERRACOTA_HOVER, text_color="#FFFFFF",
            command=self._guardar_recuerdo
        )
        self.btn_guardar.pack(fill="x")

        self.lbl_guardar_estado = ctk.CTkLabel(
            frame, text="", font=ctk.CTkFont(size=11), text_color=COLOR_TEXTO_MARRON)
        self.lbl_guardar_estado.pack(pady=(6,0))

        return frame_exterior

    # ─── VISTA GEMELO ───────────────────────────────────────────

    def _build_vista_gemelo(self):
        frame = ctk.CTkFrame(self.main, fg_color="transparent")

        ctk.CTkLabel(frame, text="Conversar con tu gemelo",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON).pack(anchor="w", pady=(0,4))
        ctk.CTkLabel(frame, text="Habla como tú. Responde como tú.",
                     font=ctk.CTkFont(size=13), text_color=COLOR_TEXTO_MARRON).pack(anchor="w", pady=(0,16))

        self.chat_box = ctk.CTkTextbox(
            frame, font=ctk.CTkFont(size=13), wrap="word", state="disabled",
            fg_color=COLOR_SIDEBAR, text_color=COLOR_TEXTO_MARRON,
            border_width=1, border_color=COLOR_SIDEBAR_SELECTED)
        self.chat_box.pack(fill="both", expand=True, pady=(0,12))

        input_frame = ctk.CTkFrame(frame, fg_color="transparent")
        input_frame.pack(fill="x")

        self.entry_chat = ctk.CTkEntry(
            input_frame, placeholder_text="Escribe tu pregunta...", height=42,
            fg_color=COLOR_CREMA, text_color=COLOR_TEXTO_MARRON, border_color=COLOR_SIDEBAR_SELECTED)
        self.entry_chat.pack(side="left", fill="x", expand=True, padx=(0,10))
        self.entry_chat.bind("<Return>", self._enviar_mensaje)

        self.btn_escuchar = ctk.CTkButton(
            input_frame, text="🔊 Escuchar",
            width=100, height=42,
            fg_color="transparent", border_width=1,
            text_color=COLOR_TEXTO_MARRON,
            border_color=COLOR_SIDEBAR_SELECTED,
            hover_color=COLOR_SIDEBAR_SELECTED,
            command=self._escuchar_respuesta
        )
        self.btn_escuchar.pack(side="right", padx=(0,8))

        self.btn_enviar = ctk.CTkButton(
            input_frame, text="Enviar", width=80, height=42,
            fg_color=COLOR_TERRACOTA, hover_color=COLOR_TERRACOTA_HOVER, text_color="#FFFFFF",
            command=self._enviar_mensaje)
        self.btn_enviar.pack(side="right")

        sug_frame = ctk.CTkFrame(frame, fg_color="transparent")
        sug_frame.pack(fill="x", pady=(10,0))
        for s in ["¿Qué es Montero?", "¿Cuál es tu recuerdo favorito?", "Cuéntame de tu familia"]:
            ctk.CTkButton(
                sug_frame, text=s, height=28,
                fg_color="transparent", border_width=1,
                text_color=COLOR_TEXTO_MARRON,
                border_color=COLOR_SIDEBAR_SELECTED,
                hover_color=COLOR_SIDEBAR_SELECTED,
                font=ctk.CTkFont(size=11),
                command=lambda q=s: self._preguntar_sugerida(q)
            ).pack(side="left", padx=(0,6))

        return frame

    # ─── VISTA RECUERDOS ────────────────────────────────────────

    def _build_vista_recuerdos(self):
        frame = ctk.CTkFrame(self.main, fg_color="transparent")

        ctk.CTkLabel(frame, text="Mis recuerdos",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON).pack(anchor="w", pady=(0,16))

        self.lista_recuerdos = ctk.CTkScrollableFrame(frame, fg_color="transparent")
        self.lista_recuerdos.pack(fill="both", expand=True)

        return frame

    # ─── LÓGICA DRIVE ───────────────────────────────────────────

    def _conectar_drive(self):
        if not os.path.exists('config_local.json'):
            # Mostrar Onboarding si no se ha configurado la app
            self.lbl_estado.configure(text="✨ Configuración...", text_color="blue")
            self.after(100, self._mostrar_onboarding)
        else:
            def _run():
                try:
                    from drive_manager import DriveManager
                    from gemelo_digital import GemeloDigital
                    self.dm = DriveManager()
                    self.gemelo = GemeloDigital()
                    self.after(0, self._on_conectado)
                except Exception as e:
                    self.after(0, lambda: self.lbl_estado.configure(
                        text="❌ Error de conexión", text_color="red"))
            threading.Thread(target=_run, daemon=True).start()

    def _mostrar_onboarding(self):
        from ventana_onboarding import VentanaOnboarding
        onboarding = VentanaOnboarding(self, callback_completado=self._on_onboarding_completado)
        onboarding.focus()

    def _on_onboarding_completado(self):
        # Una vez completado el onboarding, ya existe config_local.json, por lo que podemos conectar
        self._conectar_drive()

    def _on_conectado(self):
        self.lbl_estado.configure(text="✓ Drive conectado", text_color="green")
        self.btn_backup_sidebar.configure(state="normal")
        self._actualizar_estado_licencia()
        self._actualizar_stats()
        self._cargar_recuerdos()
        # Backup automático silencioso
        threading.Thread(target=self._backup_silencioso, daemon=True).start()

    def _backup_silencioso(self):
        try:
            from backup_manager import BackupManager
            bm = BackupManager(self.dm)
            if bm.necesita_backup():
                bm.hacer_backup_automatico()
        except Exception:
            pass
        
    def _actualizar_stats(self):
        try:
            indice, _ = self.dm.leer_indice()
            momentos = indice.get('momentos', [])
            total_fotos = sum(len(m.get('archivos', {}).get('fotos', [])) for m in momentos)
            total_conocimientos = len(indice.get('conocimientos', []))
            nombre = indice['owner'].get('name', 'tú')

            self.lbl_subtitulo.configure(
                text=f"Tienes {len(momentos)} recuerdo(s) y {total_fotos} foto(s), {nombre}.")

            def _set(card, val):
                for w in card.winfo_children():
                    if isinstance(w, ctk.CTkLabel):
                        txt = w.cget("text")
                        if txt not in ["Recuerdos","Fotos guardadas","Conocimientos"]:
                            w.configure(text=str(val))
                            break

            _set(self.stat_momentos, len(momentos))
            _set(self.stat_audios, total_fotos)
            _set(self.stat_conocimientos, total_conocimientos)
        except Exception:
            pass

    def _cargar_recuerdos(self):
        try:
            indice, _ = self.dm.leer_indice()
            momentos = indice.get('momentos', [])

            for w in self.lista_recuerdos.winfo_children():
                w.destroy()
            self._foto_labels = []

            if not momentos:
                ctk.CTkLabel(
                    self.lista_recuerdos,
                    text="Aún no tienes recuerdos.\nAgrega tu primero con ➕",
                    text_color=COLOR_TEXTO_MARRON,
                    font=ctk.CTkFont(size=13, slant="italic")
                ).pack(pady=40)
                return

            for m in reversed(momentos):
                self._recuerdo_card(m)
        except Exception:
            pass

    def _recuerdo_card(self, momento):
        card = ctk.CTkFrame(self.lista_recuerdos, fg_color=COLOR_SIDEBAR, border_width=1, border_color=COLOR_SIDEBAR_SELECTED)
        card.pack(fill="x", pady=(0,10))

        # Encabezado
        ctk.CTkLabel(
            card, text=momento.get('titulo', 'Sin título'),
            font=ctk.CTkFont(size=13, weight="bold"), anchor="w",
            text_color=COLOR_TEXTO_MARRON
        ).pack(anchor="w", padx=12, pady=(10,2))

        meta = f"📅 {momento.get('fecha','')}   📍 {momento.get('lugar',{}).get('texto','') or '—'}"
        ctk.CTkLabel(
            card, text=meta,
            font=ctk.CTkFont(size=11), text_color=COLOR_TEXTO_MARRON, anchor="w"
        ).pack(anchor="w", padx=12)

        # Fotos en tira horizontal
        fotos = momento.get('archivos', {}).get('fotos', [])
        if fotos:
            tira = ctk.CTkFrame(card, fg_color="transparent")
            tira.pack(anchor="w", padx=12, pady=(8,4))
            threading.Thread(
                target=self._cargar_fotos_tira,
                args=(tira, fotos),
                daemon=True
            ).start()

        # Transcripción preview
        texto = momento.get('transcripcion','') or momento.get('texto_libre','') or ''
        if texto:
            preview = texto[:140] + "..." if len(texto) > 140 else texto
            ctk.CTkLabel(
                card, text=preview,
                font=ctk.CTkFont(size=11), text_color=COLOR_TEXTO_MARRON,
                anchor="w", wraplength=520, justify="left"
            ).pack(anchor="w", padx=12, pady=(4,4))

        # Botón agregar fotos a este momento
        btns = ctk.CTkFrame(card, fg_color="transparent")
        btns.pack(anchor="w", padx=12, pady=(0,10))

        ctk.CTkButton(
            btns, text="📷 Agregar fotos",
            height=26, width=120,
            fg_color="transparent", border_width=1,
            text_color=COLOR_TEXTO_MARRON,
            border_color=COLOR_SIDEBAR_SELECTED,
            hover_color=COLOR_SIDEBAR_SELECTED,
            font=ctk.CTkFont(size=11),
            command=lambda m=momento: self._agregar_fotos_a_momento(m)
        ).pack(side="left", padx=(0,8))

        ctk.CTkButton(
            btns, text="💬 Preguntarle al gemelo",
            height=26, width=160,
            fg_color="transparent", border_width=1,
            text_color=COLOR_TEXTO_MARRON,
            border_color=COLOR_SIDEBAR_SELECTED,
            hover_color=COLOR_SIDEBAR_SELECTED,
            font=ctk.CTkFont(size=11),
            command=lambda t=momento.get('titulo',''): self._preguntar_sobre(t)
        ).pack(side="left")

    def _cargar_fotos_tira(self, tira, fotos):
        """Descarga y muestra miniaturas de las fotos del recuerdo."""
        for foto in fotos[:5]:  # máximo 5 en la tira
            try:
                url = foto.get('url') if isinstance(foto, dict) else None
                if not url:
                    continue

                with urllib.request.urlopen(url, timeout=8) as resp:
                    datos = resp.read()

                img = Image.open(io.BytesIO(datos))
                img.thumbnail((80, 80))
                ctk_img = ctk.CTkImage(light_image=img, size=(80, 80))

                def _mostrar(imagen=ctk_img):
                    lbl = ctk.CTkLabel(tira, image=imagen, text="")
                    lbl.pack(side="left", padx=(0,6))
                    self._foto_labels.append(imagen)  # evita garbage collection

                self.after(0, _mostrar)

            except Exception:
                pass

    # ─── FOTOS Y VIDEOS ─────────────────────────────────────────

    def _seleccionar_fotos(self):
        """Abre el explorador para seleccionar fotos (incluyendo HEIC, PNG, WEBP, JPG, etc.)."""
        rutas = filedialog.askopenfilenames(
            title="Selecciona fotos",
            filetypes=FILETYPES_IMAGENES
        )
        if not rutas:
            return

        for r in rutas:
            if r not in self._fotos_pendientes:
                self._fotos_pendientes.append(r)

        self._actualizar_tira_multimedia()

    def _seleccionar_videos(self):
        """Abre el explorador para seleccionar videos (MP4, MOV, AVI, MKV, etc.)."""
        rutas = filedialog.askopenfilenames(
            title="Selecciona videos",
            filetypes=FILETYPES_VIDEOS
        )
        if not rutas:
            return

        for r in rutas:
            if r not in self._fotos_pendientes:
                self._fotos_pendientes.append(r)

        self._actualizar_tira_multimedia()

    def _actualizar_tira_multimedia(self):
        """Limpia y reconstruye las miniaturas locales o de Drive."""
        for w in self.fotos_strip.winfo_children():
            w.destroy()

        for item in self._fotos_pendientes[:6]:
            try:
                if isinstance(item, dict) and item.get('tipo') == 'drive':
                    url = f"https://drive.google.com/uc?id={item['file_id']}"
                    threading.Thread(
                        target=self._cargar_thumb_url,
                        args=(url,),
                        daemon=True
                    ).start()
                else:
                    ctk_img = self._crear_thumbnail_media(str(item))
                    lbl = ctk.CTkLabel(self.fotos_strip, image=ctk_img, text="")
                    lbl.pack(side="left", padx=(0, 6))
                    self._foto_labels.append(ctk_img)
            except Exception as e:
                print(f"Error mostrando miniatura {item}: {e}")

    def _crear_thumbnail_media(self, ruta):
        """Crea un CTkImage de 80x80 para cualquier formato de imagen (HEIC, JPG, WEBP) o video."""
        ext = os.path.splitext(ruta)[1].lower()
        ext_video = {'.mp4', '.mov', '.avi', '.mkv', '.webm', '.m4v', '.3gp', '.flv', '.wmv'}

        if ext in ext_video:
            try:
                import cv2
                cap = cv2.VideoCapture(ruta)
                ret, frame = cap.read()
                cap.release()
                if ret and frame is not None:
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(frame_rgb)
                    img.thumbnail((80, 80))
                    return ctk.CTkImage(light_image=img, size=(80, 80))
            except Exception as e:
                print(f"Error generando thumbnail de video ({ruta}): {e}")
            img = Image.new('RGB', (80, 80), color='#3A2E2B')
            return ctk.CTkImage(light_image=img, size=(80, 80))
        else:
            img = Image.open(ruta)
            img.thumbnail((80, 80))
            return ctk.CTkImage(light_image=img, size=(80, 80))

    def _seleccionar_fotos_drive(self):
        """Abre el selector de fotos de Drive (sin copiar nada)."""
        if not self.dm:
            return

        def _on_seleccion(fotos_seleccionadas):
            for foto in fotos_seleccionadas:
                self._fotos_pendientes.append({
                    'tipo': 'drive',
                    'file_id': foto['file_id'],
                    'nombre': foto['nombre']
                })

            for foto in fotos_seleccionadas:
                url = f"https://drive.google.com/uc?id={foto['file_id']}"
                threading.Thread(
                    target=self._cargar_thumb_url,
                    args=(url,),
                    daemon=True
                ).start()

            self.lbl_guardar_estado.configure(
                text=f"{len(self._fotos_pendientes)} elemento(s) de Drive seleccionados",
                text_color="gray"
            )

        SelectorDrive(self, self.dm, _on_seleccion)

    def _cargar_thumb_url(self, url):
        """Carga una miniatura desde URL y la agrega a la tira."""
        try:
            import urllib.request, io
            from PIL import Image
            with urllib.request.urlopen(url, timeout=8) as resp:
                datos = resp.read()
            img = Image.open(io.BytesIO(datos))
            img.thumbnail((80, 80))
            ctk_img = ctk.CTkImage(light_image=img, size=(80, 80))
            self._foto_labels.append(ctk_img)

            def _mostrar():
                lbl = ctk.CTkLabel(self.fotos_strip, image=ctk_img, text="")
                lbl.pack(side="left", padx=(0,6))
            self.after(0, _mostrar)
        except Exception:
            pass

    def _agregar_fotos_a_momento(self, momento):
        """Agrega fotos o videos a un momento ya guardado."""
        rutas = filedialog.askopenfilenames(
            title=f"Archivos para: {momento.get('titulo','')}",
            filetypes=FILETYPES_IMAGENES + FILETYPES_VIDEOS
        )
        if not rutas:
            return

        def _subir():
            for ruta in rutas:
                try:
                    file_id, url = self.dm.subir_foto(ruta, momento['id'])
                    self.dm.vincular_foto_a_momento(momento['id'], file_id, url)
                except Exception as e:
                    print(f"Error subiendo archivo: {e}")
            self.after(0, self._cargar_recuerdos)
            self.after(0, self._actualizar_stats)

        threading.Thread(target=_subir, daemon=True).start()

    # ─── GRABACIÓN Y AUDIO ──────────────────────────────────────

    def _nueva_pregunta_guia(self):
        """Muestra una pregunta aleatoria para inspirar al usuario."""
        import random
        pregunta = random.choice(PREGUNTAS_GUIA)
        self.lbl_pregunta_guia.configure(
            text=f"💭  {pregunta}",
            text_color=("gray10", "gray90")
        )

    def _seleccionar_audio_archivo(self):
        """Abre el explorador para seleccionar un archivo de audio local."""
        ruta = filedialog.askopenfilename(
            title="Selecciona un archivo de audio",
            filetypes=FILETYPES_AUDIOS
        )
        if not ruta:
            return

        self._ruta_audio = ruta
        nombre = os.path.basename(ruta)
        self.lbl_audio_estado.configure(
            text=f"Audio cargado: {nombre[:18]}... ✓",
            text_color="#C05C46"
        )
        self._iniciar_transcripcion_automatica(ruta)

    def _iniciar_transcripcion_automatica(self, ruta_audio):
        """Inicia la transcripción en segundo plano y actualiza el cuadro de texto directamente."""
        if not ruta_audio or not os.path.exists(ruta_audio):
            return

        self.lbl_audio_estado.configure(text="⏳ Transcribiendo audio con IA...", text_color="#D1A153")

        def _transcribir():
            try:
                texto = self.am.transcribir(ruta_audio)
                def _actualizar():
                    if texto:
                        texto_existente = self.txt_libre.get("1.0", "end").strip()
                        if texto not in texto_existente:
                            if texto_existente:
                                self.txt_libre.insert("end", f"\n\n[Transcripción de audio]:\n{texto}")
                            else:
                                self.txt_libre.insert("1.0", texto)
                        self.lbl_audio_estado.configure(text="✅ Transcrito automáticamente", text_color="green")
                    else:
                        self.lbl_audio_estado.configure(text="⚠️ Audio procesado (sin voz clara)", text_color="gray")
                self.after(0, _actualizar)
            except Exception as e:
                print(f"Error en transcripción automática: {e}")
                self.after(0, lambda: self.lbl_audio_estado.configure(
                    text="❌ Error transcribiendo audio", text_color="red"))

        threading.Thread(target=_transcribir, daemon=True).start()

    def _toggle_grabacion(self):
        if not self.grabando:
            self.grabando = True
            self.btn_grabar.configure(text="⏹  Detener", fg_color="#555")
            self.lbl_audio_estado.configure(text="Grabando...", text_color="red")
            self.am.iniciar_grabacion()
            self._tick_timer(0)
        else:
            self.grabando = False
            self.btn_grabar.configure(
                text="⏺  Grabar", fg_color="#e53935", hover_color="#c62828")
            self.lbl_audio_estado.configure(text="Audio listo ✓", text_color="green")
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            carpeta = os.path.join("audios_locales", timestamp[:4])
            self._ruta_audio = os.path.join(carpeta, f"mom_{timestamp}.wav")
            self.am.detener_grabacion(self._ruta_audio)
            # Iniciar transcripción automática de inmediato
            self._iniciar_transcripcion_automatica(self._ruta_audio)

    def _tick_timer(self, s):
        if self.grabando:
            m, sec = divmod(s, 60)
            self.lbl_timer.configure(text=f"{m}:{sec:02d}", text_color="red")
            self.after(1000, lambda: self._tick_timer(s + 1))
        else:
            self.lbl_timer.configure(text_color="gray")

    # ─── GUARDAR RECUERDO ───────────────────────────────────────

    def _guardar_recuerdo(self):
        # Auto-detiene la grabación activa si el usuario pulsa Guardar sin presionar Detener
        if self.grabando:
            self._toggle_grabacion()

        titulo = self.entry_titulo.get().strip()
        fecha  = self.entry_fecha.get().strip()
        lugar  = self.entry_lugar.get().strip()
        texto  = self.txt_libre.get("1.0", "end").strip()


        if not titulo:
            self.lbl_guardar_estado.configure(
                text="⚠️ El título es obligatorio", text_color="orange")
            return

        self.btn_guardar.configure(state="disabled", text="Guardando...")
        self.lbl_guardar_estado.configure(text="Procesando...", text_color="gray")

        fotos_a_subir = list(self._fotos_pendientes)

        def _guardar():
            # Verifica límite antes de guardar
            try:
                indice, _ = self.dm.leer_indice()
                total = len(indice.get('momentos', []))
            except Exception:
                total = 0

            puede, razon = self.gestor.puede_agregar_recuerdo(total)
            if not puede:
                self.btn_guardar.configure(state="normal", text="💾  Guardar recuerdo")
                self.lbl_guardar_estado.configure(text=f"⚠️ {razon}", text_color="orange")
                self.after(1000, lambda: self._mostrar_activacion("limite"))
                return
            
            try:
                transcripcion = texto
                if self._ruta_audio and os.path.exists(self._ruta_audio):
                    self.after(0, lambda: self.lbl_guardar_estado.configure(
                        text="Transcribiendo audio..."))
                    transcripcion = self.am.transcribir(self._ruta_audio)
                    if texto:
                        transcripcion = f"{transcripcion}\n\n{texto}"

                self.after(0, lambda: self.lbl_guardar_estado.configure(
                    text="Guardando en Drive..."))
                momento_id = self.dm.agregar_momento(
                    titulo=titulo, fecha=fecha,
                    lugar=lugar, texto_libre=transcripcion
                )

                ## Procesa fotos pendientes (PC o Drive)
                if fotos_a_subir:
                    self.after(0, lambda: self.lbl_guardar_estado.configure(
                        text=f"Procesando {len(fotos_a_subir)} foto(s)..."))
                    for foto in fotos_a_subir:
                        if isinstance(foto, dict) and foto.get('tipo') == 'drive':
                            # Foto ya en Drive — solo referencia, sin copia
                            self.dm.vincular_foto_existente(
                                momento_id,
                                foto['file_id'],
                                foto['nombre']
                            )
                        else:
                            # Foto local — sube copia a Drive
                            file_id, url = self.dm.subir_foto(str(foto), momento_id)
                            self.dm.vincular_foto_a_momento(momento_id, file_id, url)
                self.after(0, self._on_guardado)

            except Exception as e:
                self.after(0, lambda: self.lbl_guardar_estado.configure(
                    text=f"❌ Error: {e}", text_color="red"))
                self.after(0, lambda: self.btn_guardar.configure(
                    state="normal", text="💾  Guardar recuerdo"))

        threading.Thread(target=_guardar, daemon=True).start()

    def _on_guardado(self):
            self.btn_guardar.configure(state="normal", text="💾  Guardar recuerdo")
            self.lbl_guardar_estado.configure(
                text="✅ Guardado en Drive", text_color="green")

            # Cuenta fotos subidas
            n_fotos = len([f for f in self._fotos_pendientes])

            # Limpia el formulario
            self.entry_titulo.delete(0, "end")
            self.entry_lugar.delete(0, "end")
            self.txt_libre.delete("1.0", "end")
            self._ruta_audio = None
            self._fotos_pendientes = []
            self.am.frames = []
            self.lbl_audio_estado.configure(text="Listo para grabar", text_color="gray")
            self.lbl_timer.configure(text="0:00")
            for w in self.fotos_strip.winfo_children():
                w.destroy()

            # Actualiza datos
            self._actualizar_stats()
            self._cargar_recuerdos()

            # Muestra ventana de confirmación clara
            self._mostrar_confirmacion(n_fotos)

    def _mostrar_confirmacion(self, n_fotos):
        """Ventana emergente que confirma claramente que el recuerdo fue guardado."""
        dialogo = ctk.CTkToplevel(self)
        dialogo.title("Recuerdo guardado")
        dialogo.geometry("400x300")
        dialogo.resizable(False, False)
        dialogo.grab_set()  # Bloquea la ventana principal mientras está abierto

        # Centra el diálogo en la pantalla
        dialogo.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() // 2) - 200
        y = self.winfo_y() + (self.winfo_height() // 2) - 150
        dialogo.geometry(f"+{x}+{y}")

        # Ícono grande de éxito
        ctk.CTkLabel(
            dialogo,
            text="✅",
            font=ctk.CTkFont(size=48)
        ).pack(pady=(28, 4))

        ctk.CTkLabel(
            dialogo,
            text="¡Recuerdo guardado!",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(0, 8))

        # Resumen de lo guardado
        try:
            indice, _ = self.dm.leer_indice()
            total = indice['stats']['total_momentos']
            ultimo = indice['momentos'][-1] if indice['momentos'] else None
            titulo = ultimo.get('titulo', '') if ultimo else ''

            lineas = [f'"{titulo}"']
            if n_fotos > 0:
                lineas.append(f"{n_fotos} foto(s) adjunta(s)")
            if self.am.frames == [] and hasattr(self, '_ruta_audio'):
                lineas.append("Audio transcrito")
            lineas.append(f"Total en tu legado: {total} recuerdo(s)")

            resumen = "\n".join(lineas)
        except Exception:
            resumen = "Tu recuerdo está seguro en Google Drive."

        ctk.CTkLabel(
            dialogo,
            text=resumen,
            font=ctk.CTkFont(size=13),
            text_color="gray",
            justify="center"
        ).pack(pady=(0, 24))

        # Dos opciones claras
        ctk.CTkButton(
            dialogo,
            text="💬  Preguntarle al gemelo",
            height=40,
            command=lambda: [dialogo.destroy(), self._mostrar_vista("gemelo")]
        ).pack(fill="x", padx=24, pady=(0, 8))

        ctk.CTkButton(
            dialogo,
            text="➕  Agregar otro recuerdo",
            height=40,
            fg_color="transparent",
            border_width=1,
            text_color=("gray30", "gray70"),
            hover_color=("gray90", "gray20"),
            command=dialogo.destroy
        ).pack(fill="x", padx=24)
        
    # ─── CHAT ───────────────────────────────────────────────────

    def _chat_agregar(self, quien, texto):
        self.chat_box.configure(state="normal")
        prefijo = "Tú:     " if quien == "user" else "Gemelo: "
        self.chat_box.insert("end", f"{prefijo}{texto}\n")

        if quien == "gemelo":
            # Guarda el texto para poder reproducirlo después
            self._ultima_respuesta_gemelo = texto

        self.chat_box.insert("end", "\n")
        self.chat_box.configure(state="disabled")
        self.chat_box.see("end")

    def _enviar_mensaje(self, event=None):
        # Verifica límite de preguntas
        puede, razon = self.gestor.puede_preguntar_gemelo()
        if not puede:
            self._chat_agregar("gemelo", f"[{razon}]")
            self.after(1000, lambda: self._mostrar_activacion("limite"))
            self.btn_enviar.configure(state="normal", text="Enviar")
            return
        
        pregunta = self.entry_chat.get().strip()
        if not pregunta or not self.gemelo:
            return
        self.entry_chat.delete(0, "end")
        self._chat_agregar("user", pregunta)
        self.btn_enviar.configure(state="disabled", text="...")

        def _responder():
            try:
                respuesta, self.historial_chat, _ = self.gemelo.responder(
                    pregunta, self.historial_chat)
                self.after(0, lambda: self._chat_agregar("gemelo", respuesta))
                self.gestor.registrar_pregunta()
            except Exception as e:
                mensaje_error = str(e)  # captura el texto del error ANTES del lambda
                self.after(0, lambda msg=mensaje_error: self._chat_agregar("gemelo", f"[Error: {msg}]"))
            finally:
                self.after(0, lambda: self.btn_enviar.configure(
                    state="normal", text="Enviar"))

        threading.Thread(target=_responder, daemon=True).start()

    def _escuchar_respuesta(self):
        """Reproduce en voz alta la última respuesta del gemelo."""
        if not hasattr(self, '_ultima_respuesta_gemelo') or not self._ultima_respuesta_gemelo:
            return

        self.btn_escuchar.configure(state="disabled", text="🔊 Hablando...")

        def _terminado():
            self.after(0, lambda: self.btn_escuchar.configure(
                state="normal", text="🔊 Escuchar"))

        self.am.hablar(self._ultima_respuesta_gemelo, callback_terminado=_terminado)

    def _preguntar_sugerida(self, pregunta):
        self._mostrar_vista("gemelo")
        self.entry_chat.delete(0, "end")
        self.entry_chat.insert(0, pregunta)
        self._enviar_mensaje()

    def _preguntar_sobre(self, titulo):
        self._mostrar_vista("gemelo")
        pregunta = f"Cuéntame sobre: {titulo}"
        self.entry_chat.delete(0, "end")
        self.entry_chat.insert(0, pregunta)
        self._enviar_mensaje()

    def _quick_pregunta(self, event=None):
        pregunta = self.entry_quick.get().strip()
        if not pregunta:
            return
        self.entry_quick.delete(0, "end")
        self._mostrar_vista("gemelo")
        self.entry_chat.insert(0, pregunta)
        self._enviar_mensaje()
        
    def _actualizar_estado_licencia(self):
        """Actualiza el contador de prueba en la sidebar."""
        resumen = self.gestor.resumen()

        color_map = {"green": "green", "orange": "orange", "red": "red"}
        color = color_map.get(resumen['color'], "gray")

        if resumen['estado'] == 'prueba':
            dias = self.gestor.dias_restantes_prueba()
            preguntas = self.gestor.preguntas_restantes()
            self.lbl_prueba.configure(
                text=f"Versión gratuita\n{dias} día(s) · {preguntas} preguntas\nToca para activar",
                text_color=("gray30", "gray60")
            )
        elif resumen['estado'] == 'expirada':
            self.lbl_prueba.configure(
                text="⚠️ Prueba terminada\nToca para activar",
                text_color="red"
            )
            self.after(2000, lambda: self._mostrar_activacion("expirada"))
        else:
            plan = resumen.get('plan', '').capitalize()
            self.lbl_prueba.configure(
                text=f"✓ Essenz {plan}\nActivado",
                text_color="green"
            )

    def _mostrar_activacion(self, motivo="manual"):
        """Abre la ventana de activación."""
        VentanaActivacion(
            self, self.gestor,
            motivo=motivo,
            callback_activado=self._on_activado
        )

    def _on_activado(self):
        """Se llama cuando el usuario activa exitosamente."""
        self._actualizar_estado_licencia()
        self.lbl_guardar_estado.configure(
            text="✅ ¡Essenz activado! Ya no tienes límites.", text_color="green")
    
    def _abrir_backup(self):
        if not self.dm:
            from tkinter import messagebox
            messagebox.showwarning(
                "Conectando",
                "Espera un momento — todavía conectando con Google Drive."
            )
            return
        try:
            VentanaBackup(self, self.dm)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Error", f"No se pudo abrir: {e}")

if __name__ == "__main__":
    app = MiLegadoApp()
    app.mainloop()