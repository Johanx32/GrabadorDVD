from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout,
    QPushButton, QLabel, QFrame
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt

from ui.main_window import MainWindow
from ui.empacar_window import EmpacarWindow


class MenuWindow(QMainWindow):
    def __init__(self, userinfo=None):
        super().__init__()

        self.userinfo = userinfo or {}
        self.win = None  # ventana hija (grabación o empacado)

        self.setWindowTitle("Sistema de Pistoleo de DVDs")
        self.showMaximized()


        self.setStyleSheet("""
            QWidget {
                background-color: #F4F6FA;
                font-family: 'Segoe UI';
                color: #111827;
            }
            QFrame#card {
                background: #FFFFFF;
                border-radius: 20px;
                border: 1px solid #E5E7EB;
                padding: 28px;
            }
            QPushButton {
                background-color: #F3F4F6;
                border-radius: 14px;
                padding: 16px;
                font-size: 16px;
                font-weight: 700;
                border: 1px solid #D1D5DB;
            }
            QPushButton:hover {
                background-color: #EDEFF3;
            }
            QPushButton[primary="true"] {
                background-color: #2563EB;
                color: white;
                border: 1px solid #2563EB;
            }
            QPushButton[primary="true"]:hover {
                background-color: #1D4ED8;
            }
        """)

        root = QVBoxLayout()
        root.setContentsMargins(40, 40, 40, 40)
        root.setSpacing(25)
        root.setAlignment(Qt.AlignCenter)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout()
        card_layout.setSpacing(22)
        card_layout.setAlignment(Qt.AlignCenter)

        titulo = QLabel("Sistema de Pistoleo de DVDs")
        titulo.setFont(QFont("Segoe UI", 22, QFont.Bold))
        titulo.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(titulo)

        nombre = self.userinfo.get("nombre") or self.userinfo.get("username") or "Usuario"
        subtitulo = QLabel(f"Operador: {nombre}\nSeleccione la operación que desea realizar")
        subtitulo.setAlignment(Qt.AlignCenter)
        subtitulo.setStyleSheet("color:#4B5563; font-size:14px;")
        card_layout.addWidget(subtitulo)

        self.btn_grabar = QPushButton("💿 Grabar DVD")
        self.btn_grabar.setMinimumHeight(60)
        self.btn_grabar.setProperty("primary", True)
        self.btn_grabar.clicked.connect(self.abrir_grabacion)
        card_layout.addWidget(self.btn_grabar)

        self.btn_empacar = QPushButton("📦 Verificación Final")
        self.btn_empacar.setMinimumHeight(60)
        self.btn_empacar.clicked.connect(self.abrir_empacado)
        card_layout.addWidget(self.btn_empacar)

        card.setLayout(card_layout)
        root.addWidget(card)

        container = QWidget()
        container.setLayout(root)
        self.setCentralWidget(container)

    # =====================================================
    # Abrir ventanas
    # =====================================================
    def abrir_grabacion(self):
        # Ocultar menú
        self.hide()

        # Abrir ventana de grabación
        self.win = MainWindow(userinfo=self.userinfo, menu_window=self)
        self.win.show()

    def abrir_empacado(self):
        # Ocultar menú
        self.hide()

        # Abrir ventana de empacado
        self.win = EmpacarWindow(userinfo=self.userinfo, menu_window=self)
        self.win.show()

    # =====================================================
    # (Opcional) Si cierran el menú, cerrar la ventana hija
    # =====================================================
    def closeEvent(self, event):
        try:
            if self.win is not None and self.win.isVisible():
                self.win.close()
        except Exception:
            pass
        event.accept()
