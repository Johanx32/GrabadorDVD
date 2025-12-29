import os
from time import sleep
import ctypes
from ctypes import wintypes

from PyQt5.QtWidgets import (
    QMainWindow, QLabel, QPushButton, QVBoxLayout, QWidget,
    QMessageBox, QListWidget, QListWidgetItem, QFrame
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QTimer

from modules.grabador_cd import (
    preparar_archivos,
    detectar_unidad_cd,
    hay_cd_insertado,
    cd_ya_grabado,
    verificar_cd_bit_a_bit,
    expulsar_bandeja,
)

from modules.worker_grabacion import GrabacionWorker
from modules.impresora_zebra import generar_zpl, imprimir_zebra
from modules.buscador_carpeta import buscar_carpeta_por_cedula, listar_contenido_carpeta

from database.queries import (
    registrar_historial,
    actualizar_historial,
    obtener_codigo_barras_por_id,
    obtener_codigo_sticker_por_id,   # ✅ NUEVO: para imprimir el sticker correcto
)

from ui.verificacion_window import VerificacionWindow


# ============================================================
# KERNEL32: GetVolumeInformationW (FS: CDFS/UDF/RAW)
# ============================================================
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

GetVolumeInformationW = kernel32.GetVolumeInformationW
GetVolumeInformationW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.LPWSTR,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(wintypes.DWORD),
    wintypes.LPWSTR,
    wintypes.DWORD,
]
GetVolumeInformationW.restype = wintypes.BOOL


def _volume_info(unidad_root: str):
    """
    Retorna (ok, fs_name, vol_label, win_error)
    """
    vol_buf = ctypes.create_unicode_buffer(261)
    fs_buf = ctypes.create_unicode_buffer(261)
    serial = wintypes.DWORD()
    max_comp = wintypes.DWORD()
    fs_flags = wintypes.DWORD()

    ctypes.set_last_error(0)
    ok = GetVolumeInformationW(
        unidad_root,
        vol_buf,
        len(vol_buf),
        ctypes.byref(serial),
        ctypes.byref(max_comp),
        ctypes.byref(fs_flags),
        fs_buf,
        len(fs_buf),
    )

    if ok:
        return True, fs_buf.value.strip(), vol_buf.value.strip(), 0
    else:
        return False, "", "", ctypes.get_last_error()


