"""
Essenz — ventana_backup.py
Interfaz para backup, exportar y recuperar el legado.
"""

import customtkinter as ctk
import threading
import os
import subprocess
from tkinter import filedialog
from backup_manager import BackupManager

# Paleta de colores Essenz (Marca e identidad visual)
COLOR_CREMA = "#FAF6F0"           # Fondo principal claro/cálido
COLOR_SIDEBAR = "#F3EDE6"         # Fondo secundario / contenedores
COLOR_SIDEBAR_SELECTED = "#E6DFD5" # Hover activo
COLOR_TEXTO_MARRON = "#2C221E"    # Color de texto principal (Marrón café)
COLOR_TERRACOTA = "#C05C46"       # Botones de acción principales
COLOR_TERRACOTA_HOVER = "#A54C37" # Hover de Terracota
COLOR_ORO = "#D1A153"             # Destacados / Progresos
COLOR_ORO_HOVER = "#B2873E"       # Hover de Oro viejo

class VentanaBackup(ctk.CTkToplevel):
    def __init__(self, parent, drive_manager):
        super().__init__(parent)
        self.dm = drive_manager
        self.bm = BackupManager(drive_manager)

        self.title("Proteger mi legado")
        self.geometry("520x620")
        self.resizable(False, False)
        self.grab_set()
        self.configure(fg_color=COLOR_CREMA)

        x = parent.winfo_x() + (parent.winfo_width() // 2) - 260
        y = parent.winfo_y() + (parent.winfo_height() // 2) - 310
        self.geometry(f"+{x}+{y}")

        self._build()
        self._cargar_backups()

    def _build(self):
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=0, pady=0)

        # Título
        ctk.CTkLabel(scroll, text="🛡️  Proteger mi legado",
                     font=ctk.CTkFont(family="Inter", size=18, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON).pack(
                     anchor="w", padx=20, pady=(20, 4))
        ctk.CTkLabel(scroll,
                     text="Tus recuerdos ya están en Google Drive. Aquí puedes crear copias adicionales de seguridad.",
                     font=ctk.CTkFont(family="Inter", size=12), text_color="#5A4D48",
                     wraplength=460, justify="left").pack(anchor="w", padx=20, pady=(0, 20))

        # SECCIÓN 1: Backup en Drive
        self._seccion(scroll, "☁️  Copias de seguridad en Drive",
                      "Essenz guarda automáticamente una copia cada 7 días.")

        self.btn_backup = ctk.CTkButton(
            scroll, text="Crear copia de seguridad ahora",
            height=38,
            fg_color=COLOR_TERRACOTA,
            hover_color=COLOR_TERRACOTA_HOVER,
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            command=self._hacer_backup)
        self.btn_backup.pack(fill="x", padx=20, pady=(0, 8))

        ctk.CTkLabel(scroll, text="Copias guardadas en Drive:",
                     font=ctk.CTkFont(family="Inter", size=11), text_color="#5A4D48").pack(
                     anchor="w", padx=20, pady=(0, 4))

        self.lista_backups = ctk.CTkFrame(scroll, fg_color=COLOR_SIDEBAR)
        self.lista_backups.pack(fill="x", padx=20, pady=(0, 16))

        # SECCIÓN 2: Exportar
        self._seccion(scroll, "📦  Exportar legado completo",
                      "Crea un archivo .zip con todos tus recuerdos.\nGuárdalo en un USB, envíatelo por email, o guárdalo en otra nube.")

        self.btn_exportar = ctk.CTkButton(
            scroll, text="Exportar legado a ZIP",
            height=38,
            fg_color=COLOR_TERRACOTA,
            hover_color=COLOR_TERRACOTA_HOVER,
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            command=self._exportar)
        self.btn_exportar.pack(fill="x", padx=20, pady=(0, 4))

        self.lbl_exportar = ctk.CTkLabel(
            scroll, text="", font=ctk.CTkFont(family="Inter", size=11), text_color="#5A4D48")
        self.lbl_exportar.pack(anchor="w", padx=20, pady=(0, 16))

        # SECCIÓN 3: Recuperar
        self._seccion(scroll, "🔄  Recuperar desde archivo",
                      "Si reinstalaste Essenz o algo salió mal,\npuedes restaurar tu legado desde un ZIP exportado.")

        self.btn_recuperar = ctk.CTkButton(
            scroll, text="Restaurar desde ZIP",
            height=38,
            fg_color="transparent",
            border_width=1,
            border_color=COLOR_TERRACOTA,
            text_color=COLOR_TEXTO_MARRON,
            hover_color=COLOR_SIDEBAR,
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            command=self._recuperar_desde_zip)
        self.btn_recuperar.pack(fill="x", padx=20, pady=(0, 4))

        self.lbl_recuperar = ctk.CTkLabel(
            scroll, text="", font=ctk.CTkFont(family="Inter", size=11), text_color="#5A4D48")
        self.lbl_recuperar.pack(anchor="w", padx=20, pady=(0, 20))

    def _seccion(self, parent, titulo, descripcion):
        ctk.CTkLabel(parent, text=titulo,
                     font=ctk.CTkFont(family="Inter", size=13, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON).pack(
                     anchor="w", padx=20, pady=(0, 4))
        ctk.CTkLabel(parent, text=descripcion,
                     font=ctk.CTkFont(family="Inter", size=11), text_color="#5A4D48",
                     justify="left").pack(anchor="w", padx=20, pady=(0, 10))

    def _cargar_backups(self):
        for w in self.lista_backups.winfo_children():
            w.destroy()

        def _cargar():
            backups = self.bm.listar_backups()
            self.after(0, lambda: self._mostrar_backups(backups))

        threading.Thread(target=_cargar, daemon=True).start()

    def _mostrar_backups(self, backups):
        for w in self.lista_backups.winfo_children():
            w.destroy()

        if not backups:
            ctk.CTkLabel(self.lista_backups,
                         text="No hay copias guardadas aún.",
                         font=ctk.CTkFont(family="Inter", size=11),
                         text_color="#5A4D48").pack(pady=12)
            return

        for b in backups:
            fila = ctk.CTkFrame(self.lista_backups, fg_color="transparent")
            fila.pack(fill="x", padx=12, pady=3)

            fecha = b.get('createdTime', '')[:10]
            nombre = b.get('name', '')
            ctk.CTkLabel(fila, text=f"✓  {nombre}  ({fecha})",
                         font=ctk.CTkFont(family="Inter", size=11),
                         text_color="#2D6A4F").pack(side="left")

            ctk.CTkButton(
                fila, text="Restaurar",
                width=80, height=24,
                fg_color="transparent",
                border_width=1,
                border_color=COLOR_TERRACOTA,
                text_color=COLOR_TEXTO_MARRON,
                hover_color=COLOR_SIDEBAR_SELECTED,
                font=ctk.CTkFont(family="Inter", size=10, weight="bold"),
                command=lambda bid=b['id']: self._restaurar_backup(bid)
            ).pack(side="right")

    def _hacer_backup(self):
        self.btn_backup.configure(state="disabled", text="Guardando...")

        def _run():
            exito = self.bm.hacer_backup_automatico()
            if exito:
                self.after(0, lambda: self.btn_backup.configure(
                    state="normal", text="✅ Copia guardada"))
                self.after(0, self._cargar_backups)
            else:
                self.after(0, lambda: self.btn_backup.configure(
                    state="normal", text="❌ Error — intenta de nuevo"))

        threading.Thread(target=_run, daemon=True).start()

    def _exportar(self):
        ruta = filedialog.askdirectory(title="¿Dónde guardar el ZIP del legado?")
        if not ruta:
            return

        self.btn_exportar.configure(state="disabled", text="Exportando...")

        def _progreso(actual, total, titulo):
            self.after(0, lambda: self.lbl_exportar.configure(
                text=f"Procesando {actual}/{total}: {titulo[:40]}..."))

        def _run():
            exito, resultado = self.bm.exportar_legado(ruta, _progreso)
            if exito:
                def _ok():
                    self.btn_exportar.configure(
                        state="normal", text="Exportar legado a ZIP")
                    self.lbl_exportar.configure(
                        text=f"✅ Guardado en: {os.path.basename(resultado)}",
                        text_color="green")
                    # Abre la carpeta donde quedó el ZIP
                    subprocess.Popen(f'explorer "{ruta}"')
                self.after(0, _ok)
            else:
                self.after(0, lambda: self.btn_exportar.configure(
                    state="normal", text="Exportar legado a ZIP"))
                self.after(0, lambda: self.lbl_exportar.configure(
                    text=f"❌ Error: {resultado}", text_color="red"))

        threading.Thread(target=_run, daemon=True).start()

    def _restaurar_backup(self, backup_file_id):
        self.lbl_recuperar.configure(text="Restaurando...", text_color="gray")

        def _run():
            exito, resultado = self.bm.restaurar_backup(backup_file_id)
            if exito:
                self.after(0, lambda: self.lbl_recuperar.configure(
                    text=f"✅ Restaurado — {resultado} recuerdos recuperados",
                    text_color="green"))
            else:
                self.after(0, lambda: self.lbl_recuperar.configure(
                    text=f"❌ Error: {resultado}", text_color="red"))

        threading.Thread(target=_run, daemon=True).start()

    def _recuperar_desde_zip(self):
        ruta_zip = filedialog.askopenfilename(
            title="Selecciona el ZIP de tu legado",
            filetypes=[("ZIP de Essenz", "*.zip"), ("Todos", "*.*")]
        )
        if not ruta_zip:
            return

        self.lbl_recuperar.configure(text="Procesando ZIP...", text_color="gray")

        def _run():
            try:
                import zipfile, tempfile
                with zipfile.ZipFile(ruta_zip, 'r') as zf:
                    with tempfile.TemporaryDirectory() as tmpdir:
                        zf.extractall(tmpdir)
                        indice_path = os.path.join(tmpdir, 'legado_index.json')

                        if not os.path.exists(indice_path):
                            self.after(0, lambda: self.lbl_recuperar.configure(
                                text="❌ ZIP inválido — no contiene legado_index.json",
                                text_color="red"))
                            return

                        with open(indice_path, 'r', encoding='utf-8') as f:
                            indice = json.load(f)

                        _, file_id = self.dm.leer_indice()
                        self.dm.escribir_indice(indice, file_id)
                        total = len(indice.get('momentos', []))

                self.after(0, lambda: self.lbl_recuperar.configure(
                    text=f"✅ {total} recuerdos restaurados desde ZIP",
                    text_color="green"))

            except Exception as e:
                self.after(0, lambda: self.lbl_recuperar.configure(
                    text=f"❌ Error: {e}", text_color="red"))

        threading.Thread(target=_run, daemon=True).start()


import json  # necesario para _recuperar_desde_zip