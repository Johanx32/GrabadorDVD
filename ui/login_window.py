from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QLabel,
    QLineEdit, QPushButton, QMessageBox, QCheckBox, QHBoxLayout
)
from PyQt5.QtCore import Qt, QSettings

from database.auth import verificar_login
from ui.menu_window import MenuWindow


class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ingreso - Pistoleo DVD")
        self.setFixedSize(420, 340)

        root = QWidget()
        self.setCentralWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(26, 26, 26, 26)
        lay.setSpacing(12)

        title = QLabel("Sistema de Pistoleo DVD")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size:18px; font-weight:700;")
        lay.addWidget(title)

        lay.addWidget(QLabel("Usuario"))
        self.txt_user = QLineEdit()
        self.txt_user.setPlaceholderText("usuario")
        lay.addWidget(self.txt_user)

        lay.addWidget(QLabel("Contraseña"))
        self.txt_pass = QLineEdit()
        self.txt_pass.setPlaceholderText("••••••••")
        self.txt_pass.setEchoMode(QLineEdit.Password)
        lay.addWidget(self.txt_pass)

        row = QHBoxLayout()
        self.chk_remember = QCheckBox("Recordarme")
        row.addWidget(self.chk_remember)
        row.addStretch(1)
        lay.addLayout(row)

        self.btn_login = QPushButton("Ingresar")
        self.btn_login.clicked.connect(self.on_login)
        lay.addWidget(self.btn_login)

        self.txt_user.returnPressed.connect(lambda: self.txt_pass.setFocus())
        self.txt_pass.returnPressed.connect(self.on_login)

        self._load_remembered()

    def _load_remembered(self):
        s = QSettings("PistoleoCD", "PistoleoCD")
        self.txt_user.setText(s.value("login/user", "", type=str))
        self.chk_remember.setChecked(s.value("login/remember", False, type=bool))
        if self.txt_user.text():
            self.txt_pass.setFocus()

    def _save_remembered(self, username: str):
        s = QSettings("PistoleoCD", "PistoleoCD")
        s.setValue("login/remember", self.chk_remember.isChecked())
        s.setValue("login/user", username if self.chk_remember.isChecked() else "")

    def on_login(self):
        username = self.txt_user.text().strip()
        password = self.txt_pass.text()

        if not username or not password:
            QMessageBox.warning(self, "Faltan datos", "Escribe usuario y contraseña.")
            return

        self.btn_login.setEnabled(False)
        try:
            userinfo = verificar_login(username, password)
            if not userinfo:
                QMessageBox.critical(self, "Acceso denegado", "Usuario o contraseña incorrectos.")
                self.txt_pass.clear()
                self.txt_pass.setFocus()
                return

            self._save_remembered(username)

            # ✅ aquí redirige al menú
            self.menu = MenuWindow(userinfo=userinfo)
            self.menu.show()
            self.close()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo validar el login.\n\n{e}")
        finally:
            self.btn_login.setEnabled(True)
