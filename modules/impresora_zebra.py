import win32print


def generar_epl(nombre: str, cedula: str, codigo_barras: str) -> str:
    """
    Zebra GT800 (EPL) - Code 128
    Tamaño etiqueta: ~7x5 cm (depende de tu configuración real de etiqueta)
    """

    nombre = (nombre or "").replace('"', "'")
    cedula = (cedula or "").replace('"', "'")
    codigo_barras = (codigo_barras or "").replace('"', "'")

    epl = f"""N
q560
Q406,24
A10,20,0,3,1,1,N,"Nombre: {nombre}"
A10,60,0,3,1,1,N,"Cedula: {cedula}"
B10,120,0,1E,2,4,90,N,"{codigo_barras}"
A10,230,0,3,1,1,N,"{codigo_barras}"
P1
"""
    return epl


# 🔁 Compatibilidad con código antiguo (en tu app llamas generar_zpl)
def generar_zpl(nombre: str, cedula: str, codigo_barras: str) -> str:
    return generar_epl(nombre, cedula, codigo_barras)


def imprimir_zebra(epl: str, printer_name: str | None = None) -> bool:
    """
    Envía EPL en RAW a la impresora Zebra.
    Retorna True si se envió a cola correctamente.
    """
    try:
        if not printer_name:
            printer_name = win32print.GetDefaultPrinter()

        hPrinter = win32print.OpenPrinter(printer_name)
        try:
            # Nota: el nombre del doc es solo una etiqueta visual en la cola
            win32print.StartDocPrinter(hPrinter, 1, ("Etiqueta EPL", None, "RAW"))
            win32print.StartPagePrinter(hPrinter)
            win32print.WritePrinter(hPrinter, epl.encode("latin-1", errors="ignore"))
            win32print.EndPagePrinter(hPrinter)
            win32print.EndDocPrinter(hPrinter)
        finally:
            win32print.ClosePrinter(hPrinter)

        return True

    except Exception as e:
        print("❌ Error imprimiendo Zebra:", e)
        return False

def generar_epl_mesa(mesa: str, cantidad: str) -> str:
    mesa = (mesa or "").replace('"', "'")
    cantidad = (cantidad or "").replace('"', "'")

    epl = f"""N
q560
Q406,24
A30,40,0,5,1,1,N,"MESA: {mesa}"
A30,120,0,4,1,1,N,"CANTIDAD DVDs: {cantidad}"
P1
"""
    return epl
