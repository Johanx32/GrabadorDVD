from PyQt5.QtWidgets import (
    QMainWindow, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QWidget, QMessageBox, QFrame, QHBoxLayout
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import QTimer

from database.queries import (
    obtener_datos_para_empacar,
    registrar_empacado,
    ya_esta_empacado_por_id
)


class GuardarWindow(QMainWindow):

    def __init__(self, codigo_barras, historial_id=None, menu_window=None, main_window=None):
        super().__init__()

        self.codigo_barras = str(codigo_barras).strip() if codigo_barras else ""
        self.historial_id = historial_id

        self.menu_window = menu_window
        self.main_window = main_window

        self.aspirante_id = None
        self.mesa = None
        self.posicion = None
        self.cantidad = None

        self.setWindowTitle("Empaque / Guardado de DVD")
        self.setMinimumSize(900, 500)
        QTimer.singleShot(0, self.showMaximized)

        self.setStyleSheet("""
            QWidget {
                background-color: #F4F6FA;
                font-family: 'Segoe UI';
                font-size: 14px;
                color: #111827;
            }
            QFrame#card {
                background: #FFFFFF;
                border-radius: 18px;
                border: 1px solid #E5E7EB;
                padding: 18px;
            }
            QLabel#title {
                font-size: 22px;
                font-weight: 800;
            }
            QLabel#subtitle {
                color: #4B5563;
                font-size: 13px;
            }
            QLineEdit {
                border: 1px solid #D1D5DB;
                border-radius: 12px;
                padding: 12px 14px;
            }
            QPushButton {
                border-radius: 12px;
                padding: 12px;
                font-weight: 700;
            }
            QPushButton[success="true"] {
                background-color: #16A34A;
                color: white;
            }
        """)

        root = QVBoxLayout()
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(16)

        titulo = QLabel("📦 Empaque / Guardado de DVD")
        titulo.setObjectName("title")
        root.addWidget(titulo)

        subtitulo = QLabel("Escanee o ingrese el código del STICKER para registrar el empaque.")
        subtitulo.setObjectName("subtitle")
        root.addWidget(subtitulo)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(14)

        self.input_codigo = QLineEdit(self.codigo_barras)
        self.input_codigo.setPlaceholderText("Código sticker…")
        self.input_codigo.setMinimumHeight(46)
        card_layout.addWidget(self.input_codigo)

        self.lbl_info = QLabel("Esperando lectura…")
        self.lbl_info.setFont(QFont("Segoe UI", 13))
        card_layout.addWidget(self.lbl_info)

        # ✅ Botones navegación
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.btn_grabar_otro = QPushButton("💿 Grabar otro DVD")
        self.btn_grabar_otro.setProperty("success", True)
        self.btn_grabar_otro.setEnabled(False)
        self.btn_grabar_otro.clicked.connect(self.volver_main)
        btn_row.addWidget(self.btn_grabar_otro)

        self.btn_menu = QPushButton("🏠 Volver al menú")
        self.btn_menu.clicked.connect(self.volver_menu)
        btn_row.addWidget(self.btn_menu)

        card_layout.addLayout(btn_row)

        root.addWidget(card)

        container = QWidget()
        container.setLayout(root)
        self.setCentralWidget(container)

        # Enter / escáner → proceso automático
        self.input_codigo.returnPressed.connect(self.procesar)

        # Auto-proceso si llega código
        if self.codigo_barras:
            QTimer.singleShot(250, self.procesar)

    def procesar(self):
        codigo = self.input_codigo.text().strip()

        if not codigo:
            return

        try:
            (
                self.aspirante_id,
                codigo_db,
                self.posicion,
                self.mesa,
                self.cantidad
            ) = obtener_datos_para_empacar(codigo)

            if ya_esta_empacado_por_id(self.aspirante_id):
                self.lbl_info.setText(
                    f"⚠️ <b>DVD YA EMPACADO</b><br>"
                    f"<b>Código:</b> {codigo_db}<br>"
                    f"<b>Mesa:</b> {self.mesa}<br>"
                    f"<b>Posición:</b> {self.posicion}"
                )
                QMessageBox.warning(self, "Ya empacado", "Este DVD ya fue empacado.")
                self.btn_grabar_otro.setEnabled(True)
                return

            # ✅ Registrar automáticamente
            registrar_empacado(self.aspirante_id)

            self.lbl_info.setText(
                f"✅ <b>DVD EMPACADO CORRECTAMENTE</b><br>"
                f"<b>Código:</b> {codigo_db}<br>"
                f"<b>Mesa:</b> {self.mesa}<br>"
                f"<b>Posición:</b> {self.posicion}"
            )

            QMessageBox.information(
                self,
                "Empaque registrado",
                "El DVD fue empacado correctamente."
            )

            self.input_codigo.setEnabled(False)
            self.btn_grabar_otro.setEnabled(True)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo procesar el empaque:\n{e}")
            self.btn_grabar_otro.setEnabled(False)

    def volver_menu(self):
        if self.menu_window is not None:
            self.menu_window.show()
        self.close()

    def volver_main(self):
        if self.main_window is not None:
            if hasattr(self.main_window, "reset_ui"):
                try:
                    self.main_window.reset_ui()
                except Exception:
                    pass
            self.main_window.show()
        self.close()
