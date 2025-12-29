import tkinter as tk
from tkinter import ttk

class ModalProgreso(tk.Toplevel):

    def __init__(self, master):
        super().__init__(master)
        self.title("Procesando…")
        self.geometry("350x120")
        self.resizable(False, False)
        self.configure(bg="white")

        self.grab_set()  # ventana modal

        lbl = tk.Label(self, text="Procesando, por favor espere…", bg="white", font=("Arial", 12))
        lbl.pack(pady=10)

        self.pb = ttk.Progressbar(self, mode="indeterminate")
        self.pb.pack(fill="x", padx=20, pady=10)
        self.pb.start(15)

    def cerrar(self):
        self.pb.stop()
        self.destroy()
