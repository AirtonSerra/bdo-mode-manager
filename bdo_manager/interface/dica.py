"""Dica de contexto."""

import tkinter as tk

from .componentes import Botao
from .paletas import FONTE

_LADO_AJUDA = 20


class Dica:
    """Texto que aparece ao parar o mouse ou o foco sobre um widget."""

    def __init__(self, widget, cores, texto=""):
        self.widget, self.cores = widget, cores
        self.texto = texto
        self.agendamento = None
        self.popup = None
        widget.bind("<Enter>", self.agendar, add="+")
        widget.bind("<Leave>", self.ocultar, add="+")
        widget.bind("<ButtonPress>", self.ocultar, add="+")
        widget.bind("<FocusIn>", self.agendar, add="+")
        widget.bind("<FocusOut>", self.ocultar, add="+")
        widget.bind("<Destroy>", self.ocultar, add="+")

    def agendar(self, event=None):
        self.ocultar()
        self.agendamento = self.widget.after(500, self.mostrar)

    def mostrar(self):
        self.agendamento = None
        if not self.texto:
            return
        self.popup = tk.Toplevel(self.widget, bg=self.cores["cartao"])
        self.popup.attributes("-alpha", 0.0)
        self.popup.withdraw()
        self.popup.overrideredirect(True)
        tk.Label(self.popup, text=self.texto, justify="left", wraplength=310,
                 font=(FONTE, 9), bg=self.cores["cartao"], fg=self.cores["texto"],
                 padx=10, pady=7, highlightthickness=1,
                 highlightbackground=self.cores["botao_borda"]).pack()
        self.popup.update_idletasks()
        x = max(0, min(self.widget.winfo_rootx(),
                       self.widget.winfo_screenwidth() - self.popup.winfo_reqwidth()))
        y = max(0, self.widget.winfo_rooty() - self.popup.winfo_reqheight() - 8)
        self.popup.geometry(f"+{x}+{y}")
        self.popup.deiconify()
        self.popup.update_idletasks()
        self.popup.attributes("-alpha", 1.0)

    def ocultar(self, event=None):
        if self.agendamento is not None:
            self.widget.after_cancel(self.agendamento)
            self.agendamento = None
        if self.popup is not None:
            self.popup.destroy()
            self.popup = None


class Ajuda(Botao):
    """Interrogação que explica a opção ao lado; clique ou Enter mostram na hora."""

    def __init__(self, pai, cores):
        super().__init__(pai, cores, altura=_LADO_AJUDA, largura=_LADO_AJUDA, raio=_LADO_AJUDA // 2,
                         text="?", font=(FONTE, 9), command=self._mostrar)
        self.dica = Dica(self, cores)

    def _mostrar(self):
        self.dica.ocultar()
        self.dica.mostrar()
