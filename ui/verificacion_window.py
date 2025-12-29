import os
import sys
import subprocess

from PyQt5.QtWidgets import (
    QMainWindow, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QWidget, QMessageBox, QFrame, QHBoxLayout
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QTimer

from database.queries import (
    actualizar_historial,
    obtener_aspirante_id_por_codigo,
    obtener_aspirante_id_por_historial,
    obtener_nombre_cedula_por_id,
    obtener_codigo_sticker_por_id
)

from modules.grabador_cd import expulsar_bandeja_con_reintentos
from modules.impresora_zebra import generar_zpl, imprimir_zebra


class VerificacionWindow(QMainWindow):

    def __init__(self, codigo_original, historial_id, unidad_cd, menu_window=None, main_window=None):
        super().__init__()

        self.codigo_original = str(codigo_original).strip() if codigo_original else ""
        self.historial_id = historial_id
        self.unidad_cd = unidad_cd

        self.menu_window = menu_window
        self.main_window = main_window

        self.setWindowTitle("Verificación Final del Proceso")
        self.setMinimumSize(720, 520)
        QTimer.singleShot(0, self.showMaximized)

        self.setStyleSheet("""
            QWidget { background-color: #F4F6FA; font-family: 'Segoe UI'; font-size: 14px; color: #111827; }
            QFrame#card { background: #FFFFFF; border-radius: 18px; border: 1px solid #E5E7EB; padding: 18px; }

            QLabel#title { font-size: 22px; font-weight: 800; }
            QLabel#subtitle { color: #4B5563; font-size: 13px; }

            QLineEdit {
                background: #FFFFFF;
                border: 1px solid #D1D5DB;
                border-radius: 12px;
                padding: 12px 14px;
                font-size: 14px;
            }
            QLineEdit:focus { border: 2px solid #2563EB; padding: 11px 13px; background: #FBFDFF; }

            QPushButton {
                background-color: #F3F4F6;
                border-radius: 12px;
                padding: 12px 14px;
                font-size: 14px;
                border: 1px solid #D1D5DB;
                font-weight: 700;
                text-align: center;
            }
            QPushButton[primary="true"] { background-color: #2563EB; border: 1px solid #2563EB; color: #FFFFFF; }
            QPushButton[success="true"] { background-color: #16A34A; border: 1px solid #16A34A; color: #FFFFFF; }

            QLabel#badge { background: #EEF2FF; border: 1px solid #E0E7FF; color: #3730A3; padding: 8px 12px; border-radius: 999px; font-weight: 700; }
            QLabel#badge_ok { background: #ECFDF5; border: 1px solid #A7F3D0; color: #065F46; padding: 8px 12px; border-radius: 999px; font-weight: 800; }
            QLabel#badge_bad { background: #FEF2F2; border: 1px solid #FECACA; color: #991B1B; padding: 8px 12px; border-radius: 999px; font-weight: 800; }
        """)

        # Guardamos el sticker validado (solo después de verificar)
        self.codigo_sticker_ok = None

        layout = QVBoxLayout()
        layout.setContentsMargins(28, 22, 28, 22)
        layout.setSpacing(14)
        layout.setAlignment(Qt.AlignTop)

        titulo = QLabel("Verificación final")
        titulo.setObjectName("title")
        layout.addWidget(titulo)

        subtitulo = QLabel(
            "1) Escanee el código de la <b>CARÁTULA</b><br>"
            "2) Escanee el código del <b>STICKER</b><br><br>"
            "✅ Ambos deben pertenecer al <b>MISMO aspirante</b>."
        )
        subtitulo.setObjectName("subtitle")
        subtitulo.setWordWrap(True)
        subtitulo.setTextFormat(Qt.RichText)
        layout.addWidget(subtitulo)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(12)

        badge_row = QHBoxLayout()
        badge_row.setSpacing(10)

        self.lbl_estado = QLabel("Esperando códigos…")
        self.lbl_estado.setObjectName("badge")
        self.lbl_estado.setAlignment(Qt.AlignCenter)
        badge_row.addWidget(self.lbl_estado, alignment=Qt.AlignLeft)
        badge_row.addStretch(1)
        card_layout.addLayout(badge_row)

        self.input_caratula = QLineEdit()
        self.input_caratula.setPlaceholderText("Escanee código de la carátula…")
        self.input_caratula.setMinimumHeight(46)
        self.input_caratula.setFont(QFont("Segoe UI", 11))
        card_layout.addWidget(self.input_caratula)

        self.input_sticker = QLineEdit()
        self.input_sticker.setPlaceholderText("Escanee código del sticker…")
        self.input_sticker.setMinimumHeight(46)
        self.input_sticker.setFont(QFont("Segoe UI", 11))
        card_layout.addWidget(self.input_sticker)

        # Botones
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_verificar = QPushButton("✅ Verificar códigos")
        self.btn_verificar.setMinimumHeight(46)
        self.btn_verificar.setProperty("primary", True)
        self.btn_verificar.clicked.connect(self.verificar)
        btn_row.addWidget(self.btn_verificar)

        # ✅ Reimprimir SIEMPRE habilitado (no depende de verificación)
        self.btn_reimprimir = QPushButton("🖨 Reimprimir sticker")
        self.btn_reimprimir.setMinimumHeight(46)
        self.btn_reimprimir.setEnabled(True)
        self.btn_reimprimir.clicked.connect(self.reimprimir_sticker)
        btn_row.addWidget(self.btn_reimprimir)

        self.btn_empacar = QPushButton("📦 Empacar DVD")
        self.btn_empacar.setMinimumHeight(46)
        self.btn_empacar.setEnabled(False)  # ✅ Solo después de verificar
        self.btn_empacar.setProperty("success", True)
        self.btn_empacar.clicked.connect(self.abrir_guardar_window)
        btn_row.addWidget(self.btn_empacar)

        card_layout.addLayout(btn_row)

        layout.addWidget(card)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # UX: enter en sticker -> verifica
        self.input_sticker.returnPressed.connect(self.verificar)
        QTimer.singleShot(250, self.input_caratula.setFocus)

    # =========================
    # VERIFICAR (NO imprime sticker)
    # =========================
    def verificar(self):
        codigo_caratula = self.input_caratula.text().strip()
        codigo_sticker = self.input_sticker.text().strip()

        if not codigo_caratula or not codigo_sticker:
            QMessageBox.warning(self, "Campos vacíos", "Debe escanear ambos códigos.")
            return

        id1 = obtener_aspirante_id_por_codigo(codigo_caratula)
        id2 = obtener_aspirante_id_por_codigo(codigo_sticker)

        if not id1 or not id2:
            self._estado_bad("Uno de los códigos no existe en la BD.")
            return

        if id1 != id2:
            self._estado_bad("Los códigos pertenecen a aspirantes diferentes.")
            return

        aspirante_hist = obtener_aspirante_id_por_historial(self.historial_id)
        if aspirante_hist and aspirante_hist != id1:
            self._estado_bad(
                "⚠️ Los códigos son válidos entre sí, pero NO corresponden al aspirante del proceso actual.\n"
                "Verifique que no esté mezclando carátulas/stickers."
            )
            return

        # ✅ marcar verificado
        actualizar_historial(self.historial_id, verificado=True)

        self.codigo_sticker_ok = codigo_sticker  # ✅ se usará para empacar

        self.lbl_estado.setText("✔ Códigos válidos: mismo aspirante")
        self.lbl_estado.setObjectName("badge_ok")
        self.lbl_estado.style().unpolish(self.lbl_estado)
        self.lbl_estado.style().polish(self.lbl_estado)

        self.input_caratula.setEnabled(False)
        self.input_sticker.setEnabled(False)
        self.btn_verificar.setEnabled(False)

        # ✅ expulsar bandeja
        try:
            expulsar_bandeja_con_reintentos(self.unidad_cd, intentos=6, espera=0.8)
        except Exception as e:
            print("Error expulsando bandeja:", e)

        QMessageBox.information(
            self,
            "Verificado",
            "✅ Los códigos pertenecen al mismo aspirante.\n"
            "Ahora puede empacar el DVD.\n\n"
            "🖨 Si necesita, use 'Reimprimir sticker'."
        )

        self.btn_empacar.setEnabled(True)
        self.btn_empacar.setFocus()

    # =========================
    # REIMPRIMIR (siempre disponible)
    # =========================
    def reimprimir_sticker(self):
        # 1) Intentar obtener el código sticker desde el input
        codigo_sticker = (self.input_sticker.text() or "").strip()

        # 2) Si no hay sticker escrito, intentar con carátula para hallar aspirante_id
        aspirante_id = None
        if not codigo_sticker:
            codigo_caratula = (self.input_caratula.text() or "").strip()
            if codigo_caratula:
                aspirante_id = obtener_aspirante_id_por_codigo(codigo_caratula)

                if not aspirante_id:
                    QMessageBox.critical(self, "Error", "No se encontró aspirante para esa carátula.")
                    return

                # Traer el código sticker REAL desde BD
                codigo_sticker = obtener_codigo_sticker_por_id(aspirante_id)
                if not codigo_sticker:
                    QMessageBox.critical(
                        self,
                        "Sin sticker en BD",
                        "Ese aspirante no tiene 'codigo_sticker' registrado en la base de datos."
                    )
                    return

        # 3) Si aún no hay aspirante_id, lo buscamos por el sticker (si fue escrito/escaneado)
        if not aspirante_id:
            if not codigo_sticker:
                QMessageBox.warning(
                    self,
                    "Código requerido",
                    "Escanee el STICKER o al menos la CARÁTULA para poder reimprimir."
                )
                return

            aspirante_id = obtener_aspirante_id_por_codigo(codigo_sticker)
            if not aspirante_id:
                QMessageBox.critical(self, "Error", "No se encontró aspirante para ese sticker.")
                return

        # 4) Obtener nombre y cédula
        nombre, cedula = obtener_nombre_cedula_por_id(aspirante_id)
        if not nombre or not cedula:
            QMessageBox.critical(self, "Datos incompletos", "No se encontró nombre o cédula para este aspirante.")
            return

        # 5) Imprimir etiqueta COMPLETA (nombre + cédula + código sticker)
        etiqueta = generar_zpl(nombre, cedula, str(codigo_sticker).strip())
        ok = imprimir_zebra(etiqueta)

        if not ok:
            QMessageBox.critical(self, "Error", "No se pudo reimprimir el sticker.")
            return

        QMessageBox.information(
            self,
            "Reimpresión exitosa",
            f"✅ Sticker reimpreso correctamente\n\n"
            f"Nombre: {nombre}\n"
            f"Cédula: {cedula}\n"
            f"Sticker: {codigo_sticker}"
        )


    def _estado_bad(self, msg):
        self.lbl_estado.setText("✘ Verificación inválida")
        self.lbl_estado.setObjectName("badge_bad")
        self.lbl_estado.style().unpolish(self.lbl_estado)
        self.lbl_estado.style().polish(self.lbl_estado)

        QMessageBox.critical(self, "Error de verificación", msg)
        self.input_caratula.setFocus()
        self.input_caratula.selectAll()

    # =========================
    # ABRIR GUARDAR WINDOW (EMPACAR)
    # =========================
    def abrir_guardar_window(self):
        # 1️⃣ Intentar usar sticker validado
        codigo = (self.codigo_sticker_ok or "").strip()

        # 2️⃣ Fallback: buscar sticker usando la carátula
        if not codigo:
            codigo_caratula = (self.input_caratula.text() or "").strip()
            if codigo_caratula:
                aspirante_id = obtener_aspirante_id_por_codigo(codigo_caratula)
                if aspirante_id:
                    codigo = obtener_codigo_sticker_por_id(aspirante_id) or ""

        # 3️⃣ Validación final
        if not codigo.strip():
            QMessageBox.warning(
                self,
                "Código faltante",
                "Debe verificar los códigos o al menos escanear la carátula."
            )
            return

        # 4️⃣ Abrir GuardarWindow
        try:
            from ui.guardar_window import GuardarWindow

            self.guardar = GuardarWindow(
                codigo_barras=codigo.strip(),   # 🔥 SIEMPRE sticker
                historial_id=self.historial_id,
                menu_window=self.menu_window,
                main_window=self.main_window
            )
            self.guardar.show()
            self.close()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo abrir GuardarWindow:\n{e}")
