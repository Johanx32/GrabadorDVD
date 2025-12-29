import os
import sys
import configparser

def app_dir() -> str:
    """Carpeta donde está el .exe (portable) o el proyecto (dev)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def load_cfg() -> configparser.ConfigParser:
    cfg = configparser.ConfigParser()
    ini = os.path.join(app_dir(), "settings.ini")
    if not os.path.exists(ini):
        raise FileNotFoundError(f"❌ Falta settings.ini en: {ini}")
    cfg.read(ini, encoding="utf-8")
    return cfg

def abs_path(rel: str) -> str:
    """Convierte una ruta relativa (con / o \\) en absoluta al lado del exe."""
    rel = (rel or "").replace("/", os.sep).replace("\\", os.sep)
    return os.path.normpath(os.path.join(app_dir(), rel))

# Carga config una vez
cfg = load_cfg()

# ✅ Variable que otros módulos importan
RUTA_BASE_ASPIRANTES = abs_path(cfg["RUTAS"].get("BASE_ASPIRANTES", "data/ASPIRANTES"))
RUTA_TEMP = abs_path(cfg["RUTAS"].get("CARPETA_TEMP", "data/CD_TEMP"))
RUTA_IMGBURN = abs_path(cfg["RUTAS"].get("IMGBURN", "tools/ImgBurn/ImgBurn.exe"))

def asegurar_carpetas():
    os.makedirs(RUTA_BASE_ASPIRANTES, exist_ok=True)
    os.makedirs(RUTA_TEMP, exist_ok=True)

def _safe_folder_name(nombre: str) -> str:
    """Convierte a nombre válido de carpeta en Windows."""
    nombre = (nombre or "").strip()
    if not nombre:
        return ""
    for ch in ['<', '>', ':', '"', '/', '\\', '|', '?', '*']:
        nombre = nombre.replace(ch, "_")
    return nombre.strip().upper()

def _only_digits(s: str) -> str:
    return "".join(ch for ch in str(s).strip() if ch.isdigit())

def ruta_aspirante_por_ruta_archivos(ruta_archivos: str, cedula: str) -> str:
    """
    ✅ SIEMPRE construye:
      data/ASPIRANTES/<RUTA_ARCHIVOS>/<CEDULA>/
    Donde ruta_archivos viene de BD y debe ser tipo: "ACUEDUCTO"
    """
    carpeta_conv = _safe_folder_name(ruta_archivos)  # "ACUEDUCTO"
    cedula = _only_digits(cedula)

    return os.path.normpath(os.path.join(RUTA_BASE_ASPIRANTES, carpeta_conv, cedula))
