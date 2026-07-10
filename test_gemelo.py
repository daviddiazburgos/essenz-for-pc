"""
Mi Legado — test_gemelo.py
Conversación interactiva con el gemelo digital.
"""

from gemelo_digital import GemeloDigital

def main():
    print("\n🌟 Mi Legado — Conversación con el gemelo digital")
    print("=" * 40)
    print("Escribe tus preguntas y el gemelo responderá")
    print("basado en los recuerdos guardados en Drive.")
    print("Escribe 'salir' para terminar.\n")

    gemelo = GemeloDigital()
    historial = []

    while True:
        pregunta = input("Tú: ").strip()

        if not pregunta:
            continue

        if pregunta.lower() in ['salir', 'exit', 'quit']:
            print("\nHasta pronto.\n")
            break

        print("\nGemelo: ", end="", flush=True)

        respuesta, historial, recuerdos = gemelo.responder(pregunta, historial)

        print(respuesta)

        # Muestra qué recuerdos usó (útil para depurar)
        if recuerdos:
            titulos = [r['datos'].get('titulo', '?') for r in recuerdos]
            print(f"\n  [basado en: {', '.join(titulos)}]")

        print()

if __name__ == "__main__":
    main()