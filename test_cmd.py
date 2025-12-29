import subprocess
import os

carpeta = os.path.join(os.environ["USERPROFILE"], "Documents", "CD_TEMP")
unidad = "D:\\"
imgburn_path = r"C:\Program Files (x86)\ImgBurn\ImgBurn.exe"

cmd = [
    imgburn_path,
    "/MODE", "BUILD",
    "/BUILDMODE", "DEVICE",
    "/SRC", carpeta,
    "/DEST", unidad,
    "/FILESYSTEM", "ISO9660",
    "/START",
    "/NOIMAGEDETAILS",
    "/OVERWRITE", "YES",
    "/VERIFY", "NO",
    "/CLOSE"
]

print("Ejecutando comando:")
print(" ".join(cmd))

subprocess.run(cmd)
