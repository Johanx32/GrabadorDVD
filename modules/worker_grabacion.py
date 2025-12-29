from PyQt5.QtCore import QThread, pyqtSignal
import time
import pythoncom

from modules.grabador_cd import grabar_cd


class GrabacionWorker(QThread):
    progreso = pyqtSignal(int)
    terminado = pyqtSignal(bool)

    # ✅ NUEVAS SEÑALES
    etapa = pyqtSignal(str)     # ej: "verificando_bit_a_bit"
    mensaje = pyqtSignal(str)   # texto libre (opcional)

    def __init__(self, carpeta_temp, unidad_cd, verificar_fn=None):
        """
        carpeta_temp: carpeta usada como /SRC en ImgBurn (CD_TEMP\\CEDULA)
        unidad_cd: letra de unidad, ej. 'D:\\'
        verificar_fn: función opcional para verificación bit a bit
                      (ej: lambda: verificar_cd_bit_a_bit(self.unidad, self.carpeta))
        """
        super().__init__()
        self.carpeta = carpeta_temp
        self.unidad = unidad_cd
        self.verificar_fn = verificar_fn

    def run(self):
        pythoncom.CoInitialize()

        try:
            # Progreso inicial (preparación / arranque ImgBurn)
            for p in range(0, 35, 5):
                self.progreso.emit(p)
                time.sleep(0.15)

            # 1️⃣ GRABAR DVD
            rc = grabar_cd(self.carpeta, self.unidad)

            if rc == -1:
                self.progreso.emit(100)
                self.terminado.emit(False)
                return

            # Progreso final (cierre)
            for p in range(35, 85, 5):
                self.progreso.emit(p)
                time.sleep(0.10)

            print("ReturnCode ImgBurn:", rc)

            # 0 = OK, 2 = OK con advertencias -> éxito
            exito = rc in (0, 2)

            if not exito:
                self.progreso.emit(100)
                self.terminado.emit(False)
                return

            # 2️⃣ VERIFICACIÓN BIT A BIT (si se provee)
            if callable(self.verificar_fn):
                # ✅ alerta/etapa
                self.etapa.emit("verificando_bit_a_bit")
                self.mensaje.emit("Se está verificando Bit a bit")

                ok = bool(self.verificar_fn())
                if not ok:
                    self.progreso.emit(100)
                    self.terminado.emit(False)
                    return

            # cierre final
            self.progreso.emit(100)
            self.terminado.emit(True)

        except Exception as e:
            print("❌ Error en GrabacionWorker:", e)
            self.progreso.emit(100)
            self.terminado.emit(False)

        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass
