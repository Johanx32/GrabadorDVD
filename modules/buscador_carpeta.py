import os
from config_rutas import ruta_aspirante_por_ruta_archivos


def buscar_carpeta_por_cedula(ruta_archivos_db, cedula):
    """
    Retorna la ruta absoluta:
      data\\ASPIRANTES\\<ruta_archivos_db>\\<cedula>
    """
    carpeta = ruta_aspirante_por_ruta_archivos(ruta_archivos_db, cedula)

    if not os.path.exists(carpeta):
        raise FileNotFoundError(
            "No existe carpeta del aspirante.\n\n"
            f"Ruta (BD): {ruta_archivos_db}\n"
            f"Cédula: {cedula}\n\n"
            f"Ruta esperada:\n{carpeta}\n\n"
            "Estructura requerida:\n"
            "data\\ASPIRANTES\\ACUEDUCTO\\<cedula>\\"
        )
    return carpeta


def listar_contenido_carpeta(ruta_carpeta):
    """
    ✅ Retorna SOLO los nombres de los archivos dentro de la carpeta (primer nivel)
    """
    if not os.path.isdir(ruta_carpeta):
        return []

    return sorted([
        f
        for f in os.listdir(ruta_carpeta)
        if os.path.isfile(os.path.join(ruta_carpeta, f))
    ])
