"""
Mi Legado — gemelo_digital.py
El corazón del gemelo digital. Busca recuerdos relevantes
y genera respuestas en primera persona usando Claude.
"""

import os
import json
import numpy as np
from anthropic import Anthropic
from dotenv import load_dotenv
from drive_manager import DriveManager

load_dotenv()

class GemeloDigital:
    def __init__(self):
        self.cliente = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.dm = DriveManager()
        print("  ✓ Gemelo digital listo")

    # ─── BUSCAR RECUERDOS RELEVANTES ────────────────────────────

    def buscar_recuerdos(self, pregunta, max_resultados=3):
        """
        Búsqueda simple por palabras clave.
        (En Día 5 agregaremos búsqueda semántica con embeddings)
        """
        indice, _ = self.dm.leer_indice()
        momentos = indice.get('momentos', [])
        conocimientos = indice.get('conocimientos', [])

        if not momentos and not conocimientos:
            return []

        pregunta_lower = pregunta.lower()
        palabras = set(pregunta_lower.split())

        resultados = []

        for m in momentos:
            # Texto a buscar: título + lugar + personas + tags + transcripción
            texto_busqueda = " ".join([
                m.get('titulo', ''),
                m.get('lugar', {}).get('texto', ''),
                " ".join(m.get('personas', [])),
                " ".join(m.get('tags', [])),
                m.get('transcripcion', '') or '',
                m.get('texto_libre', '') or ''
            ]).lower()

            # Cuenta cuántas palabras de la pregunta aparecen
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

        # Ordena por relevancia y devuelve los mejores
        resultados.sort(key=lambda x: x['score'], reverse=True)
        return resultados[:max_resultados]

    # ─── CONSTRUIR CONTEXTO ─────────────────────────────────────

    def construir_contexto(self, recuerdos, indice):
        """Arma el bloque de contexto que Claude va a recibir."""
        owner = indice.get('owner', {})
        nombre = owner.get('name', 'el usuario')
        bio = owner.get('bio_libre', '')

        bloques = []

        # Identidad
        bloques.append(f"[IDENTIDAD]\nNombre: {nombre}")
        if bio:
            bloques.append(f"[BIO]\n{bio}")

        # Recuerdos encontrados
        for r in recuerdos:
            if r['tipo'] == 'momento':
                m = r['datos']
                fecha = m.get('fecha', '')
                titulo = m.get('titulo', '')
                lugar = m.get('lugar', {}).get('texto', '')
                personas = ", ".join(m.get('personas', []))
                transcripcion = m.get('transcripcion', '') or ''
                texto_libre = m.get('texto_libre', '') or ''
                contenido = transcripcion or texto_libre

                bloque = f"[RECUERDO: {titulo}]\n"
                bloque += f"Fecha: {fecha}\n"
                if lugar:
                    bloque += f"Lugar: {lugar}\n"
                if personas:
                    bloque += f"Personas: {personas}\n"
                if contenido:
                    bloque += f"Historia: {contenido}"

                bloques.append(bloque)

            elif r['tipo'] == 'conocimiento':
                c = r['datos']
                bloque = f"[CONOCIMIENTO: {c.get('titulo', '')}]\n"
                bloque += c.get('contenido', '')
                bloques.append(bloque)

        return "\n\n".join(bloques)

    # ─── RESPONDER ──────────────────────────────────────────────

    def responder(self, pregunta, historial=None):
        """
        Genera una respuesta del gemelo basada en los recuerdos.
        historial: lista de mensajes previos para conversación continua.
        """
        # 1. Busca recuerdos relevantes
        recuerdos = self.buscar_recuerdos(pregunta)
        indice, _ = self.dm.leer_indice()
        owner = indice.get('owner', {})
        nombre = owner.get('name', 'yo')

        # 2. Construye el contexto
        contexto = self.construir_contexto(recuerdos, indice)

        # 3. System prompt — define la personalidad del gemelo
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

        # 4. Construye los mensajes
        mensajes = historial or []
        mensajes.append({"role": "user", "content": pregunta})

        # 5. Llama a Claude
        respuesta = self.cliente.messages.create(
            model="claude-haiku-4-5",
            max_tokens=1000,
            system=system_prompt,
            messages=mensajes
        )

        texto_respuesta = respuesta.content[0].text

        # 6. Agrega la respuesta al historial para conversación continua
        mensajes.append({"role": "assistant", "content": texto_respuesta})

        return texto_respuesta, mensajes, recuerdos