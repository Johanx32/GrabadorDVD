import os
import sys
import configparser
from pathlib import Path

def app_dir() -> Path:
    """Folder where the .exe (portable) or source lives."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent

def ini_path() -> Path:
    return app_dir() / "settings.ini"

def load_cfg() -> configparser.ConfigParser:
    cfg = configparser.ConfigParser()
    p = ini_path()
    if not p.exists():
        raise FileNotFoundError(f"❌ No se encontró settings.ini en: {p}")
    cfg.read(p, encoding="utf-8")
    return cfg

def abs_path(rel: str) -> str:
    rel = (rel or "").replace("/", os.sep).replace("\\", os.sep)
    return os.path.normpath(os.path.join(str(app_dir()), rel))

def ensure_dirs(cfg: configparser.ConfigParser) -> None:
    if cfg.has_section("RUTAS"):
        for key in ("CARPETA_TEMP","LOGS","BASE_ASPIRANTES","CARPETA_ISOS","SQLITE_DIR"):
            if cfg.has_option("RUTAS", key):
                os.makedirs(abs_path(cfg["RUTAS"][key]), exist_ok=True)
