import subprocess

imgburn = r"C:\Program Files (x86)\ImgBurn\ImgBurn.exe"

cmd = [
    imgburn,
    "/MODE", "BUILD",
    "/BUILDMODE", "IMAGEFILE",
    "/SRC", r"C:\Users\JOHAN FONSECA\Desktop\ACUEDUCTO\1000123456",
    "/DEST", r"C:\Users\JOHAN_FONSECA\Desktop\PRUEBA.iso",
    "/FILESYSTEM", "UDF",
    "/UDF", "YES",
    "/UDFREV", "1.02",
    "/VOLUMELABEL", "1000123456",
    "/START",
    "/CLOSE",
    "/EXIT",
    "/LOG", r"C:\imgburn_test.log",
]

subprocess.run(cmd, check=True)
print("✅ ISO de prueba creado")
