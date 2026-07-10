import customtkinter as ctk
import webbrowser
from activacion import GestorActivacion

# Paleta de colores Essenz (Marca e identidad visual)
COLOR_CREMA = "#FAF6F0"           # Fondo principal claro/cálido
COLOR_SIDEBAR = "#F3EDE6"         # Fondo secundario / contenedores
COLOR_SIDEBAR_SELECTED = "#E6DFD5" # Hover activo
COLOR_TEXTO_MARRON = "#2C221E"    # Color de texto principal (Marrón café)
COLOR_TERRACOTA = "#C05C46"       # Botones de acción principales
COLOR_TERRACOTA_HOVER = "#A54C37" # Hover de Terracota
COLOR_ORO = "#D1A153"             # Destacados / Progresos
COLOR_ORO_HOVER = "#B2873E"       # Hover de Oro viejo

# URLs de pago — las reemplazas con tus links reales de ePayco/Wompi
URLS_PAGO = {
    "mensual":   "https://essenz.app/pagar/mensual",
    "anual":     "https://essenz.app/pagar/anual",
    "vitalicio": "https://essenz.app/pagar/vitalicio",
}

class VentanaActivacion(ctk.CTkToplevel):
    def __init__(self, parent, gestor: GestorActivacion,
                 motivo="limite", callback_activado=None):
        super().__init__(parent)
        self.gestor = gestor
        self.callback = callback_activado
        self.motivo = motivo  # "limite" | "expirada" | "manual"

        self.title("Activar Essenz")
        self.geometry("520x640")
        self.resizable(False, False)
        self.grab_set()
        self.configure(fg_color=COLOR_CREMA)

        # Centra en la ventana padre
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() // 2) - 260
        y = parent.winfo_y() + (parent.winfo_height() // 2) - 320
        self.geometry(f"+{x}+{y}")

        self._build()

    def _build(self):
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=0, pady=0)

        # Encabezado según motivo
        if self.motivo == "expirada":
            emoji, titulo, subtitulo = (
                "⏰",
                "Tu período de prueba terminó",
                "Activa Essenz para seguir preservando tus recuerdos."
            )
        elif self.motivo == "limite":
            emoji, titulo, subtitulo = (
                "✨",
                "Has descubierto el valor de Essenz",
                "Llegaste al límite de la versión gratuita.\nActiva para continuar sin límites."
            )
        else:
            emoji, titulo, subtitulo = (
                "❤️",
                "Activa tu Essenz",
                "Elige el plan que mejor se adapta a ti."
            )

        ctk.CTkLabel(scroll, text=emoji,
                     font=ctk.CTkFont(size=44)).pack(pady=(24, 4))
        ctk.CTkLabel(scroll, text=titulo,
                     font=ctk.CTkFont(family="Inter", size=18, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON,
                     wraplength=440).pack(pady=(0, 6))
        ctk.CTkLabel(scroll, text=subtitulo,
                     font=ctk.CTkFont(family="Inter", size=13),
                     text_color="#5A4D48",
                     wraplength=440, justify="center").pack(pady=(0, 20))

        # Planes
        self._plan_card(scroll,
            nombre="Mensual",
            precio="$9.99 USD/mes",
            descripcion="Cancela cuando quieras",
            plan="mensual",
            destacado=False)

        self._plan_card(scroll,
            nombre="Anual",
            precio="$79 USD/año  (~$6.50/mes)",
            descripcion="Ahorra 35% vs mensual",
            plan="anual",
            destacado=False)

        self._plan_card(scroll,
            nombre="Vitalicio ❤️",
            precio="$249 USD — pago único",
            descripcion="Un solo pago. El gemelo vive para siempre.\nIdeal si el tiempo es lo que más importa.",
            plan="vitalicio",
            destacado=True)

        # Separador
        ctk.CTkFrame(scroll, height=1, fg_color=COLOR_SIDEBAR_SELECTED).pack(
            fill="x", padx=20, pady=(16, 16))

        # Sección de código de activación
        ctk.CTkLabel(scroll, text="¿Ya tienes un código de activación?",
                     font=ctk.CTkFont(family="Inter", size=13, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON).pack(anchor="w", padx=20)
        ctk.CTkLabel(scroll,
                     text="Recibes el código por email después de pagar.",
                     font=ctk.CTkFont(family="Inter", size=11), text_color="#5A4D48").pack(
                     anchor="w", padx=20, pady=(2, 10))

        codigo_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        codigo_frame.pack(fill="x", padx=20, pady=(0, 6))

        self.entry_codigo = ctk.CTkEntry(
            codigo_frame,
            placeholder_text="ESSENZ-VIT-XXXX",
            font=ctk.CTkFont(family="Courier", size=13),
            fg_color=COLOR_SIDEBAR,
            text_color=COLOR_TEXTO_MARRON,
            border_color=COLOR_SIDEBAR_SELECTED,
            placeholder_text_color="#A59D95",
            height=40
        )
        self.entry_codigo.pack(side="left", fill="x", expand=True, padx=(0, 8))

        ctk.CTkButton(
            codigo_frame, text="Activar",
            width=90, height=40,
            fg_color=COLOR_TERRACOTA,
            hover_color=COLOR_TERRACOTA_HOVER,
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            command=self._activar
        ).pack(side="right")

        self.lbl_resultado = ctk.CTkLabel(
            scroll, text="",
            font=ctk.CTkFont(family="Inter", size=12), text_color="#5A4D48")
        self.lbl_resultado.pack(pady=(0, 8))

        # Cerrar (solo si no es expirada)
        if self.motivo != "expirada":
            ctk.CTkButton(
                scroll,
                text="Seguir con la versión gratuita",
                height=34,
                fg_color="transparent",
                text_color="#5A4D48",
                hover_color=COLOR_SIDEBAR,
                font=ctk.CTkFont(family="Inter", size=11),
                command=self.destroy
            ).pack(pady=(0, 20))

    def _plan_card(self, parent, nombre, precio, descripcion, plan, destacado):
        card = ctk.CTkFrame(
            parent,
            fg_color=COLOR_SIDEBAR,
            border_width=2 if destacado else 1,
            border_color=COLOR_ORO if destacado else COLOR_SIDEBAR_SELECTED
        )
        card.pack(fill="x", padx=20, pady=(0, 8))

        fila = ctk.CTkFrame(card, fg_color="transparent")
        fila.pack(fill="x", padx=14, pady=12)

        # Info
        info = ctk.CTkFrame(fila, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(info, text=nombre,
                     font=ctk.CTkFont(family="Inter", size=13, weight="bold"),
                     text_color=COLOR_TEXTO_MARRON,
                     anchor="w").pack(anchor="w")
        ctk.CTkLabel(info, text=precio,
                     font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
                     text_color=COLOR_ORO if destacado else COLOR_TERRACOTA,
                     anchor="w").pack(anchor="w")
        ctk.CTkLabel(info, text=descripcion,
                     font=ctk.CTkFont(family="Inter", size=11),
                     text_color="#5A4D48",
                     anchor="w",
                     justify="left",
                     wraplength=260).pack(anchor="w", pady=(2,0))

        # Botón
        ctk.CTkButton(
            fila,
            text="Comprar",
            width=90, height=36,
            fg_color=COLOR_ORO if destacado else COLOR_TERRACOTA,
            hover_color=COLOR_ORO_HOVER if destacado else COLOR_TERRACOTA_HOVER,
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            command=lambda p=plan: self._ir_a_pagar(p)
        ).pack(side="right", padx=(12, 0))

    def _ir_a_pagar(self, plan):
        url = URLS_PAGO.get(plan, "https://essenz.app")
        webbrowser.open(url)
        self.lbl_resultado.configure(
            text="Se abrió la página de pago en tu navegador.\nDespués de pagar, pega tu código arriba.",
            text_color="gray"
        )

    def _activar(self):
        codigo = self.entry_codigo.get().strip()
        if not codigo:
            self.lbl_resultado.configure(
                text="Por favor escribe tu código de activación.", text_color="orange")
            return

        self.lbl_resultado.configure(text="Validando...", text_color="gray")
        self.update()

        exito, resultado = self.gestor.activar(codigo)

        if exito:
            plan = resultado
            plan_nombre = {
                "vitalicio": "Essenz Vitalicio",
                "mensual": "Essenz Mensual",
                "anual": "Essenz Anual"
            }.get(plan, "Essenz")

            self.lbl_resultado.configure(
                text=f"✅ ¡Activado! {plan_nombre} está listo.",
                text_color="green")
            self.after(1500, self._cerrar_activado)
        else:
            self.lbl_resultado.configure(
                text=f"❌ {resultado}", text_color="red")

    def _cerrar_activado(self):
        if self.callback:
            self.callback()
        self.destroy()