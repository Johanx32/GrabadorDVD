import win32print

IMPRESORA_ZEBRA = "ZDesigner GT800 (ZPL)"  # ⚠ ajusta al nombre exacto

zpl = """
^XA
^CF0,40
^FO50,40^FDPRUEBA ZEBRA OK^FS
^FO50,90^FDSticker de prueba^FS
^FO50,140^FDFecha:^FS
^FO50,180^FD2025-01-10^FS
^XZ
"""

try:
    hPrinter = win32print.OpenPrinter(IMPRESORA_ZEBRA)
    hJob = win32print.StartDocPrinter(hPrinter, 1, ("Test Zebra", None, "RAW"))
    win32print.StartPagePrinter(hPrinter)
    win32print.WritePrinter(hPrinter, zpl.encode("utf-8"))
    win32print.EndPagePrinter(hPrinter)
    win32print.EndDocPrinter(hPrinter)
    win32print.ClosePrinter(hPrinter)

    print("✅ Sticker enviado correctamente a la Zebra")

except Exception as e:
    print("❌ Error imprimiendo:", e)