class GrabacionWindow(QMainWindow):

    def __init__(self, datos, codigo_barras, menu_window=None, userinfo=None, main_window=None):
        super().__init__()

        self.datos = datos
        self.codigo_escaneado = str(codigo_barras).strip()
        self.menu_window = menu_window
        self.main_window = main_window
        self.userinfo = userinfo or {}

        # datos[0] = (id, codigo_barras, nombre, cedula, convocatoria, ruta_archivos)
        self.aspirante_id = self.datos[0][0]
        self.nombre = self.datos[0][2]
        self.cedula = self.datos[0][3]

        # ruta_archivos desde BD
        try:
            self.ruta_archivos_db = str(self.datos[0][5]).strip()
        except Exception:
            self.ruta_archivos_db = ""

        # Código real desde BD; si no hay, usa el escaneado
        codigo_real = obtener_codigo_barras_por_id(self.aspirante_id)
        if not codigo_real:
            QMessageBox.warning(
                self,
                "Código no encontrado",
                "No se encontró un código de barras en la BD para este aspirante.\n"
                "Se usará el código escaneado como respaldo."
            )
            codigo_real = self.codigo_escaneado

        self.codigo_barras = str(codigo_real).strip()

        # Historial
        self.historial_id = registrar_historial(self.aspirante_id)

        self.worker = None
        self.carpeta_encontrada = None
        self.carpeta_temp = None
        self.unidad_cd = None

        # ============================================================
        # ESPERA CD NUEVO
        # ============================================================
        self._esperando_cd = False
        self._unidad_espera = None
        self._blank_hits = 0

        self.timer_cd = QTimer(self)
        self.timer_cd.setInterval(1200)
        self.timer_cd.timeout.connect(self._poll_cd_nuevo)

        self.setWindowTitle("Preparación y Grabación del DVD")
        self.showMaximized()

        self.setStyleSheet("""
            QWidget { background-color:#F4F6FA; font-family:'Segoe UI'; font-size:14px; color:#111827; }
            QFrame#card { background:#FFFFFF; border-radius:18px; border:1px solid #E5E7EB; padding:18px; }

            QPushButton {
                background-color:#F3F4F6; border-radius:12px; padding:12px 14px; font-size:14px;
                border:1px solid #D1D5DB; font-weight:600; text-align:left;
            }
            QPushButton:hover { background-color:#EDEFF3; border:1px solid #C7CDD6; }
            QPushButton:pressed { background-color:#E5E7EB; }
            QPushButton:disabled { background-color:#ECEFF3; border:1px solid #D1D5DB; color:#9CA3AF; }

            QPushButton[primary="true"] { background-color:#2563EB; border:1px solid #2563EB; color:#FFFFFF; }
            QPushButton[primary="true"]:hover { background-color:#1D4ED8; border:1px solid #1D4ED8; }
            QPushButton[primary="true"]:pressed { background-color:#1E40AF; border:1px solid #1E40AF; }
            QPushButton[primary="true"]:disabled { background-color:#93C5FD; border:1px solid #93C5FD; color:#F8FAFC; }

            QListWidget { background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:10px; outline:none; }
            QListWidget::item { padding:10px 10px; margin:4px 2px; border-radius:10px; }
            QListWidget::item:selected { background:#DBEAFE; color:#0F172A; }
            QListWidget::item:hover { background:#F3F4F6; }
        """)

        # ============================================================
        # LAYOUT
        # ============================================================
        root = QVBoxLayout()
        root.setContentsMargins(26, 22, 26, 22)
        root.setSpacing(16)
        root.setAlignment(Qt.AlignTop)

        header = QLabel("Preparación de DVD")
        header.setFont(QFont("Segoe UI", 22, QFont.Bold))
        root.addWidget(header)

        card_info = QFrame()
        card_info.setObjectName("card")
        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(18, 16, 18, 16)
        info_layout.setSpacing(6)

        ruta_html = self.ruta_archivos_db if self.ruta_archivos_db else "<span style='color:#DC2626;'>(vacía)</span>"

        info = QLabel(
            f"<div style='font-size:14px; line-height:1.35;'>"
            f"<b>Nombre:</b> {self.nombre}<br>"
            f"<b>Cédula:</b> {self.cedula}<br>"
            f"<b>Código de barras (BD):</b> {self.codigo_barras}<br>"
            f"<b>Ruta (BD):</b> {ruta_html}"
            f"</div>"
        )
        info.setFont(QFont("Segoe UI", 11))
        info_layout.addWidget(info)

        card_info.setLayout(info_layout)
        root.addWidget(card_info)

        card_steps = QFrame()
        card_steps.setObjectName("card")
        steps_layout = QVBoxLayout()
        steps_layout.setContentsMargins(18, 16, 18, 16)
        steps_layout.setSpacing(10)

        self.btn_expulsar = QPushButton("⏏ Expulsar bandeja")
        self.btn_expulsar.setMinimumHeight(42)
        self.btn_expulsar.clicked.connect(self.expulsar_bandeja_manual)
        steps_layout.addWidget(self.btn_expulsar)

        self.btn_buscar = QPushButton("2. Buscar carpeta del aspirante")
        self.btn_buscar.clicked.connect(self.buscar_carpeta)
        self.btn_buscar.setMinimumHeight(44)
        self.btn_buscar.setProperty("primary", True)
        steps_layout.addWidget(self.btn_buscar)

        self.btn_grabar = QPushButton("3. Grabar DVD")
        self.btn_grabar.setEnabled(False)
        self.btn_grabar.clicked.connect(self.iniciar_grabacion)
        self.btn_grabar.setMinimumHeight(44)
        steps_layout.addWidget(self.btn_grabar)

        self.btn_verificar_cd = QPushButton("4. Verificar DVD (bit a bit)")
        self.btn_verificar_cd.setEnabled(False)
        self.btn_verificar_cd.clicked.connect(self.verificar_cd)
        self.btn_verificar_cd.setMinimumHeight(44)
        steps_layout.addWidget(self.btn_verificar_cd)

        self.btn_verificar = QPushButton("5. Verificación final")
        self.btn_verificar.setEnabled(False)
        self.btn_verificar.clicked.connect(self.abrir_verificacion)
        self.btn_verificar.setMinimumHeight(44)
        steps_layout.addWidget(self.btn_verificar)

        self.btn_menu = QPushButton("⬅ Volver al menú principal")
        self.btn_menu.setMinimumHeight(42)
        self.btn_menu.clicked.connect(self.volver_menu)
        steps_layout.addWidget(self.btn_menu)

        card_steps.setLayout(steps_layout)
        root.addWidget(card_steps)

        card_lista = QFrame()
        card_lista.setMaximumHeight(320)
        lista_layout = QVBoxLayout()
        lista_layout.setContentsMargins(18, 16, 18, 16)
        lista_layout.setSpacing(10)

        lbl_lista = QLabel("Contenido de la carpeta")
        lbl_lista.setFont(QFont("Segoe UI", 12, QFont.Bold))
        lista_layout.addWidget(lbl_lista)

        self.lista_archivos = QListWidget()
        self.lista_archivos.setMinimumHeight(160)
        self.lista_archivos.setMaximumHeight(220)
        lista_layout.addWidget(self.lista_archivos)

        card_lista.setLayout(lista_layout)
        root.addWidget(card_lista)

        container = QWidget()
        container.setLayout(root)
        self.setCentralWidget(container)

    # ============================================================
    # CIERRE
    # ============================================================
    def closeEvent(self, event):
        if self.timer_cd.isActive():
            self.timer_cd.stop()

        if self.menu_window is not None:
            self.menu_window.show()

        if self.main_window is not None:
            try:
                self.main_window.reset_ui()
            except Exception:
                pass

        event.accept()

    # ============================================================
    # DETECCIÓN: ¿DVD grabado o blanco?
    # ============================================================
    def cd_grabado_por_fs(self, unidad: str):
        root = unidad[:3]
        ok, fs, label, err = _volume_info(root)

        if ok:
            fs_up = (fs or "").upper()
            if fs_up in ("CDFS", "UDF", "NTFS", "FAT32", "EXFAT"):
                return True
            if fs_up in ("", "RAW"):
                return False
            return True

        if err in (21,):
            return None
        if err in (1005, 1, 1117, 123):
            return None
        return None

    def cd_ya_grabado_estable(self, unidad, intentos=5, espera=0.4):
        for _ in range(intentos):
            estado = self.cd_grabado_por_fs(unidad)

            if estado is True:
                return True

            if estado is False:
                try:
                    if cd_ya_grabado(unidad, esperar_segundos=0):
                        return True
                except Exception:
                    pass
                return False

            sleep(espera)

        return False  # timeout: asumimos NUEVO

    # ============================================================
    # VOLVER AL MENÚ
    # ============================================================
    def volver_menu(self):
        resp = QMessageBox.question(
            self,
            "Volver al menú",
            "¿Está seguro de volver al menú principal?\n\nEl proceso actual se cancelará.",
            QMessageBox.Yes | QMessageBox.No
        )
        if resp != QMessageBox.Yes:
            return

        if self.timer_cd.isActive():
            self.timer_cd.stop()

        if self.menu_window is not None:
            self.menu_window.show()
            self.close()
            return

        from ui.menu_window import MenuWindow
        self.menu_window = MenuWindow(userinfo=self.userinfo)
        self.menu_window.show()
        self.close()

    # ============================================================
    # VALIDACIÓN DVD (antes de grabar)
    # ============================================================
    def _cd_valido_para_grabar(self, unidad) -> bool:
        if not hay_cd_insertado(unidad):
            QMessageBox.critical(self, "Sin DVD", "Inserte un DVD nuevo.")
            try:
                expulsar_bandeja(unidad)
            except Exception as e:
                print("Error expulsando bandeja (sin DVD):", e)

            QMessageBox.information(
                self, "Esperando DVD",
                "Quedó en espera. Cuando inserte un DVD nuevo, el sistema lo detectará automáticamente."
            )
            self._esperar_cd_nuevo(unidad)
            return False

        estado = self.cd_ya_grabado_estable(unidad)

        if estado is True:
            QMessageBox.critical(
                self, "DVD no válido",
                "El DVD insertado ya contiene información.\nPor favor, inserte un DVD nuevo."
            )
            try:
                expulsar_bandeja(unidad)
            except Exception as e:
                print("Error expulsando bandeja (DVD grabado):", e)

            sleep(1.2)
            self._blank_hits = 0

            QMessageBox.information(
                self, "Esperando DVD",
                "Quedó en espera. Cuando inserte un DVD nuevo, el sistema lo detectará automáticamente."
            )
            self._esperar_cd_nuevo(unidad)
            return False

        return True

    # ============================================================
    # ESPERA DVD NUEVO
    # ============================================================
    def _esperar_cd_nuevo(self, unidad):
        if self._esperando_cd:
            return
        self._esperando_cd = True
        self._unidad_espera = unidad
        self._blank_hits = 0
        self.timer_cd.start()

    def _poll_cd_nuevo(self):
        if not self._esperando_cd or not self._unidad_espera:
            return

        unidad = self._unidad_espera

        # si no hay disco, seguimos esperando
        if not hay_cd_insertado(unidad):
            self._blank_hits = 0
            return

        # validar "grabado vs nuevo"
        try:
            grabado = self.cd_ya_grabado_estable(unidad, intentos=2, espera=0.25)
        except Exception:
            grabado = None

        # si está grabado -> inválido
        if grabado is True:
            QMessageBox.warning(
                self, "DVD no válido",
                "Se detectó un DVD, pero contiene información.\nInserte un DVD nuevo."
            )
            try:
                expulsar_bandeja(unidad)
            except Exception as e:
                print("Error expulsando bandeja:", e)

            sleep(1.2)
            self._blank_hits = 0
            return

        # si aún no está listo, seguimos esperando
        if grabado is None:
            return

        # confirmación por 2 lecturas seguidas
        self._blank_hits += 1
        if self._blank_hits < 2:
            return

        # listo
        self.timer_cd.stop()
        self._esperando_cd = False
        self._unidad_espera = None
        self._blank_hits = 0

        self.btn_grabar.setEnabled(True)
        QMessageBox.information(self, "Listo", "Ya puedes grabar")
        self.btn_grabar.setFocus()

    # ============================================================
    # BUSCAR CARPETA
    # ============================================================
    def buscar_carpeta(self):
        try:
            if not self.ruta_archivos_db:
                QMessageBox.critical(
                    self,
                    "Ruta (BD) vacía",
                    "No llegó 'ruta_archivos' desde la BD.\nVerifique que su SELECT traiga c.ruta_archivos."
                )
                return

            ruta = buscar_carpeta_por_cedula(self.ruta_archivos_db, self.cedula)

        except FileNotFoundError as e:
            QMessageBox.critical(self, "No encontrada", str(e))
            return
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Ocurrió un error buscando carpeta:\n{e}")
            return

        self.carpeta_encontrada = ruta
        self.lista_archivos.clear()

        for nombre_archivo in listar_contenido_carpeta(ruta):
            self.lista_archivos.addItem(QListWidgetItem(nombre_archivo))

        self.btn_grabar.setEnabled(True)
        QMessageBox.information(self, "Correcto", f"Carpeta encontrada:\n{ruta}")

    # ============================================================
    # GRABAR
    # ============================================================
    def iniciar_grabacion(self):
        if not self.carpeta_encontrada:
            QMessageBox.warning(self, "Carpeta no seleccionada", "Busque primero la carpeta del aspirante.")
            return

        unidad = detectar_unidad_cd()
        if not unidad:
            QMessageBox.critical(self, "Error", "No se detectó la unidad DVD.")
            return

        if not self._cd_valido_para_grabar(unidad):
            return

        if self.timer_cd.isActive():
            self.timer_cd.stop()
        self._esperando_cd = False
        self._unidad_espera = None
        self._blank_hits = 0

        self.unidad_cd = unidad
        self.carpeta_temp = preparar_archivos(self.carpeta_encontrada, self.cedula)

        self.btn_grabar.setEnabled(False)
        self.btn_buscar.setEnabled(False)
        self.btn_verificar_cd.setEnabled(False)
        self.btn_verificar.setEnabled(False)

        self.worker = GrabacionWorker(self.carpeta_temp, self.unidad_cd)
        self.worker.progreso.connect(self.actualizar_progreso)
        self.worker.terminado.connect(self.finalizar_grabacion)
        self.worker.start()

        QMessageBox.information(self, "Grabando", "La grabación ha iniciado.")

    def actualizar_progreso(self, p):
        self.btn_grabar.setText(f"3. Grabar DVD   —   Grabando... {p}%")
        if p == 100:
            self.btn_grabar.setText("3. Grabar DVD")

    def finalizar_grabacion(self, exito):
        if not exito:
            QMessageBox.critical(self, "Error", "La grabación falló.")
            self.btn_grabar.setEnabled(True)
            self.btn_buscar.setEnabled(True)
            return

        QMessageBox.information(
            self,
            "Grabación completada",
            "El DVD se grabó correctamente según ImgBurn.\nAhora ejecute la verificación (paso 4)."
        )
        self.btn_verificar_cd.setEnabled(True)

    # ============================================================
    # VERIFICAR (BIT A BIT) + IMPRIMIR STICKER
    # ============================================================
    def verificar_cd(self):
        if not self.unidad_cd or not self.carpeta_temp:
            QMessageBox.critical(self, "Error", "Debe grabar el DVD antes de verificar.")
            return

        QMessageBox.information(self, "Verificación", "Se está verificando Bit a bit")

        ok = verificar_cd_bit_a_bit(self.carpeta_temp, self.unidad_cd)
        if not ok:
            QMessageBox.critical(
                self,
                "Error de verificación",
                "La verificación bit a bit falló.\n"
                "El contenido del DVD no coincide con el origen.\nUse otro DVD e intente nuevamente."
            )
            self.btn_grabar.setEnabled(True)
            self.btn_buscar.setEnabled(True)
            self.btn_verificar_cd.setEnabled(False)
            return

        QMessageBox.information(self, "Verificación correcta", "La verificación bit a bit fue exitosa.")
        actualizar_historial(self.historial_id, cd_grabado=True)

        # ✅ IMPRIMIR CON CODIGO_STICKER (NO carátula)
        codigo_sticker = obtener_codigo_sticker_por_id(self.aspirante_id)
        if not codigo_sticker:
            codigo_sticker = self.codigo_barras

        etiqueta = generar_zpl(self.nombre, self.cedula, str(codigo_sticker).strip())

        ok_print = imprimir_zebra(etiqueta, printer_name="ZDesigner GT800 (EPL) (Copiar 1)")
        if not ok_print:
            QMessageBox.warning(
                self,
                "Impresión",
                "⚠️ El DVD está verificado, pero NO se pudo imprimir el sticker.\n"
                "Revise la impresora y el nombre configurado."
            )
        else:
            actualizar_historial(self.historial_id, sticker_impreso=True)
            QMessageBox.information(self, "Sticker", "✅ Sticker impreso correctamente.")

        self.btn_verificar.setEnabled(True)
        self.btn_verificar_cd.setEnabled(False)

    # ============================================================
    # VERIFICACIÓN FINAL
    # ============================================================
    def abrir_verificacion(self):
        if not self.unidad_cd:
            QMessageBox.critical(self, "Error", "No hay unidad DVD registrada.")
            return

        self.hide()
        self.verif = VerificacionWindow(self.codigo_barras, self.historial_id, self.unidad_cd,
                                        menu_window=self.menu_window, main_window=self.main_window)
        self.verif.destroyed.connect(self._volver_desde_verificacion)
        self.verif.show()

    def _volver_desde_verificacion(self):
        try:
            self.show()
        except Exception:
            pass

    # ============================================================
    # EXPULSAR BANDEJA (BOTÓN)
    # ============================================================
    def expulsar_bandeja_manual(self):
        unidad = self.unidad_cd or detectar_unidad_cd()
        if not unidad:
            QMessageBox.critical(self, "Error", "No se detectó la unidad CD/DVD.")
            return
        try:
            expulsar_bandeja(unidad)
            QMessageBox.information(self, "Bandeja", "✅ Bandeja expulsada.")

            # ✅ dejar esperando para detectar automáticamente el nuevo DVD
            self._esperar_cd_nuevo(unidad)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo expulsar la bandeja:\n{e}")
