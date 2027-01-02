"""Barra de título própria, com arraste, minimizar e fechar."""

import tkinter as tk

from .paletas import FONTE, FONTE_SIMBOLOS

_FECHAR_ATIVO = "#c42b1c"


class BarraTitulo(tk.Frame):
    def __init__(self, pai, cores, recursos, ao_minimizar, ao_fechar):
        fundo = cores["topo"]
        super().__init__(pai, bg=fundo, height=34)
        self.pack_propagate(False)
        self._cores, self._ultimo = cores, (0, 0)
        icone = tk.Label(self, image=recursos.titulo, bg=fundo, bd=0)
        icone.pack(side="left", padx=(8, 0))
        titulo = tk.Label(self, text="BDO Mode Manager", font=(FONTE, 9), bg=fundo,
                          fg=cores["texto_secundario"])
        titulo.pack(side="left", padx=(10, 0))
        for widget in (self, icone, titulo):
            widget.bind("<ButtonPress-1>", self._iniciar_arraste)
            widget.bind("<B1-Motion>", self._arrastar)
        self._controle("\uE8BB", ao_fechar, _FECHAR_ATIVO, "#ffffff")
        self._controle("\uE921", ao_minimizar, cores["topo_ativo"], cores["texto"])

    def _controle(self, simbolo, comando, fundo_ativo, texto_ativo):
        fundo, texto = self._cores["topo"], self._cores["texto"]

        def normal(evento=None):
            botao.config(bg=fundo, fg=texto)

        def acionar():
            # A janela minimizada não recebe a saída do mouse: sem isto, ela voltaria com o
            # botão ainda realçado. Pinta antes, porque o Windows guarda a última imagem.
            normal()
            botao.update_idletasks()
            comando()

        botao = tk.Button(self, text=simbolo, font=(FONTE_SIMBOLOS, 8), width=5, bg=fundo, fg=texto,
                          activebackground=fundo_ativo, activeforeground=texto_ativo,
                          relief="flat", bd=0, cursor="hand2", command=acionar)
        botao.pack(side="right", fill="y")
        botao.bind("<Enter>", lambda evento: botao.config(bg=fundo_ativo, fg=texto_ativo))
        botao.bind("<Leave>", normal)

    def _iniciar_arraste(self, evento):
        self._ultimo = (evento.x_root, evento.y_root)

    def _arrastar(self, evento):
        janela = self.winfo_toplevel()
        x = janela.winfo_x() + evento.x_root - self._ultimo[0]
        y = janela.winfo_y() + evento.y_root - self._ultimo[1]
        janela.geometry(f"+{x}+{y}")
        self._ultimo = (evento.x_root, evento.y_root)
