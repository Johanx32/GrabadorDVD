import win32com.client

print("=== PRUEBA WMI ===")

try:
    wmi = win32com.client.Dispatch("WbemScripting.SWbemLocator")
    servicio = wmi.ConnectServer(".", "root\\cimv2")

    resultado = servicio.ExecQuery("SELECT * FROM Win32_CDROMDrive")

    for d in resultado:
        print("\nUnidad:", d.Drive)
        print("Descripción:", d.Caption)
        print("MediaLoaded:", d.MediaLoaded)

except Exception as e:
    print("ERROR:", e)
