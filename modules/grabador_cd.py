import os
import shutil
import subprocess
import time
import ctypes
import hashlib

import win32con
import win32gui


# ============================================================
# OCULTAR VENTANAS DE IMGBURN (MODO SILENCIOSO)
# ============================================================
def ocultar_ventanas_imgburn():
    posibles = ["ImgBurn", "Build", "Write", "ISO", "Queue"]
    for nombre in posibles:
        hwnd = win32gui.FindWindow(None, nombre)
        if hwnd:
            win32gui.ShowWindow(hwnd, win32con.SW_HIDE)


def ocultar_en_segundo_plano():
    for _ in range(60):
        ocultar_ventanas_imgburn()
        time.sleep(0.05)


# ============================================================
# DETECTAR UNIDAD DVD
# ============================================================
def detectar_unidad_cd():
    try:
        import win32com.client
        fso = win32com.client.Dispatch("Scripting.FileSystemObject")
        drives = fso.Drives

        for d in drives:
            if d.DriveType == 4:  # CD/DVD
                unidad = d.Path + "\\"
                print("✓ Unidad detectada:", unidad)
                return unidad

    except Exception as e:
        print("❌ Error detectando unidad:", e)

    return None


# ============================================================
# DETECTAR SI HAY DVD INSERTADO
# ============================================================
def hay_cd_insertado(unidad):
    try:
        import pythoncom
        pythoncom.CoInitialize()
        import win32com.client

        letra = unidad[0].upper()

        wmi = win32com.client.Dispatch("WbemScripting.SWbemLocator")
        servicio = wmi.ConnectServer(".", "root\\cimv2")
        resultado = servicio.ExecQuery("SELECT * FROM Win32_CDROMDrive")

        for d in resultado:
            if d.Drive and d.Drive[0].upper() == letra:
                return bool(d.MediaLoaded)

    except Exception as e:
        print("❌ Error WMI:", e)

    return False


# ============================================================
# ¿EL DVD YA TIENE DATOS?
# ============================================================
def cd_ya_grabado(unidad, esperar_segundos=1):
    try:
        time.sleep(esperar_segundos)
        for _, _, files in os.walk(unidad):
            if files:
                return True
        return False
    except Exception:
        return False


# ============================================================
# COPIAR ARCHIVOS A CD_TEMP
# ============================================================
def preparar_archivos(ruta_carpeta, nombre_carpeta=None):
    from config_portable import load_cfg, abs_path, ensure_dirs

    cfg = load_cfg()
    ensure_dirs(cfg)

    base_temp = abs_path(cfg["RUTAS"].get("CARPETA_TEMP", "data/CD_TEMP"))

    if os.path.exists(base_temp):
        shutil.rmtree(base_temp)

    os.makedirs(base_temp, exist_ok=True)

    if nombre_carpeta:
        destino = os.path.join(base_temp, str(nombre_carpeta))
        os.makedirs(destino, exist_ok=True)
    else:
        destino = base_temp

    for nombre in os.listdir(ruta_carpeta):
        origen = os.path.join(ruta_carpeta, nombre)
        destino_final = os.path.join(destino, nombre)

        if os.path.isdir(origen):
            shutil.copytree(origen, destino_final, dirs_exist_ok=True)
        else:
            shutil.copy2(origen, destino_final)

    print("✓ Archivos copiados a:", destino)
    return destino


