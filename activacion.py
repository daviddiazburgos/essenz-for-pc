"""
Mi Legado / Essenz — activacion.py
Sistema de activación por código. Sin backend — valida contra
una lista de códigos en Google Sheets (pública, solo lectura).
"""

import json
import os
import hashlib
import urllib.request
from datetime import datetime, timedelta

# ─── CONFIGURACIÓN ──────────────────────────────────────────────

ARCHIVO_LICENCIA = "licencia.json"

LIMITES_FREE = {
    "max_recuerdos": 10,
    "max_preguntas_gemelo": 20,
    "dias_prueba": 30
}

# URL de tu Google Sheet publicada como CSV (la configuras después)
# Formato de la hoja: columna A = código, columna B = plan, columna C = email
SHEET_URL = "https://docs.google.com/spreadsheets/d/TU_SHEET_ID/export?format=csv&gid=0"

PLANES = {
    "mensual":  {"nombre": "Essenz Mensual",   "precio": "$9.99/mes"},
    "anual":    {"nombre": "Essenz Anual",      "precio": "$79/año"},
    "vitalicio":{"nombre": "Essenz Vitalicio", "precio": "$249 único"},
}


# ─── CLASE PRINCIPAL ────────────────────────────────────────────

class GestorActivacion:

    def __init__(self):
        self.licencia = self._cargar_licencia()

    # ─── CARGAR / GUARDAR ───────────────────────────────────────

    def _cargar_licencia(self):
        """Carga el estado de activación desde el archivo local."""
        if os.path.exists(ARCHIVO_LICENCIA):
            with open(ARCHIVO_LICENCIA, 'r', encoding='utf-8') as f:
                return json.load(f)

        # Primera vez — crea licencia de prueba
        licencia = {
            "estado": "prueba",          # prueba | activa | expirada
            "plan": None,                # mensual | anual | vitalicio
            "codigo": None,
            "fecha_inicio_prueba": datetime.now().isoformat(),
            "fecha_activacion": None,
            "email": None,
            "preguntas_usadas": 0,
            "recuerdos_usados": 0
        }
        self._guardar_licencia(licencia)
        return licencia

    def _guardar_licencia(self, licencia):
        with open(ARCHIVO_LICENCIA, 'w', encoding='utf-8') as f:
            json.dump(licencia, f, ensure_ascii=False, indent=2)
        self.licencia = licencia

    # ─── ESTADO ACTUAL ──────────────────────────────────────────

    def esta_activa(self):
        """Devuelve True si el usuario tiene acceso completo."""
        return self.licencia['estado'] == 'activa'

    def esta_en_prueba(self):
        return self.licencia['estado'] == 'prueba'

    def dias_restantes_prueba(self):
        """Días que quedan en la prueba gratuita."""
        if not self.esta_en_prueba():
            return 0
        inicio = datetime.fromisoformat(self.licencia['fecha_inicio_prueba'])
        fin = inicio + timedelta(days=LIMITES_FREE['dias_prueba'])
        restantes = (fin - datetime.now()).days
        return max(0, restantes)

    def prueba_expirada(self):
        return self.esta_en_prueba() and self.dias_restantes_prueba() == 0

    def puede_agregar_recuerdo(self, total_recuerdos_actuales):
        """Verifica si puede agregar un recuerdo más."""
        if self.esta_activa():
            return True, None
        if self.prueba_expirada():
            return False, "Tu período de prueba ha terminado."
        if total_recuerdos_actuales >= LIMITES_FREE['max_recuerdos']:
            return False, f"Has alcanzado el límite de {LIMITES_FREE['max_recuerdos']} recuerdos en la versión gratuita."
        return True, None

    def puede_preguntar_gemelo(self):
        """Verifica si puede hacer una pregunta al gemelo."""
        if self.esta_activa():
            return True, None
        if self.prueba_expirada():
            return False, "Tu período de prueba ha terminado."
        usadas = self.licencia.get('preguntas_usadas', 0)
        if usadas >= LIMITES_FREE['max_preguntas_gemelo']:
            return False, f"Has usado tus {LIMITES_FREE['max_preguntas_gemelo']} preguntas gratuitas al gemelo."
        return True, None

    def registrar_pregunta(self):
        """Incrementa el contador de preguntas usadas."""
        if not self.esta_activa():
            self.licencia['preguntas_usadas'] = self.licencia.get('preguntas_usadas', 0) + 1
            self._guardar_licencia(self.licencia)

    def preguntas_restantes(self):
        if self.esta_activa():
            return 999
        return max(0, LIMITES_FREE['max_preguntas_gemelo'] - self.licencia.get('preguntas_usadas', 0))

    # ─── ACTIVACIÓN ─────────────────────────────────────────────

    def activar(self, codigo, email=""):
        """
        Valida el código contra Google Sheets y activa la licencia.
        Devuelve (True, plan) o (False, mensaje_error).
        """
        codigo = codigo.strip().upper()

        if not codigo.startswith("ESSENZ-"):
            return False, "El código debe empezar con ESSENZ-"

        # Intenta validar online
        try:
            resultado = self._validar_online(codigo)
            if resultado:
                plan = resultado.get('plan', 'vitalicio')
                self._aplicar_activacion(codigo, plan, email or resultado.get('email', ''))
                return True, plan
            else:
                return False, "Código no válido o ya utilizado."
        except Exception:
            # Sin internet — modo offline (acepta código con formato válido)
            # Útil para activación inicial sin conexión
            return self._activar_offline(codigo, email)

    def _validar_online(self, codigo):
        """Consulta el Google Sheet para verificar el código."""
        try:
            with urllib.request.urlopen(SHEET_URL, timeout=5) as resp:
                contenido = resp.read().decode('utf-8')

            for linea in contenido.strip().split('\n')[1:]:  # salta header
                partes = [p.strip().strip('"') for p in linea.split(',')]
                if len(partes) >= 2:
                    cod_sheet = partes[0].upper()
                    plan_sheet = partes[1].lower() if len(partes) > 1 else 'vitalicio'
                    email_sheet = partes[2] if len(partes) > 2 else ''

                    if cod_sheet == codigo:
                        return {'plan': plan_sheet, 'email': email_sheet}
            return None
        except Exception:
            raise  # propaga para que el caller maneje

    def _activar_offline(self, codigo, email):
        """
        Validación offline básica por estructura del código.
        Formato esperado: ESSENZ-PLAN-XXXX
        Ej: ESSENZ-VIT-A3F9, ESSENZ-MEN-B2K1, ESSENZ-ANU-C5M7
        """
        partes = codigo.split('-')
        if len(partes) != 3:
            return False, "Formato de código inválido. Debe ser ESSENZ-XXX-XXXX"

        prefijos_plan = {
            'VIT': 'vitalicio',
            'MEN': 'mensual',
            'ANU': 'anual'
        }

        plan_codigo = partes[1].upper()
        if plan_codigo not in prefijos_plan:
            return False, "Código no reconocido. Verifica que lo escribiste correctamente."

        plan = prefijos_plan[plan_codigo]
        self._aplicar_activacion(codigo, plan, email)
        return True, plan

    def _aplicar_activacion(self, codigo, plan, email):
        """Aplica la activación a la licencia local."""
        self.licencia.update({
            "estado": "activa",
            "plan": plan,
            "codigo": codigo,
            "fecha_activacion": datetime.now().isoformat(),
            "email": email
        })
        self._guardar_licencia(self.licencia)

    # ─── RESUMEN ────────────────────────────────────────────────

    def resumen(self):
        """Devuelve un dict con la información de estado para mostrar en la UI."""
        if self.esta_activa():
            plan_info = PLANES.get(self.licencia['plan'], {})
            return {
                "estado": "activa",
                "texto": f"✓ {plan_info.get('nombre', 'Essenz')} activado",
                "color": "green",
                "plan": self.licencia['plan']
            }
        elif self.prueba_expirada():
            return {
                "estado": "expirada",
                "texto": "⚠️ Período de prueba terminado",
                "color": "red",
                "plan": None
            }
        else:
            dias = self.dias_restantes_prueba()
            preguntas = self.preguntas_restantes()
            return {
                "estado": "prueba",
                "texto": f"Prueba gratuita — {dias} día(s) restantes · {preguntas} preguntas al gemelo",
                "color": "orange",
                "plan": None
            }