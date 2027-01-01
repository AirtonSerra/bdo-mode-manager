"""Aba Perfis: pasta do jogo e lista de perfis."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .componentes import Botao, Cartao, encurtar_meio, titulo_secao
from .desenho import imagem_simbolo
from .dica import Dica
from .lista_perfis import ListaPerfis
from .paletas import FONTE, FONTE_FORTE
from ..dominio.textos import tr


class PaginaPerfis(tk.Frame):
    def __init__(self, pai, cores, recursos, ao_selecionar_pasta, ao_aplicar):
        super().__init__(pai, bg=cores["fundo"])
        self._cores = cores
        self._certo = imagem_simbolo(self, "certo", 12, cores["sucesso"], cores["cartao"], 8)
        self._montar_jogo(ao_selecionar_pasta)
        secao = tk.Frame(self, bg=cores["fundo"])
        secao.pack(fill="x", pady=(14, 8))
        titulo_secao(secao, cores, tr("Perfis disponíveis")).pack(side="left")
        self._situacao = tk.Label(secao, font=(FONTE, 9), bg=cores["fundo"], anchor="e", bd=0,
                                  fg=cores["texto_secundario"], justify="right", wraplength=380)
        self._situacao.pack(side="right")
        self.lista = ListaPerfis(self, cores, recursos, ao_aplicar)
        self.lista.pack(fill="both", expand=True)

    def _montar_jogo(self, ao_selecionar_pasta):
        cores, cor = self._cores, self._cores["cartao"]
        cartao = Cartao(self, cor, cores["borda"], cores["fundo"])
        cartao.pack(fill="x")
        linha = tk.Frame(cartao, bg=cor)
        linha.pack(fill="x", padx=14, pady=12)
        self.botao_pasta = Botao(linha, cores, text=tr("Alterar pasta"), command=ao_selecionar_pasta,
                                 state="disabled")
        self.botao_pasta.pack(side="right", padx=(12, 0))
        # O botão muda de largura com o idioma; o texto ocupa o que sobra do cartão.
        self._largura_texto = 420 - self.botao_pasta.winfo_reqwidth()
        self._status = tk.Label(linha, font=(FONTE_FORTE, 10), bg=cor, fg=cores["texto_secundario"],
                                anchor="w", justify="left", bd=0, compound="left",
                                wraplength=self._largura_texto)
        self._status.pack(fill="x")
        self._fonte_caminho = tkfont.Font(root=self, font=(FONTE, 9))
        self._caminho = tk.Label(linha, font=self._fonte_caminho, bg=cor,
                                 fg=cores["texto_secundario"], anchor="w", bd=0)
        self._dica = Dica(self._caminho, cores)
        self._andamento = ttk.Progressbar(cartao, mode="indeterminate",
                                          style="App.Horizontal.TProgressbar")

    def mostrar_jogo(self, texto, tom, pasta="", buscando=False):
        self._status.config(text=texto, fg=self._cores[tom],
                            image=self._certo if tom == "sucesso" else "")
        # O caminho é encurtado no cartão; o texto completo fica na dica do mouse.
        self._dica.texto = pasta
        self._caminho.config(text=encurtar_meio(pasta, self._fonte_caminho.measure,
                                                self._largura_texto))
        if pasta:
            self._caminho.pack(fill="x", pady=(3, 0))
        else:
            self._caminho.pack_forget()
        self.botao_pasta.config(state="disabled" if buscando else "normal")
        if buscando and not self._andamento.winfo_manager():
            self._andamento.pack(fill="x", padx=14, pady=(0, 12))
            self._andamento.start(15)
        elif not buscando and self._andamento.winfo_manager():
            self._andamento.stop()
            self._andamento.pack_forget()

    def mostrar_situacao(self, texto):
        self._situacao.config(text=texto)