# ============================================================
# GRABAR DVD (IMGBURN) — ESPERA REAL
# ============================================================
def grabar_cd(carpeta, unidad, debug=False):
    from config_portable import load_cfg, abs_path, ensure_dirs

    cfg = load_cfg()
    ensure_dirs(cfg)

    imgburn = abs_path(cfg["RUTAS"].get("IMGBURN", "tools/ImgBurn/ImgBurn.exe"))
    if not os.path.exists(imgburn):
        print("❌ ImgBurn no encontrado:", imgburn)
        return -1

    unidad_destino = unidad[0].upper() + ":"
    nombre_volumen = os.path.basename(os.path.normpath(carpeta)) or "DVD_DATA"

    comando = [
        imgburn,
        "/MODE", "BUILD",
        "/BUILDMODE", "DEVICE",
        "/SRC", carpeta,
        "/DEST", unidad_destino,

        "/FILESYSTEM", "UDF",
        "/UDF", "YES",
        "/UDFREV", "1.02",

        "/VOLUMELABEL", nombre_volumen,
        "/ROOTFOLDER", "YES",
        "/OVERWRITE", "YES",

        "/SPEED", "8x",      
        "/OPC", "NO",        
        "/VERIFY", "NO",
        "/EJECT", "NO",

        "/START",
        "/NOIMAGEDETAILS",
        "/LOG", "NUL"          # evita escritura lenta a disco
    ]

    if not debug:
        comando += ["/SUPPRESSPROMPTS", "/CLOSE", "/EXIT"]

    print("🔥 Ejecutando ImgBurn:", " ".join(comando))

    proceso = subprocess.Popen(
        comando,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    ocultar_en_segundo_plano()

    rc = proceso.wait()
    print("✓ ImgBurn finalizó. ReturnCode:", rc)
    return rc


# ============================================================
# HASH / MAPEO
# ============================================================
def _hash_archivo(ruta, chunk_size=65536):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        while True:
            data = f.read(chunk_size)
            if not data:
                break
            h.update(data)
    return h.hexdigest()


def _mapear_archivos(root):
    mapa = {}
    for dirpath, _, filenames in os.walk(root):
        for nombre in filenames:
            ruta = os.path.join(dirpath, nombre)
            rel = os.path.relpath(ruta, root).replace("\\", "/").lower()
            try:
                mapa[rel] = (_hash_archivo(ruta), os.path.getsize(ruta))
            except Exception:
                pass
    return mapa


# ============================================================
# VERIFICACIÓN BIT A BIT
# ============================================================
def verificar_cd_bit_a_bit(carpeta_src, unidad, esperar_segundos=3):
    print("⌛ Verificando DVD (bit a bit)...")
    time.sleep(esperar_segundos)

    nombre = os.path.basename(os.path.normpath(carpeta_src))
    destino = os.path.join(unidad, nombre)
    root_dst = destino if os.path.exists(destino) else unidad

    src = _mapear_archivos(carpeta_src)
    dst = _mapear_archivos(root_dst)

    if not src:
        print("❌ No hay archivos en origen.")
        return False
    if not dst:
        print("❌ No hay archivos en DVD.")
        return False

    if src.keys() != dst.keys():
        print("❌ Archivos no coinciden entre origen y DVD.")
        return False

    for k in src:
        if src[k] != dst[k]:
            print("❌ Diferencia en:", k)
            return False

    print("✅ Verificación bit a bit OK.")
    return True


# ============================================================
# EXPULSAR BANDEJA (MCI + FALLBACK)
# ============================================================
def _mci(cmd: str):
    return ctypes.windll.winmm.mciSendStringW(cmd, None, 0, None)


def expulsar_bandeja(unidad):
    letra = unidad[0].upper()
    alias = f"cdrom_{letra}"

    # 1) MCI
    try:
        # Abrir alias
        _mci(f"open {letra}: type CDAudio alias {alias}")
        # Expulsar
        _mci(f"set {alias} door open")
        # Cerrar alias (IMPORTANTE)
        _mci(f"close {alias}")
        print("📤 Bandeja expulsada (MCI).")
        return True
    except Exception as e:
        print("⚠️ MCI eject falló:", e)
        try:
            _mci(f"close {alias}")
        except Exception:
            pass

    # 2) Shell fallback
    try:
        import win32com.client
        shell = win32com.client.Dispatch("Shell.Application")
        shell.Namespace(17).ParseName(f"{letra}:").InvokeVerb("Eject")
        print("📤 Bandeja expulsada (fallback Shell).")
        return True
    except Exception as e:
        print("❌ No se pudo expulsar (fallback Shell):", e)

    return False


def expulsar_bandeja_con_reintentos(unidad, reintentos=6, espera=0.15, intentos=None):
    """
    Expulsión RÁPIDA.
    - Compatibilidad: si alguien llama con intentos=..., lo usamos.
    - No hace os.listdir() (eso es lo que te demoraba muchísimo).
    - Backoff suave: 0.15s, 0.25s, 0.35s...
    """
    if intentos is not None:
        reintentos = int(intentos)

    # Intento inmediato
    if expulsar_bandeja(unidad):
        return True

    delay = float(espera)
    for i in range(reintentos - 1):
        time.sleep(delay)
        if expulsar_bandeja(unidad):
            return True
        delay = min(delay + 0.12, 0.9)  # backoff suave (máx 0.9s)

    return False

def dvd_esta_en_blanco_imapi(unidad: str):
    """
    Retorna:
      True  -> DVD está en blanco (virgen)
      False -> DVD NO está en blanco (tiene info / ya fue usado)
      None  -> No se pudo determinar (drive no listo / error)
    """
    try:
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()

        letra = unidad[0].upper() + ":"

        # Recorder (unidad)
        rec = win32com.client.Dispatch("IMAPI2.MsftDiscRecorder2")
        rec.InitializeDiscRecorder(letra)

        # Formato de datos
        fmt = win32com.client.Dispatch("IMAPI2.MsftDiscFormat2Data")
        fmt.Recorder = rec

        # Si no soporta / no hay media aún
        if not fmt.IsRecorderSupported(rec):
            return None

        # Flags reales
        # MediaPhysicallyBlank: virgen de fábrica
        # MediaHeuristicallyBlank: Windows considera que está en blanco
        if bool(fmt.MediaPhysicallyBlank) or bool(fmt.MediaHeuristicallyBlank):
            return True

        return False

    except Exception as e:
        # Muy común cuando “drive not ready”
        # print("IMAPI blank check error:", e)
        return None
    finally:
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass
