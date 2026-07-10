"""
Mi Legado — selector_drive.py
Ventana para navegar Google Drive y seleccionar fotos existentes.
"""

import customtkinter as ctk
import threading
import urllib.request
import io
from PIL import Image

class SelectorDrive(ctk.CTkToplevel):
    def __init__(self, parent, drive_manager, callback_seleccion):
        super().__init__(parent)
        self.dm = drive_manager
        self.callback = callback_seleccion  # función que recibe lista de {file_id, nombre}
        self.seleccionadas = {}  # file_id -> {file_id, nombre}
        self.carpeta_actual = "root"
        self.historial = []  # para el botón "Atrás"
        self._img_refs = []  # evita garbage collection

        self.title("Seleccionar fotos de Google Drive")
        self.geometry("700x520")
        self.grab_set()
        self.resizable(True, True)

        self._build()
        self._cargar_carpeta("root", "Mi Drive")

    def _build(self):
        # Barra superior
        top = ctk.CTkFrame(self)
        top.pack(fill="x", padx=12, pady=(12, 0))

        self.btn_atras = ctk.CTkButton(
            top, text="← Atrás", width=80, height=32,
            fg_color="transparent", border_width=1,
            text_color=("gray30", "gray70"),
            command=self._ir_atras, state="disabled"
        )
        self.btn_atras.pack(side="left", padx=(0, 8))

        self.lbl_ruta = ctk.CTkLabel(
            top, text="Mi Drive",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w"
        )
        self.lbl_ruta.pack(side="left", fill="x", expand=True)

        self.lbl_selec = ctk.CTkLabel(
            top, text="0 seleccionadas",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self.lbl_selec.pack(side="right")

        # Área de contenido con scroll
        self.contenido = ctk.CTkScrollableFrame(self)
        self.contenido.pack(fill="both", expand=True, padx=12, pady=8)

        # Barra inferior
        bottom = ctk.CTkFrame(self)
        bottom.pack(fill="x", padx=12, pady=(0, 12))

        ctk.CTkButton(
            bottom, text="Cancelar", width=100, height=36,
            fg_color="transparent", border_width=1,
            text_color=("gray30", "gray70"),
            command=self.destroy
        ).pack(side="left")

        self.btn_confirmar = ctk.CTkButton(
            bottom, text="Agregar seleccionadas",
            height=36, state="disabled",
            command=self._confirmar
        )
        self.btn_confirmar.pack(side="right")

        self.lbl_estado = ctk.CTkLabel(
            bottom, text="", font=ctk.CTkFont(size=11), text_color="gray")
        self.lbl_estado.pack(side="right", padx=12)

    def _cargar_carpeta(self, carpeta_id, nombre_carpeta):
        self.lbl_estado.configure(text="Cargando...")
        self.lbl_ruta.configure(text=nombre_carpeta)

        # Limpia el contenido anterior
        for w in self.contenido.winfo_children():
            w.destroy()
        self._img_refs = []

        def _cargar():
            try:
                carpetas, fotos = self.dm.listar_carpeta(carpeta_id)
                self.after(0, lambda: self._mostrar_contenido(
                    carpetas, fotos, carpeta_id, nombre_carpeta))
            except Exception as e:
                self.after(0, lambda: self.lbl_estado.configure(
                    text=f"Error: {e}", text_color="red"))

        threading.Thread(target=_cargar, daemon=True).start()

    def _mostrar_contenido(self, carpetas, fotos, carpeta_id, nombre_carpeta):
        self.carpeta_actual = carpeta_id
        self.lbl_estado.configure(text=f"{len(fotos)} foto(s) en esta carpeta")

        # Carpetas primero
        if carpetas:
            ctk.CTkLabel(
                self.contenido,
                text="CARPETAS",
                font=ctk.CTkFont(size=10),
                text_color="gray"
            ).pack(anchor="w", pady=(4, 2))

            for c in carpetas:
                fila = ctk.CTkFrame(self.contenido, fg_color="transparent")
                fila.pack(fill="x", pady=1)

                ctk.CTkButton(
                    fila,
                    text=f"📁  {c['name']}",
                    anchor="w",
                    fg_color="transparent",
                    text_color=("gray20", "gray80"),
                    hover_color=("gray90", "gray20"),
                    height=32,
                    command=lambda cid=c['id'], cn=c['name']: self._entrar_carpeta(cid, cn)
                ).pack(fill="x")

        # Fotos en grilla
        if fotos:
            ctk.CTkLabel(
                self.contenido,
                text="FOTOS",
                font=ctk.CTkFont(size=10),
                text_color="gray"
            ).pack(anchor="w", pady=(12, 4))

            grilla = ctk.CTkFrame(self.contenido, fg_color="transparent")
            grilla.pack(fill="x")

            for i, foto in enumerate(fotos):
                col = i % 4
                row = i // 4
                self._foto_thumb(grilla, foto, row, col)

        elif not carpetas:
            ctk.CTkLabel(
                self.contenido,
                text="Esta carpeta está vacía",
                text_color="gray"
            ).pack(pady=40)

    def _foto_thumb(self, grilla, foto, row, col):
            """Muestra una miniatura de foto seleccionable."""
            file_id = foto['id']
            nombre = foto['name']
            seleccionada = file_id in self.seleccionadas

            frame = ctk.CTkFrame(
                grilla,
                border_width=2,
                border_color=("#1a73e8" if seleccionada else ("gray85", "gray25"))
            )
            frame.grid(row=row, column=col, padx=4, pady=4, sticky="n")

            lbl_img = ctk.CTkLabel(frame, text="🖼️", width=120, height=90,
                                font=ctk.CTkFont(size=28))
            lbl_img.pack(padx=4, pady=(4, 0))

            ctk.CTkLabel(
                frame,
                text=nombre[:18] + "..." if len(nombre) > 18 else nombre,
                font=ctk.CTkFont(size=10),
                text_color="gray",
                wraplength=120
            ).pack(padx=4, pady=(0, 4))

            # Intenta cargar miniatura — primero thumbnailLink, luego URL directa
            thumbnail_url = foto.get('thumbnailLink')
            if not thumbnail_url:
                # Fallback: URL directa (requiere que el archivo sea accesible)
                thumbnail_url = f"https://drive.google.com/thumbnail?id={file_id}&sz=w120-h90"

            threading.Thread(
                target=self._cargar_thumb,
                args=(lbl_img, thumbnail_url, file_id),
                daemon=True
            ).start()

            # Click para seleccionar/deseleccionar
            for widget in [frame, lbl_img]:
                widget.bind("<Button-1>",
                    lambda e, fid=file_id, fn=nombre, f=frame:
                    self._toggle_seleccion(fid, fn, f))
                    
    def _cargar_thumb(self, label, url, file_id):
            """Carga miniatura — intenta URL dada, si falla intenta URL alternativa."""
            urls_a_intentar = [
                url,
                f"https://drive.google.com/thumbnail?id={file_id}&sz=w120-h90",
                f"https://drive.google.com/uc?id={file_id}"
            ]

            for url_intento in urls_a_intentar:
                try:
                    req = urllib.request.Request(
                        url_intento,
                        headers={'User-Agent': 'Mozilla/5.0'}
                    )
                    with urllib.request.urlopen(req, timeout=8) as resp:
                        datos = resp.read()
                    img = Image.open(io.BytesIO(datos))
                    img.thumbnail((120, 90))
                    ctk_img = ctk.CTkImage(light_image=img, size=img.size)
                    self._img_refs.append(ctk_img)
                    self.after(0, lambda i=ctk_img: label.configure(image=i, text=""))
                    return  # éxito — sale del loop
                except Exception:
                    continue  # intenta la siguiente URL
                
    def _toggle_seleccion(self, file_id, nombre, frame):
        if file_id in self.seleccionadas:
            del self.seleccionadas[file_id]
            frame.configure(border_color=("gray85", "gray25"))
        else:
            self.seleccionadas[file_id] = {'file_id': file_id, 'nombre': nombre}
            frame.configure(border_color=("#1a73e8", "#4da3ff"))

        n = len(self.seleccionadas)
        self.lbl_selec.configure(text=f"{n} seleccionada(s)")
        self.btn_confirmar.configure(state="normal" if n > 0 else "disabled")

    def _entrar_carpeta(self, carpeta_id, nombre):
        self.historial.append((self.carpeta_actual,
                               self.lbl_ruta.cget("text")))
        self.btn_atras.configure(state="normal")
        self._cargar_carpeta(carpeta_id, nombre)

    def _ir_atras(self):
        if self.historial:
            carpeta_id, nombre = self.historial.pop()
            self._cargar_carpeta(carpeta_id, nombre)
            if not self.historial:
                self.btn_atras.configure(state="disabled")

    def _confirmar(self):
        seleccionadas = list(self.seleccionadas.values())
        self.destroy()
        self.callback(seleccionadas)