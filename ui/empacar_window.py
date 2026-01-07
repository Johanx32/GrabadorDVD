from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QFrame,
    QListWidget, QListWidgetItem, QMessageBox
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QTimer
from datetime import datetime

from database.queries import (
    ensure_empaque_final_tables,
    obtener_aspirante_por_caratula,
    ya_registrado_empaque_final,
    registrar_empaque_final_item,
    obtener_siguiente_esperado_empaque_final_por_mesa,
    contar_pendientes_empaque_final_por_mesa,
    contar_total_por_mesa,
    precinto_existe,
    precinto_esta_usado,
    registrar_precinto_uso,
    registrar_cierre_mesa_empaque_final,
    mesa_ya_cerrada_empaque_final
)

from modules.impresora_zebra import imprimir_zebra


class EmpacarWindow(QMainWindow):
    """
    EMPAQUE FINAL (POR MESA)
    - Escanea SOLO carátulas (codigo_barras)
    - Registra cada carátula en empaque_final_items
    - SOLO al terminar la mesa pide PRECINTO y cierra mesa (imprime sticker mesa/cantidad)
    """

    def __init__(self, userinfo=None, menu_window=None, historial_id=None):
        super().__init__()

        self.userinfo = userinfo
        self.menu_window = menu_window
        self.historial_id = historial_id  # opcional para asociar precinto

        self.setWindowTitle("Verificación FINAL (Orden por Mesa)")
        QTimer.singleShot(0, self.showMaximized)

        # ✅ Asegura tablas
        try:
            ensure_empaque_final_tables()
        except Exception as e:
            QMessageBox.critical(self, "BD", f"No se pudieron asegurar las tablas de empaque_final:\n{e}")

        # =========================
        # ESTADO
        # =========================
        self.mesa_actual = None
        self.esperado = None
        self.codigo_validado = False
        self.historial_por_mesa = {}

        # =========================
        # ESTILOS
        # =========================
        self.setStyleSheet("""
            QWidget {
                background-color:#F5F7FB;
                font-family:'Segoe UI';
                font-size:14px;
                color:#111827;
            }

            QFrame#card {
                background:#FFFFFF;
                border-radius:18px;
                border:1px solid #E5E7EB;
                padding:18px;
            }

            QLabel#title { font-size:26px; font-weight:800; }
            QLabel#subtitle { color:#4B5563; font-size:13px; }

            QLineEdit {
                background:#FFFFFF;
                border:1px solid #D1D5DB;
                border-radius:12px;
                padding:12px 14px;
                font-size:15px;
                min-height: 44px;
            }
            QLineEdit:focus { border:2px solid #2563EB; }

            QPushButton#primary {
                background:#2563EB;
                color:white;
                border-radius:12px;
                padding:12px 14px;
                font-weight:800;
                min-height: 46px;
            }
            QPushButton#primary:hover { background:#1D4ED8; }
            QPushButton#primary:disabled { background:#CBD5E1; color:#F9FAFB; }

            QPushButton#secondary {
                background:#F3F4F6;
                color:#111827;
                border:1px solid #D1D5DB;
                border-radius:12px;
                padding:12px 14px;
                font-weight:800;
                min-height: 46px;
            }
            QPushButton#secondary:hover { background:#EDEFF3; }
            QPushButton#secondary:disabled { background:#E5E7EB; color:#9CA3AF; }

            QPushButton#success {
                background:#16A34A;
                color:white;
                border-radius:12px;
                padding:12px 14px;
                font-weight:900;
                min-height: 46px;
            }
            QPushButton#success:hover { background:#15803D; }
            QPushButton#success:disabled { background:#B7E2C1; color:#F9FAFB; }

            QLabel#badge_ok {
                background:#ECFDF5;
                border:1px solid #A7F3D0;
                color:#065F46;
                padding:10px 12px;
                border-radius:12px;
                font-weight:900;
            }
            QLabel#badge_error {
                background:#FEF2F2;
                border:1px solid #FECACA;
                color:#991B1B;
                padding:10px 12px;
                border-radius:12px;
                font-weight:900;
            }
            QLabel#badge_info {
                background:#EEF2FF;
                border:1px solid #E0E7FF;
                color:#3730A3;
                padding:10px 12px;
                border-radius:12px;
                font-weight:900;
            }

            QLabel[chip="true"] {
                background:#F1F5F9;
                border:1px solid #E2E8F0;
                color:#0F172A;
                padding:10px 12px;
                border-radius:12px;
                font-weight:900;
            }

            QListWidget {
                background:#FFFFFF;
                border:1px solid #E5E7EB;
                border-radius:14px;
                padding:8px;
                min-height: 160px;
            }
            QListWidget::item {
                background:#F8FAFC;
                border:1px solid #E5E7EB;
                padding:10px 12px;
                border-radius:12px;
                margin:6px 4px;
            }
        """)

        # =========================
        # ROOT
        # =========================
        root = QVBoxLayout()
        root.setContentsMargins(30, 24, 30, 24)
        root.setSpacing(16)

        title = QLabel("📦 Verificación FINAL (Orden por Mesa)")
        title.setObjectName("title")
        root.addWidget(title)

        sub = QLabel("Escanee carátulas en orden. SOLO cuando termine la mesa, escanee el PRECINTO.")
        sub.setObjectName("subtitle")
        root.addWidget(sub)

        # =========================
        # CARD: CARÁTULA
        # =========================
        card_scan = QFrame()
        card_scan.setObjectName("card")
        scan = QVBoxLayout()
        scan.setSpacing(12)

        self.input_caratula = QLineEdit()
        self.input_caratula.setPlaceholderText("Escanee CARÁTULA...")
        scan.addWidget(self.input_caratula)

        row_btn = QHBoxLayout()
        row_btn.setSpacing(12)

        self.btn_registrar = QPushButton("✅ Registrar carátula")
        self.btn_registrar.setObjectName("primary")
        self.btn_registrar.setEnabled(False)
        self.btn_registrar.clicked.connect(self.registrar_caratula)

        self.btn_cambiar_mesa = QPushButton("↩ Cambiar mesa")
        self.btn_cambiar_mesa.setObjectName("secondary")
        self.btn_cambiar_mesa.setEnabled(False)
        self.btn_cambiar_mesa.clicked.connect(self.cambiar_mesa)

        self.btn_menu = QPushButton("🏠 Menú principal")
        self.btn_menu.setObjectName("secondary")
        self.btn_menu.clicked.connect(self.volver_menu)

        row_btn.addWidget(self.btn_registrar, 2)
        row_btn.addWidget(self.btn_cambiar_mesa, 1)
        row_btn.addWidget(self.btn_menu, 1)
        scan.addLayout(row_btn)

        card_scan.setLayout(scan)
        root.addWidget(card_scan)

        # =========================
        # CARD: PRECINTO (solo al terminar)
        # =========================
        card_precinto = QFrame()
        card_precinto.setObjectName("card")
        prec = QVBoxLayout()
        prec.setSpacing(12)

        self.input_precinto = QLineEdit()
        self.input_precinto.setPlaceholderText("Escanee PRECINTO (solo al finalizar la mesa)...")
        self.input_precinto.setEnabled(False)
        prec.addWidget(self.input_precinto)

        self.btn_cerrar_mesa = QPushButton("🧾 Cerrar mesa (precinto + imprimir sticker)")
        self.btn_cerrar_mesa.setObjectName("secondary")
        self.btn_cerrar_mesa.setEnabled(False)
        self.btn_cerrar_mesa.clicked.connect(self.cerrar_mesa)

        prec.addWidget(self.btn_cerrar_mesa)
        card_precinto.setLayout(prec)
        root.addWidget(card_precinto)

        # =========================
        # CARD: INFO
        # =========================
        self.card_info = QFrame()
        self.card_info.setObjectName("card")
        info = QVBoxLayout()
        info.setSpacing(12)

        self.lbl_estado = QLabel("En espera…")
        self.lbl_estado.setObjectName("badge_info")
        info.addWidget(self.lbl_estado)

        chips = QHBoxLayout()
        chips.setSpacing(12)

        self.chip_mesa = QLabel("Mesa: —")
        self.chip_mesa.setProperty("chip", True)
        self.chip_mesa.setAlignment(Qt.AlignCenter)

        self.chip_lote = QLabel("Lote: —")
        self.chip_lote.setProperty("chip", True)
        self.chip_lote.setAlignment(Qt.AlignCenter)

        self.chip_cantidad = QLabel("Cantidad: —")
        self.chip_cantidad.setProperty("chip", True)
        self.chip_cantidad.setAlignment(Qt.AlignCenter)

        self.chip_pendientes = QLabel("Pendientes: —")
        self.chip_pendientes.setProperty("chip", True)
        self.chip_pendientes.setAlignment(Qt.AlignCenter)

        chips.addWidget(self.chip_mesa)
        chips.addWidget(self.chip_lote)
        chips.addWidget(self.chip_cantidad)
        chips.addWidget(self.chip_pendientes)
        info.addLayout(chips)

        self.lbl_esperado = QLabel("")
        self.lbl_esperado.setObjectName("subtitle")
        self.lbl_esperado.setWordWrap(True)
        info.addWidget(self.lbl_esperado)

        self.card_info.setLayout(info)
        root.addWidget(self.card_info)

        # =========================
        # CARD: HISTORIAL
        # =========================
        self.card_hist = QFrame()
        self.card_hist.setObjectName("card")
        hist = QVBoxLayout()
        hist.setSpacing(10)

        lbl_hist = QLabel("📋 Registrados en esta sesión (mesa actual)")
        lbl_hist.setFont(QFont("Segoe UI", 12, QFont.Bold))
        hist.addWidget(lbl_hist)

        self.lista_historial = QListWidget()
        hist.addWidget(self.lista_historial)

        self.card_hist.setLayout(hist)
        root.addWidget(self.card_hist)

        container = QWidget()
        container.setLayout(root)
        self.setCentralWidget(container)

        # eventos
        self.input_caratula.textChanged.connect(self._toggle_registrar)
        self.input_caratula.returnPressed.connect(self.validar_caratula)
        self.input_precinto.returnPressed.connect(self.cerrar_mesa)

        QTimer.singleShot(250, self.input_caratula.setFocus)

        self._refrescar_ui_inicial()

    # =====================================================
    # UI Helpers
    # =====================================================
    def _refrescar_ui_inicial(self):
        self._set_badge("info", "En espera…")
        self.lbl_esperado.setText("")
        self._set_chips("-", "-", "-", "-")
        self.lista_historial.clear()
        self._deshabilitar_precinto()

    def _set_badge(self, mode: str, text: str):
        self.lbl_estado.setText(text)
        if mode == "ok":
            self.lbl_estado.setObjectName("badge_ok")
        elif mode == "error":
            self.lbl_estado.setObjectName("badge_error")
        else:
            self.lbl_estado.setObjectName("badge_info")
        self.lbl_estado.style().unpolish(self.lbl_estado)
        self.lbl_estado.style().polish(self.lbl_estado)

    def _set_chips(self, mesa, lote, cantidad, pendientes):
        self.chip_mesa.setText(f"Mesa: {mesa}")
        self.chip_lote.setText(f"Lote: {lote}")
        self.chip_cantidad.setText(f"Cantidad: {cantidad}")
        self.chip_pendientes.setText(f"Pendientes: {pendientes}")

    def _toggle_registrar(self):
        txt = (self.input_caratula.text() or "").strip()
        # solo activa si hay texto; la validación real se hace en validar/registrar
        self.btn_registrar.setEnabled(bool(txt))

    def _pintar_historial(self):
        self.lista_historial.clear()
        mesa = str(self.mesa_actual) if self.mesa_actual is not None else None
        for item in self.historial_por_mesa.get(mesa, []):
            self.lista_historial.addItem(QListWidgetItem(item))

    def _cargar_esperado(self):
        if self.mesa_actual is None:
            self.esperado = None
        else:
            self.esperado = obtener_siguiente_esperado_empaque_final_por_mesa(str(self.mesa_actual))

    # =====================================================
    # VALIDAR carátula
    # =====================================================
    def validar_caratula(self):
        code = (self.input_caratula.text() or "").strip()
        if not code:
            return

        encontrado = obtener_aspirante_por_caratula(code)
        if not encontrado:
            self._set_badge("error", "❌ Carátula no registrada en BD")
            self.codigo_validado = False
            self.input_caratula.selectAll()
            return

        asp_id, codigo_db, consec, lote, mesa, cant = encontrado
        mesa_txt = str(mesa).strip()

        # Fijar mesa al primer escaneo
        if self.mesa_actual is None:
            self.mesa_actual = mesa_txt
            self.btn_cambiar_mesa.setEnabled(True)

        # Si ya cerraron esa mesa, bloquea
        if mesa_ya_cerrada_empaque_final(mesa_txt):
            self._set_badge("error", f"⚠️ La mesa {mesa_txt} ya está CERRADA.")
            self.codigo_validado = False
            self.btn_registrar.setEnabled(False)
            self.input_caratula.selectAll()
            return

        # Bloquear otras mesas
        if mesa_txt != str(self.mesa_actual):
            self._set_badge("error", f"❌ Mesa incorrecta (actual: {self.mesa_actual})")
            self.codigo_validado = False
            self.btn_registrar.setEnabled(False)
            self.input_caratula.selectAll()
            return

        # Ya registrado
        if ya_registrado_empaque_final(asp_id):
            self._cargar_esperado()
            pend = contar_pendientes_empaque_final_por_mesa(str(self.mesa_actual))
            self._set_badge("info", f"ℹ️ Ya estaba registrado: {consec}. Pendientes: {pend}")
            self._set_chips(self.mesa_actual, lote, cant, pend)

            if self.esperado:
                _, _, exp_consec, *_ = self.esperado
                self.lbl_esperado.setText(f"Siguiente esperado: {exp_consec}")
            else:
                self.lbl_esperado.setText("✅ Mesa completa. Escanee el PRECINTO.")
                self._habilitar_precinto()

            self.input_caratula.selectAll()
            self.codigo_validado = False
            self.btn_registrar.setEnabled(False)
            return

        # Validar orden (contra esperado REAL en BD)
        self._cargar_esperado()
        if not self.esperado:
            self._set_badge("ok", f"✅ Mesa {self.mesa_actual} sin pendientes. Escanee el PRECINTO.")
            self.codigo_validado = False
            self.btn_registrar.setEnabled(False)
            self._habilitar_precinto()
            return

        exp_id, _, exp_consec, exp_lote, exp_mesa, exp_cant = self.esperado

        if asp_id != exp_id:
            pend = contar_pendientes_empaque_final_por_mesa(str(self.mesa_actual))
            self._set_badge("error", f"❌ Fuera de orden (esperado: {exp_consec})")
            self._set_chips(self.mesa_actual, lote, cant, pend)
            self.lbl_esperado.setText(f"Siguiente esperado: {exp_consec}")
            self.codigo_validado = False
            self.btn_registrar.setEnabled(False)
            self.input_caratula.selectAll()
            return

        # ✅ correcto
        pend = contar_pendientes_empaque_final_por_mesa(str(self.mesa_actual))
        self._set_badge("ok", "✅ Carátula correcta. Puede registrar.")
        self._set_chips(self.mesa_actual, lote, cant, pend)
        self.lbl_esperado.setText(f"Siguiente esperado: {exp_consec}")

        self.codigo_validado = True
        self.btn_registrar.setEnabled(True)

    # =====================================================
    # REGISTRAR carátula (CORREGIDO: registra lo escaneado)
    # =====================================================
    def registrar_caratula(self):
        code = (self.input_caratula.text() or "").strip()
        if not code:
            return

        # 1) Releer aspirante (evita usar self.esperado stale)
        encontrado = obtener_aspirante_por_caratula(code)
        if not encontrado:
            self._set_badge("error", "❌ Carátula no registrada en BD")
            self.input_caratula.selectAll()
            return

        asp_id, _, consec, lote, mesa, cant = encontrado
        mesa_txt = str(mesa).strip()

        # 2) Fijar mesa si no existe
        if self.mesa_actual is None:
            self.mesa_actual = mesa_txt
            self.btn_cambiar_mesa.setEnabled(True)

        # 3) Bloquear mesa distinta
        if mesa_txt != str(self.mesa_actual):
            self._set_badge("error", f"❌ Mesa incorrecta (actual: {self.mesa_actual})")
            self.input_caratula.selectAll()
            return

        # 4) Mesa ya cerrada
        if mesa_ya_cerrada_empaque_final(mesa_txt):
            self._set_badge("error", f"⚠️ La mesa {mesa_txt} ya está CERRADA.")
            self.input_caratula.selectAll()
            return

        # 5) Ya registrado
        if ya_registrado_empaque_final(asp_id):
            pend = contar_pendientes_empaque_final_por_mesa(mesa_txt)
            self._set_badge("info", f"ℹ️ Ya estaba registrado: {consec}. Pendientes: {pend}")
            self.input_caratula.selectAll()
            return

        # 6) Validar orden contra esperado REAL justo antes de insertar
        self.mesa_actual = mesa_txt
        self._cargar_esperado()

        if not self.esperado:
            self._set_badge("ok", f"✅ Mesa {mesa_txt} completa. Escanee el PRECINTO.")
            self._habilitar_precinto()
            self.input_caratula.clear()
            return

        exp_id, _, exp_consec, _, _, _ = self.esperado
        if asp_id != exp_id:
            pend = contar_pendientes_empaque_final_por_mesa(mesa_txt)
            self._set_badge("error", f"❌ Fuera de orden (esperado: {exp_consec})")
            self._set_chips(mesa_txt, lote, cant, pend)
            self.lbl_esperado.setText(f"Siguiente esperado: {exp_consec}")
            self.input_caratula.selectAll()
            return

        # 7) Insertar (registrar EXACTAMENTE este aspirante)
        try:
            registrar_empaque_final_item(mesa_txt, asp_id, int(consec), code)
        except Exception as e:
            QMessageBox.critical(self, "BD", f"No se pudo registrar en empaque_final_items:\n{e}")
            return

        # 8) Verificación rápida: si por alguna razón NO quedó, lo detectamos
        if not ya_registrado_empaque_final(asp_id):
            QMessageBox.warning(
                self,
                "BD",
                "⚠️ No quedó registrado (posible conflicto). Intente de nuevo."
            )
            return

        # 9) Historial UI
        hora = datetime.now().strftime("%H:%M:%S")
        texto = f"✔ {hora} | Carátula {code} | Consecutivo {consec} | Mesa {mesa_txt}"
        self.historial_por_mesa.setdefault(mesa_txt, []).insert(0, texto)
        self._pintar_historial()

        # 10) Limpiar
        self.codigo_validado = False
        self.btn_registrar.setEnabled(False)
        self.input_caratula.clear()
        self.input_caratula.setFocus()

        # 11) Recalcular esperado y pendientes
        self._cargar_esperado()
        pendientes = contar_pendientes_empaque_final_por_mesa(mesa_txt)

        if not self.esperado:
            self._set_badge("ok", f"✅ Mesa {mesa_txt} COMPLETA. Escanee el PRECINTO.")
            self.lbl_esperado.setText("✅ Mesa completa. Escanee el PRECINTO.")
            self._set_chips(mesa_txt, lote, cant, pendientes)
            self._habilitar_precinto()
        else:
            _, _, exp_consec2, _, _, _ = self.esperado
            self._set_badge("info", f"En espera… (siguiente: {exp_consec2})")
            self.lbl_esperado.setText(f"Siguiente esperado: {exp_consec2}")
            self._set_chips(mesa_txt, lote, cant, pendientes)

    # =====================================================
    # PRECINTO: habilitar solo cuando termine
    # =====================================================
    def _habilitar_precinto(self):
        self.input_precinto.setEnabled(True)
        self.btn_cerrar_mesa.setEnabled(True)
        self.btn_cerrar_mesa.setObjectName("success")
        self.btn_cerrar_mesa.style().unpolish(self.btn_cerrar_mesa)
        self.btn_cerrar_mesa.style().polish(self.btn_cerrar_mesa)
        QTimer.singleShot(200, self.input_precinto.setFocus)

    def _deshabilitar_precinto(self):
        self.input_precinto.setEnabled(False)
        self.btn_cerrar_mesa.setEnabled(False)
        self.btn_cerrar_mesa.setObjectName("secondary")
        self.btn_cerrar_mesa.style().unpolish(self.btn_cerrar_mesa)
        self.btn_cerrar_mesa.style().polish(self.btn_cerrar_mesa)
        self.input_precinto.clear()

    # =====================================================
    # Cerrar mesa
    # =====================================================
    def cerrar_mesa(self):
        if self.mesa_actual is None:
            QMessageBox.warning(self, "Mesa", "Primero escanee una carátula para fijar la mesa.")
            return

        mesa_txt = str(self.mesa_actual)

        pendientes = contar_pendientes_empaque_final_por_mesa(mesa_txt)
        if pendientes > 0:
            QMessageBox.warning(
                self,
                "Pendientes",
                f"Aún faltan carátulas por registrar.\nPendientes: {pendientes}\n\nNo se puede pedir PRECINTO todavía."
            )
            self.input_caratula.setFocus()
            return

        if mesa_ya_cerrada_empaque_final(mesa_txt):
            QMessageBox.warning(self, "Mesa cerrada", f"La mesa {mesa_txt} ya fue cerrada.")
            return

        codigo_precinto = (self.input_precinto.text() or "").strip()
        if not codigo_precinto:
            QMessageBox.warning(self, "Precinto", "Escanee el código del PRECINTO para cerrar la mesa.")
            return

        try:
            existe = precinto_existe(codigo_precinto)
            usado = precinto_esta_usado(codigo_precinto) if existe else False
        except Exception as e:
            QMessageBox.critical(self, "BD", f"No se pudo validar precinto:\n{e}")
            return

        if usado:
            QMessageBox.critical(self, "Precinto usado", "❌ Ese precinto ya está marcado como usado.")
            self.input_precinto.selectAll()
            return

        try:
            cantidad_mesa = contar_total_por_mesa(mesa_txt)
        except Exception as e:
            QMessageBox.critical(self, "BD", f"No se pudo calcular cantidad de mesa:\n{e}")
            return

        try:
            registrar_cierre_mesa_empaque_final(mesa_txt, codigo_precinto, cantidad_mesa)
            registrar_precinto_uso(codigo_precinto, self.historial_id)
        except Exception as e:
            QMessageBox.critical(self, "BD", f"No se pudo cerrar la mesa:\n{e}")
            return

        zpl = self._zpl_mesa_cantidad(mesa_txt, cantidad_mesa, codigo_precinto)
        ok = imprimir_zebra(zpl)

        if not ok:
            QMessageBox.warning(
                self,
                "Impresora",
                "✅ Mesa cerrada, pero no se pudo imprimir el sticker.\nRevise la impresora predeterminada."
            )
        else:
            QMessageBox.information(
                self,
                "Mesa cerrada",
                f"✅ Mesa {mesa_txt} cerrada correctamente.\n\nPrecinto: {codigo_precinto}\nCantidad: {cantidad_mesa}"
            )

        self._set_badge("ok", f"✅ Mesa {mesa_txt} cerrada. Puede cambiar mesa.")
        self._deshabilitar_precinto()

    def _zpl_mesa_cantidad(self, mesa: str, cantidad: int, precinto: str):
        mesa = str(mesa)
        cantidad = int(cantidad)
        precinto = str(precinto)
        return f"""
^XA
^CI28
^PW812
^LL406
^FO30,30^A0N,50,50^FDMESA: {mesa}^FS
^FO30,95^A0N,45,45^FDCANTIDAD: {cantidad}^FS
^FO30,160^A0N,30,30^FDPRECINTO: {precinto}^FS
^FO30,210^BY2,2,80^BCN,80,Y,N,N^FD{precinto}^FS
^XZ
""".strip()

    # =====================================================
    # CAMBIAR MESA
    # =====================================================
    def cambiar_mesa(self):
        resp = QMessageBox.question(
            self,
            "Cambiar mesa",
            "¿Desea cambiar de mesa?\n\nSe reiniciará la sesión de la mesa actual.",
            QMessageBox.Yes | QMessageBox.No
        )
        if resp != QMessageBox.Yes:
            return

        self.mesa_actual = None
        self.esperado = None
        self.codigo_validado = False

        self.input_caratula.clear()
        self.input_caratula.setFocus()

        self.btn_registrar.setEnabled(False)
        self.btn_cambiar_mesa.setEnabled(False)

        self._refrescar_ui_inicial()

    # =====================================================
    # VOLVER AL MENÚ
    # =====================================================
    def volver_menu(self):
        resp = QMessageBox.question(
            self,
            "Volver al menú",
            "¿Desea regresar al menú principal?\text\nSe cerrará esta ventana.",
            QMessageBox.Yes | QMessageBox.No
        )
        if resp != QMessageBox.Yes:
            return

        if self.menu_window is not None:
            self.menu_window.show()
            self.close()
            return

        from ui.menu_window import MenuWindow
        self.menu = MenuWindow()
        self.menu.show()
        self.close()
