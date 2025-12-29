import os
import subprocess
from modules.grabador_cd import detectar_unidad_cd

# RUTA CORRECTA PARA TU PC
IMGBURN_PATH = r"C:\Program Files (x86)\ImgBurn\ImgBurn.exe"

CARPETA = r"C:\TEMP\CD"  # Carpeta donde deben estar los archivos

print("----- PRUEBA DE GRABACIÓN -----")

print("\n1️⃣ Verificando ImgBurn:")
print("ImgBurn existe:", os.path.exists(IMGBURN_PATH))

print("\n2️⃣ Unidad detectada:")
unidad = detectar_unidad_cd()
print("Unidad de CD detectada:", unidad)

print("\n3️⃣ Carpeta temporal contiene:")
if os.path.exists(CARPETA):
    print(os.listdir(CARPETA))
else:
    print("❌ La carpeta C:\\TEMP\\CD no existe")

print("\n4️⃣ Ejecutando ImgBurn en modo prueba...")

comando = [
    IMGBURN_PATH,
    "/MODE", "WRITE",
    "/SRC", CARPETA,
    "/DEST", unidad or "D:",
    "/START",
    "/CLOSE"
]

try:
    resultado = subprocess.run(comando, capture_output=True, text=True)
    print("\n--- STDOUT ---")
    print(resultado.stdout)
    print("\n--- STDERR ---")
    print(resultado.stderr)
    print("\nCódigo de retorno:", resultado.returncode)
except Exception as e:
    print("❌ Error ejecutando ImgBurn:", e)
