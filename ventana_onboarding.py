"""
Essenz — ventana_onboarding.py
Interfaz de Onboarding paso a paso para configurar el legado y la conexión a Google Drive.
"""

import os
import json
import threading
import customtkinter as ctk
from datetime import datetime

# Paleta de colores Essenz (Marca e identidad visual)
COLOR_CREMA = "#FAF6F0"           # Fondo principal claro/cálido
COLOR_SIDEBAR = "#F3EDE6"         # Fondo secundario / contenedores
COLOR_SIDEBAR_SELECTED = "#E6DFD5" # Hover activo
COLOR_TEXTO_MARRON = "#2C221E"    # Color de texto principal (Marrón café)
COLOR_TERRACOTA = "#C05C46"       # Botones de acción principales (Siguiente, comenzar)
COLOR_TERRACOTA_HOVER = "#A54C37" # Hover de Terracota
COLOR_ORO = "#D1A153"             # Destacados / Progresos
COLOR_ORO_HOVER = "#B2873E"       # Hover de Oro viejo

class VentanaOnboarding(ctk.CTkToplevel):
    def __init__(self, parent, callback_completado):
        super().__init__(parent)
        self.parent = parent
        self.callback_completado = callback_completado

        self.title("Bienvenido a Essenz")
        self.geometry("540x500")
        self.resizable(False, False)
        self.grab_set()
        self.configure(fg_color=COLOR_CREMA)

        # Centrar la ventana respecto al padre
        x = parent.winfo_x() + (parent.winfo_width() // 2) - 270
        y = parent.winfo_y() + (parent.winfo_height() // 2) - 250
        self.geometry(f"+{x}+{y}")

        self.nombre_usuario = ""
        self.service_drive = None
        self.creds = None
        self.error_auth = None

        self.paso_actual = 1
        self.frames_pasos = {}

        self._build_steps()
        self._mostrar_paso(1)

    def _build_steps(self):
        # Contenedor principal de pasos
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=30, pady=30)

        # Paso 1: Bienvenida Emocional
        self.frames_pasos[1] = self._build_paso_bienvenida()

        # Paso 2: Tu Nombre
        self.frames_pasos[2] = self._build_paso_nombre()

        # Paso 3: Conexión con Google Drive
        self.frames_pasos[3] = self._build_paso_drive()

        # Paso 4: Creación de Espacio y Carpetas
        self.frames_pasos[4] = self._build_paso_creacion()

        # Paso 5: ¡Listo!
        self.frames_pasos[5] = self._build_paso_exito()

    def _mostrar_paso(self, numero):
        self.paso_actual = numero
        for p, frame in self.frames_pasos.items():
            if p == numero:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()

    # ─── PASO 1: BIENVENIDA ───────────────────────────────────────
    def _build_paso_bienvenida(self):
        frame = ctk.CTkFrame(self.container, fg_color="transparent")

        # Icono o Corazón Gigante
        lbl_logo = ctk.CTkLabel(
            frame, text="❤️", font=ctk.CTkFont(size=72)
        )
        lbl_logo.pack(pady=(40, 20))

        lbl_titulo = ctk.CTkLabel(
            frame, text="Bienvenido a Essenz",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=COLOR_TEXTO_MARRON
        )
        lbl_titulo.pack(pady=(0, 10))

        lbl_desc = ctk.CTkLabel(
            frame,
            text="Un espacio seguro y privado para preservar tus vivencias,\nhistoria de vida, anécdotas e imágenes más valiosas.\n\n"
                 "Con Essenz, tus recuerdos se guardan en tu propia cuenta\n"
                 "de Google Drive, asegurando privacidad total y control absoluto.",
            font=ctk.CTkFont(size=13),
            justify="center",
            text_color=COLOR_TEXTO_MARRON
        )
        lbl_desc.pack(pady=(0, 40))

        btn_comenzar = ctk.CTkButton(
            frame, text="Comenzar ahora  ➡️",
            height=42, font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLOR_TERRACOTA, hover_color=COLOR_TERRACOTA_HOVER, text_color="#FFFFFF",
            command=lambda: self._mostrar_paso(2)
        )
        btn_comenzar.pack(pady=(0, 20))

        return frame

    # ─── PASO 2: NOMBRE ───────────────────────────────────────────
    def _build_paso_nombre(self):
        frame = ctk.CTkFrame(self.container, fg_color="transparent")

        lbl_emoji = ctk.CTkLabel(
            frame, text="👤", font=ctk.CTkFont(size=64)
        )
        lbl_emoji.pack(pady=(30, 15))

        lbl_titulo = ctk.CTkLabel(
            frame, text="¿Quién es el dueño del legado?",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLOR_TEXTO_MARRON
        )
        lbl_titulo.pack(pady=(0, 10))

        lbl_desc = ctk.CTkLabel(
            frame,
            text="Dinos tu nombre para personalizar tu gemelo digital\ny la forma en la que nos referiremos a tus historias.",
            font=ctk.CTkFont(size=13),
            justify="center",
            text_color=COLOR_TEXTO_MARRON
        )
        lbl_desc.pack(pady=(0, 30))

        # Campo de entrada
        self.entry_nombre = ctk.CTkEntry(
            frame, placeholder_text="Ej. David Díaz",
            width=300, height=40, font=ctk.CTkFont(size=14),
            justify="center",
            fg_color=COLOR_CREMA, text_color=COLOR_TEXTO_MARRON, border_color=COLOR_SIDEBAR_SELECTED
        )
        self.entry_nombre.pack(pady=(0, 30))
        self.entry_nombre.bind("<Return>", lambda e: self._guardar_nombre())

        self.lbl_error_nombre = ctk.CTkLabel(
            frame, text="", text_color="red", font=ctk.CTkFont(size=12)
        )
        self.lbl_error_nombre.pack(pady=(0, 10))

        btn_siguiente = ctk.CTkButton(
            frame, text="Continuar",
            height=42, font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=COLOR_TERRACOTA, hover_color=COLOR_TERRACOTA_HOVER, text_color="#FFFFFF",
            command=self._guardar_nombre
        )
        btn_siguiente.pack()

        return frame

    def _guardar_nombre(self):
        nombre = self.entry_nombre.get().strip()
        if not nombre:
            self.lbl_error_nombre.configure(text="Por favor, escribe tu nombre.")
            return
        self.nombre_usuario = nombre
        self._mostrar_paso(3)

    # ─── PASO 3: CONECTAR DRIVE ───────────────────────────────────
    def _build_paso_drive(self):
        frame = ctk.CTkFrame(self.container, fg_color="transparent")

        lbl_emoji = ctk.CTkLabel(
            frame, text="☁️", font=ctk.CTkFont(size=64)
        )
        lbl_emoji.pack(pady=(30, 15))

        lbl_titulo = ctk.CTkLabel(
            frame, text="Conecta tu Google Drive",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLOR_TEXTO_MARRON
        )
        lbl_titulo.pack(pady=(0, 10))

        lbl_desc = ctk.CTkLabel(
            frame,
            text="Para que tus datos se guarden en tu propio espacio de almacenamiento,\n"
                 "necesitamos que autorices el acceso a Google Drive.\n\n"
                 "Al hacer clic abajo, se abrirá tu navegador web para que puedas\n"
                 "iniciar sesión de forma segura directamente con tu cuenta de Google.",
            font=ctk.CTkFont(size=13),
            justify="center",
            text_color=COLOR_TEXTO_MARRON
        )
        lbl_desc.pack(pady=(0, 30))

        self.btn_drive = ctk.CTkButton(
            frame, text="🔗 Conectar con Google Drive",
            height=44, font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLOR_TERRACOTA, hover_color=COLOR_TERRACOTA_HOVER, text_color="#FFFFFF",
            command=self._iniciar_auth_drive
        )
        self.btn_drive.pack(pady=(0, 15))

        self.lbl_estado_drive = ctk.CTkLabel(
            frame, text="", font=ctk.CTkFont(size=12), text_color=COLOR_TEXTO_MARRON
        )
        self.lbl_estado_drive.pack()

        return frame

    def _iniciar_auth_drive(self):
        self.btn_drive.configure(state="disabled", text="⏳ Abriendo navegador...")
        self.lbl_estado_drive.configure(text="Por favor, completa la autorización en tu navegador.", text_color="blue")

        def _conectar():
            try:
                from setup_drive import conectar_drive
                service = conectar_drive()
                self.service_drive = service
                self.after(0, self._auth_drive_exito)
            except Exception as e:
                self.error_auth = str(e)
                self.after(0, self._auth_drive_error)

        threading.Thread(target=_conectar, daemon=True).start()

    def _auth_drive_exito(self):
        self.lbl_estado_drive.configure(text="✓ Conexión exitosa con Google Drive", text_color="green")
        self.after(1000, lambda: self._mostrar_paso(4))
        self.after(1100, self._iniciar_creacion_carpetas)

    def _auth_drive_error(self):
        self.btn_drive.configure(state="normal", text="🔗 Conectar con Google Drive")
        self.lbl_estado_drive.configure(text=f"❌ Error al conectar: {self.error_auth[:60]}...", text_color="red")

    # ─── PASO 4: CREACIÓN DE CARPETAS ──────────────────────────────
    def _build_paso_creacion(self):
        frame = ctk.CTkFrame(self.container, fg_color="transparent")

        lbl_emoji = ctk.CTkLabel(
            frame, text="🏗️", font=ctk.CTkFont(size=64)
        )
        lbl_emoji.pack(pady=(40, 15))

        lbl_titulo = ctk.CTkLabel(
            frame, text="Creando tu espacio personal",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLOR_TEXTO_MARRON
        )
        lbl_titulo.pack(pady=(0, 15))

        self.lbl_progreso = ctk.CTkLabel(
            frame,
            text="Iniciando creación de carpetas...",
            font=ctk.CTkFont(size=13),
            justify="center",
            text_color=COLOR_TEXTO_MARRON
        )
        self.lbl_progreso.pack(pady=(0, 30))

        self.progress_bar = ctk.CTkProgressBar(frame, width=320, progress_color=COLOR_ORO, fg_color=COLOR_SIDEBAR)
        self.progress_bar.set(0.0)
        self.progress_bar.pack(pady=(0, 20))

        return frame

    def _iniciar_creacion_carpetas(self):
        def _crear():
            from setup_drive import crear_carpeta, subir_json, crear_indice_inicial
            try:
                # Paso 4.1: Raíz
                self.after(0, lambda: self._actualizar_progreso(0.1, "Creando carpeta raíz 'Mi Legado'..."))
                raiz_id = crear_carpeta(self.service_drive, "Mi Legado")

                # Paso 4.2: Subcarpetas
                self.after(0, lambda: self._actualizar_progreso(0.3, "Configurando subcarpetas del sistema..."))
                sistema_id = crear_carpeta(self.service_drive, "_sistema", raiz_id)
                momentos_id = crear_carpeta(self.service_drive, "momentos", raiz_id)
                conocim_id = crear_carpeta(self.service_drive, "conocimientos", raiz_id)
                fotos_id = crear_carpeta(self.service_drive, "fotos", raiz_id)
                compartido_id = crear_carpeta(self.service_drive, "compartido", raiz_id)

                # Paso 4.3: Índice inicial
                self.after(0, lambda: self._actualizar_progreso(0.6, "Inicializando índice 'legado_index.json'..."))
                indice = crear_indice_inicial(self.nombre_usuario)
                subir_json(self.service_drive, "legado_index.json", indice, sistema_id)

                # Paso 4.4: Configuración inicial
                self.after(0, lambda: self._actualizar_progreso(0.8, "Guardando configuración..."))
                config = {
                    "nombre_usuario": self.nombre_usuario,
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
                subir_json(self.service_drive, "config.json", config, sistema_id)

                # Guardar localmente
                with open('config_local.json', 'w', encoding='utf-8') as f:
                    json.dump(config, f, ensure_ascii=False, indent=2)

                self.after(0, lambda: self._actualizar_progreso(1.0, "¡Todo se ha configurado con éxito!"))
                self.after(800, lambda: self._mostrar_paso(5))

            except Exception as e:
                self.after(0, lambda: self.lbl_progreso.configure(
                    text=f"❌ Error en configuración: {str(e)[:60]}...", text_color="red"
                ))

        threading.Thread(target=_crear, daemon=True).start()

    def _actualizar_progreso(self, valor, texto):
        self.progress_bar.set(valor)
        self.lbl_progreso.configure(text=texto)

    # ─── PASO 5: ÉXITO ────────────────────────────────────────────
    def _build_paso_exito(self):
        frame = ctk.CTkFrame(self.container, fg_color="transparent")

        lbl_emoji = ctk.CTkLabel(
            frame, text="🎉", font=ctk.CTkFont(size=72)
        )
        lbl_emoji.pack(pady=(40, 20))

        lbl_titulo = ctk.CTkLabel(
            frame, text="¡Todo configurado con éxito!",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLOR_TEXTO_MARRON
        )
        lbl_titulo.pack(pady=(0, 15))

        self.lbl_felicitaciones = ctk.CTkLabel(
            frame,
            text="",
            font=ctk.CTkFont(size=14, weight="bold"),
            justify="center",
            text_color=COLOR_TEXTO_MARRON
        )
        self.lbl_felicitaciones.pack(pady=(0, 10))

        lbl_desc = ctk.CTkLabel(
            frame,
            text="Tu legado ya está activo en la nube. A partir de ahora,\ncada recuerdo que subas se guardará de forma completamente\n"
                 "segura e indestructible. ¡Comencemos a grabar tu historia!",
            font=ctk.CTkFont(size=13),
            justify="center",
            text_color=COLOR_TEXTO_MARRON
        )
        lbl_desc.pack(pady=(0, 40))

        btn_finalizar = ctk.CTkButton(
            frame, text="Entrar a Essenz",
            height=44, font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLOR_TERRACOTA, hover_color=COLOR_TERRACOTA_HOVER, text_color="#FFFFFF",
            command=self._finalizar
        )
        btn_finalizar.pack()

        # Al mostrarse este paso actualizaremos el label de felicitaciones
        frame.bind("<Visibility>", lambda e: self.lbl_felicitaciones.configure(
            text=f"¡Bienvenido, {self.nombre_usuario}!"))

        return frame

    def _finalizar(self):
        self.grab_release()
        self.destroy()
        # Llamar al callback para avisarle al padre que el onboarding terminó
        self.callback_completado()
