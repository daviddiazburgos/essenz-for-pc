"""
Mi Legado / Essenz — gemelo_digital.py
Gemelo digital usando Google Gemini Flash (más económico que Claude).
"""

import os
import json
from dotenv import load_dotenv

load_dotenv()

class GemeloDigital:
    def __init__(self):
        import google.generativeai as genai
        self.genai = genai
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("No se encontró GOOGLE_API_KEY en el archivo .env")

        genai.configure(api_key=api_key)

        # Gemini 2.5 Flash-Lite — el más económico, equivalente a Claude Haiku
        self.modelo = genai.GenerativeModel("gemini-2.5-flash")
        from drive_manager import DriveManager
        self.dm = DriveManager()
        print("  ✓ Gemelo digital listo (Gemini)")

    # ─── BUSCAR RECUERDOS RELEVANTES ────────────────────────────

    def buscar_recuerdos(self, pregunta, max_resultados=3):
        """Búsqueda por palabras clave en el índice."""
        indice, _ = self.dm.leer_indice()
        momentos = indice.get('momentos', [])
        conocimientos = indice.get('conocimientos', [])

        pregunta_lower = pregunta.lower()
        palabras = set(pregunta_lower.split())
        resultados = []

        for m in momentos:
            texto_busqueda = " ".join([
                m.get('titulo', ''),
                m.get('lugar', {}).get('texto', ''),
                " ".join(m.get('personas', [])),
                " ".join(m.get('tags', [])),
                m.get('transcripcion', '') or '',
                m.get('texto_libre', '') or ''
            ]).lower()

            coincidencias = sum(1 for p in palabras if p in texto_busqueda)
            if coincidencias > 0:
                resultados.append({
                    'tipo': 'momento',
                    'datos': m,
                    'score': coincidencias
                })

        for c in conocimientos:
            texto_busqueda = " ".join([
                c.get('titulo', ''),
                c.get('contenido', ''),
                c.get('categoria', '')
            ]).lower()

            coincidencias = sum(1 for p in palabras if p in texto_busqueda)
            if coincidencias > 0:
                resultados.append({
                    'tipo': 'conocimiento',
                    'datos': c,
                    'score': coincidencias
                })

        resultados.sort(key=lambda x: x['score'], reverse=True)
        return resultados[:max_resultados]

    # ─── CONSTRUIR CONTEXTO ─────────────────────────────────────

    def construir_contexto(self, recuerdos, indice):
        """Arma el bloque de contexto para Gemini."""
        owner = indice.get('owner', {})
        nombre = owner.get('name', 'el usuario')
        bio = owner.get('bio_libre', '')

        bloques = [f"[IDENTIDAD]\nNombre: {nombre}"]
        if bio:
            bloques.append(f"[BIO]\n{bio}")

        for r in recuerdos:
            if r['tipo'] == 'momento':
                m = r['datos']
                contenido = m.get('transcripcion', '') or m.get('texto_libre', '') or ''
                bloque = f"[RECUERDO: {m.get('titulo', '')}]\n"
                bloque += f"Fecha: {m.get('fecha', '')}\n"
                lugar = m.get('lugar', {}).get('texto', '')
                if lugar:
                    bloque += f"Lugar: {lugar}\n"
                personas = ", ".join(m.get('personas', []))
                if personas:
                    bloque += f"Personas: {personas}\n"
                if contenido:
                    bloque += f"Historia: {contenido}"
                bloques.append(bloque)

            elif r['tipo'] == 'conocimiento':
                c = r['datos']
                bloques.append(
                    f"[CONOCIMIENTO: {c.get('titulo', '')}]\n{c.get('contenido', '')}")

        return "\n\n".join(bloques)

    # ─── RESPONDER ──────────────────────────────────────────────

    def responder(self, pregunta, historial=None):
        """
        Genera una respuesta del gemelo.
        Gemini maneja el historial de forma diferente a Claude —
        usa una sesión de chat continua.
        """
        indice, _ = self.dm.leer_indice()
        owner = indice.get('owner', {})
        nombre = owner.get('name', 'yo')

        recuerdos = self.buscar_recuerdos(pregunta)
        contexto = self.construir_contexto(recuerdos, indice)

        system_prompt = f"""Eres el gemelo digital de {nombre}.
Hablas en primera persona, exactamente como {nombre} hablaría.
Tu tarea es responder preguntas sobre la vida, recuerdos y experiencias de {nombre}
basándote ÚNICAMENTE en la información que tienes a continuación.

REGLAS IMPORTANTES:
- Habla siempre en primera persona ("yo fui", "recuerdo que", "cuando yo...")
- Sé cálido y conversacional, como si le contaras a un hijo o nieto
- Si no tienes información suficiente sobre algo, dilo honestamente
- No inventes detalles que no estén en los recuerdos
- Mantén el tono humano, no el de una IA

INFORMACIÓN DISPONIBLE:
{contexto}"""

        # Gemini usa chat con historial de mensajes
        # El historial debe alternar user/model
        historial_gemini = historial or []

        chat = self.modelo.start_chat(history=historial_gemini)

        # El system prompt va como primer mensaje de contexto
        mensaje_completo = f"{system_prompt}\n\nPregunta: {pregunta}"

        respuesta = chat.send_message(mensaje_completo)
        texto_respuesta = respuesta.text.strip()

        # Actualiza el historial en formato Gemini
        historial_actualizado = chat.history

        return texto_respuesta, historial_actualizado, recuerdos