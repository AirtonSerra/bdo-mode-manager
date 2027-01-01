"""Versão e atualização, visíveis em todas as abas."""

import tkinter as tk

from .componentes import Botao
from .easter_egg import VersaoEasterEgg
from .paletas import FONTE
from ..dominio.textos import tr


class Rodape(tk.Frame):
    def __init__(self, pai, cores, escuro, versao, ao_atualizar):
        fundo = cores["topo"]
        super().__init__(pai, bg=fundo)
        self.botao = Botao(self, cores, fundo=fundo, text=tr("Verificar atualização"),
                           command=ao_atualizar)
        self.botao.pack(side="right", padx=(8, 0))
        informacoes = tk.Frame(self, bg=fundo)
        informacoes.pack(side="left", fill="x", expand=True)
        linha = tk.Frame(informacoes, bg=fundo)
        linha.pack(fill="x")
        numero = tk.Label(linha, text=tr("Versão {versao}", versao=tr(versao)), font=(FONTE, 9), bg=fundo,
                          fg=cores["texto_secundario"])
        numero.pack(side="left")
        frase = tk.Label(linha, text="", font=(FONTE, 9, "bold"), bg=fundo,
                         fg=cores["texto_secundario"])
        frase.pack(side="left", padx=(14, 0))
        VersaoEasterEgg(numero, frase, cores, escuro)
        self._mensagem = tk.Label(informacoes, font=(FONTE, 9), bg=fundo,
                                  fg=cores["texto_secundario"], anchor="w", wraplength=260)
        self._mensagem.pack(fill="x")

    def mostrar(self, mensagem, texto_botao, destaque, habilitado):
        self._mensagem.config(text=mensagem)
        self.botao.estilo("primario" if destaque else "secundario")
        self.botao.config(text=texto_botao, state="normal" if habilitado else "disabled")
