"""
Mi Legado — test_momento.py
Prueba agregar y leer momentos desde Drive.
"""

from drive_manager import DriveManager

def main():
    print("\n🌟 Mi Legado — Prueba de momentos")
    print("=" * 40)

    dm = DriveManager()
    print("✓ Conectado a Drive\n")

    # Agrega un momento de prueba
    print("Agregando tu primer momento real...")
    dm.agregar_momento(
        titulo="Mi primer recuerdo en Mi Legado",
        fecha="2025-06-28",
        lugar="Colombia",
        personas=["yo"],
        tags=["inicio", "legado"],
        texto_libre="Hoy comencé a construir Mi Legado. Lo hago por mis padres, que se fueron sin poder dejarme sus historias. Quiero que otras familias no vivan lo mismo."
    )

    # Lee y muestra todos los momentos
    print("\nLeyendo momentos desde Drive...")
    dm.listar_momentos()

    print("=" * 40)
    print("✅ Todo funciona. Tu índice vive en Drive.")
    print("Abre Google Drive y revisa Mi Legado/_sistema/legado_index.json\n")

if __name__ == "__main__":
    main()