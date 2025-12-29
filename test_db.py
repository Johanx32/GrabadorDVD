from database.queries import registrar_historial, actualizar_historial
import sqlite3

# Inserta un historial falso
historial_id = registrar_historial(1)  # usa un aspirante_id que exista
print("Historial creado:", historial_id)

# Actualiza con TRUE / FALSE
actualizar_historial(
    historial_id,
    cd_grabado=True,
    sticker_impreso=True,
    verificado=True
)

print("✔ Actualización SQLite OK")
