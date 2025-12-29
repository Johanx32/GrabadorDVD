from PyQt5.QtWidgets import (
    QMainWindow, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QWidget, QFrame, QMessageBox, QScrollArea, QHBoxLayout
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt

from database.queries import ya_fue_grabado_por_codigo, buscar_aspirante
from database.ownership import aspirante_es_del_usuario
from ui.grabacion_window import GrabacionWindow


class MainWindow(QMainWindow):

    def __init__(self, userinfo=None, menu_window=None):
        super().__init__()

        self.userinfo = userinfo or {}
        self.usuario_id = self.userinfo.get("id")
        self.usuario_nombre = self.userinfo.get("nombre", self.userinfo.get("username", "Usuario"))
        self.menu_window = menu_window  # ✅ referencia al menú

        self.setWindowTitle("Sistema de Pistoleo – Aspirantes")
        self.showMaximized()

        self.setStyleSheet("""
            QWidget {
                background-color: #F4F6FA;
                font-family: 'Segoe UI';
                font-size: 15px;
                color: #111827;
            }
            QFrame#card {
                background: #FFFFFF;
                border-radius: 18px;
                border: 1px solid #E5E7EB;
                padding: 26px;
            }
            QLineEdit {
                background: #FFFFFF;
                border: 1px solid #D1D5DB;
                border-radius: 12px;
                padding: 12px 14px;
                font-size: 15px;
                selection-background-color: #2563EB;
            }
            QLineEdit:hover { border: 1px solid #C7CDD6; }
            QLineEdit:focus {
                border: 2px solid #2563EB;
                padding: 11px 13px;
                background: #FBFDFF;
            }
            QPushButton {
                background-color: #F3F4F6;
                border-radius: 12px;
                padding: 12px 14px;
                font-size: 15px;
                border: 1px solid #D1D5DB;
                font-weight: 600;
            }
            QPushButton:hover { background-color: #EDEFF3; border: 1px solid #C7CDD6; }
            QPushButton:pressed { background-color: #E5E7EB; }
            QPushButton:disabled { background-color: #ECEFF3; border: 1px solid #D1D5DB; color: #9CA3AF; }

            QPushButton[primary="true"] { background-color: #2563EB; border: 1px solid #2563EB; color: #FFFFFF; }
            QPushButton[primary="true"]:hover { background-color: #1D4ED8; border: 1px solid #1D4ED8; }
            QPushButton[primary="true"]:pressed { background-color: #1E40AF; border: 1px solid #1E40AF; }
            QPushButton[primary="true"]:disabled { background-color: #93C5FD; border: 1px solid #93C5FD; color: #F8FAFC; }

            QScrollArea { border: none; background: transparent; }
            QScrollBar:vertical { background: transparent; width: 10px; margin: 6px 2px 6px 2px; }
            QScrollBar::handle:vertical { background: #D1D5DB; border-radius: 5px; min-height: 30px; }
            QScrollBar::handle:vertical:hover { background: #BFC6D1; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; background: transparent; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
            QMessageBox { background-color: #FFFFFF; }
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(70, 45, 70, 45)
        layout.setSpacing(18)
        layout.setAlignment(Qt.AlignTop)

        # Barra superior
        top = QHBoxLayout()
        lbl_user = QLabel(f"👤 Operador: <b>{self.usuario_nombre}</b>")
        lbl_user.setTextFormat(Qt.RichText)
        lbl_user.setStyleSheet("color:#374151; font-size:14px;")
        top.addWidget(lbl_user)
        top.addStretch(1)

        self.btn_volver_menu = QPushButton("← Volver al menú")
        self.btn_volver_menu.clicked.connect(self.volver_al_menu)
        top.addWidget(self.btn_volver_menu)
        layout.addLayout(top)

        titulo = QLabel("𝄃𝄃𝄂𝄂𝄀𝄁𝄃𝄂𝄂𝄃  Escanee el código del aspirante")
        titulo.setFont(QFont("Segoe UI", 24, QFont.Bold))
        titulo.setAlignment(Qt.AlignCenter)
        layout.addWidget(titulo)

        # Card scan
        card_scan = QFrame()
        card_scan.setObjectName("card")
        scan_layout = QVBoxLayout()
        scan_layout.setSpacing(14)

        self.input_codigo = QLineEdit()
        self.input_codigo.setPlaceholderText("Escanee o escriba el código de barras aquí…")
        self.input_codigo.setMinimumHeight(48)

        self.btn_buscar = QPushButton("Buscar aspirante")
        self.btn_buscar.setMinimumHeight(46)
        self.btn_buscar.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.btn_buscar.setProperty("primary", True)

        scan_layout.addWidget(self.input_codigo)
        scan_layout.addWidget(self.btn_buscar)
        card_scan.setLayout(scan_layout)
        layout.addWidget(card_scan)

        # Card info
        card_info = QFrame()
        card_info.setObjectName("card")
        card_info.setMinimumHeight(220)

        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        scroll_layout = QVBoxLayout()
        scroll_layout.setSpacing(12)
        scroll_layout.setContentsMargins(10, 6, 10, 6)
        scroll_content.setLayout(scroll_layout)

        self.label_info = QLabel("<i>La información del aspirante aparecerá aquí.</i>")
        self.label_info.setFont(QFont("Segoe UI", 14))
        self.label_info.setWordWrap(True)
        self.label_info.setAlignment(Qt.AlignLeft | Qt.AlignTop)

        scroll_layout.addWidget(self.label_info)
        scroll.setWidget(scroll_content)

        info_layout.addWidget(scroll)
        card_info.setLayout(info_layout)
        layout.addWidget(card_info)

        self.btn_continuar = QPushButton("Continuar → Preparación y grabación del DVD")
        self.btn_continuar.setMinimumHeight(52)
        self.btn_continuar.setFont(QFont("Segoe UI", 14, QFont.Bold))
        self.btn_continuar.setEnabled(False)
        self.btn_continuar.setProperty("primary", True)
        layout.addWidget(self.btn_continuar)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # Eventos
        self.btn_buscar.clicked.connect(self.buscar)
        self.btn_continuar.clicked.connect(self.abrir_grabacion)

        self.datos = None
        self.codigo_barras = None
        self.aspirante_id = None

    def volver_al_menu(self):
        if self.menu_window is not None:
            self.menu_window.show()
        self.close()

    def closeEvent(self, event):
        if self.menu_window is not None:
            self.menu_window.show()
        event.accept()

    # ================================================================
    # FUNCIÓN DE BÚSQUEDA
    # ================================================================
    def buscar(self):
        codigo = self.input_codigo.text().strip()

        if not codigo:
            QMessageBox.warning(self, "Campo vacío", "Debe escanear o ingresar un código.")
            return

        if not self.usuario_id:
            QMessageBox.critical(self, "Sesión inválida", "No hay usuario logueado.")
            return

        datos = buscar_aspirante(codigo)
        if not datos:
            QMessageBox.warning(self, "No encontrado", "No existe un aspirante con ese código.")
            self.btn_continuar.setEnabled(False)
            return

        aspirante_id = datos[0][0]
        codigo_barras = datos[0][1]

        # ✅ Validación de pertenencia
        if not aspirante_es_del_usuario(self.usuario_id, aspirante_id):
            QMessageBox.warning(
                self,
                "Aspirante no asignado",
                "Este aspirante NO pertenece a tu usuario.\nNo puedes continuar con la grabación."
            )
            self.datos = None
            self.codigo_barras = None
            self.aspirante_id = None
            self.btn_continuar.setEnabled(False)
            self.label_info.setText("<i>Acceso denegado: aspirante no asignado a tu usuario.</i>")
            return

        self.datos = datos
        self.codigo_barras = codigo_barras
        self.aspirante_id = aspirante_id

        nombre = datos[0][2]
        cedula = datos[0][3]
        convocatorias = sorted(set([fila[4] for fila in datos]))
        conv_html = "".join(f"<li>{c}</li>" for c in convocatorias)

        self.label_info.setText(f"""
            <div style="font-size:15px; line-height:1.35;">
                <b>Nombre:</b> {nombre}<br>
                <b>Cédula:</b> {cedula}<br><br>
                <b>Convocatorias:</b>
                <ul style="margin-left:20px; margin-top:6px;">
                    {conv_html}
                </ul>
            </div>
        """)

        self.btn_continuar.setEnabled(True)

    # ================================================================
    # ABRIR VENTANA DE GRABACIÓN
    # ================================================================
    def abrir_grabacion(self):
        codigo = self.input_codigo.text().strip()

        # ✅ VALIDACIÓN: ya fue grabado (ANTES de ocultar)
        if ya_fue_grabado_por_codigo(codigo):
            QMessageBox.warning(
                self,
                "DVD ya grabado",
                "⚠️ Este DVD ya fue grabado anteriormente.\n"
                "No se puede volver a Grabar"
            )
            return

        self.hide()

        self.win = GrabacionWindow(
            self.datos,
            self.codigo_barras,
            menu_window=self.menu_window,
            userinfo=self.userinfo,
            main_window=self
        )
        self.win.show()

    # ================================================================
    # Para que GrabacionWindow pueda resetear UI si quieres
    # ================================================================
    def reset_ui(self):
        self.input_codigo.clear()
        self.label_info.setText("<i>La información del aspirante aparecerá aquí.</i>")
        self.btn_continuar.setEnabled(False)
        self.datos = None
        self.codigo_barras = None
        self.aspirante_id = None
        self.input_codigo.setFocus()
