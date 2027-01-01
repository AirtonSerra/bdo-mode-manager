"""Imagens e apresentação de cada perfil."""

import os
import tkinter as tk

from ..dominio.textos import tr

_PERFIS = {
    "batata": ("perfil-batata.png", "Texturas simplificadas, com foco no desempenho."),
    "semi batata": ("perfil-semi-batata.png",
                    "Simplificação moderada das texturas, preservando alguns detalhes."),
    "normal": ("perfil-normal.png", "Texturas completas, sem simplificação."),
    "original": ("perfil-original.png", "Visual original do jogo, sem DXVK."),
}


def descricao_perfil(nome):
    return tr(_PERFIS.get(nome.casefold(), (None, "Perfil personalizado do DXVK."))[1])


class Recursos:
    def __init__(self, raiz, pasta):
        self._raiz, self._pasta = raiz, pasta
        self._imagens = {}
        self.titulo = self._imagem("bdo-mode-manager-title.png")
        self.mascote = self._imagem("bdo-mode-manager-header.png")

    def _imagem(self, nome):
        """Guarda a referência, que o Tk não mantém. Vazio quando o arquivo falta."""
        if nome not in self._imagens:
            caminho = os.path.join(self._pasta, nome)
            self._imagens[nome] = (tk.PhotoImage(master=self._raiz, file=caminho)
                                   if os.path.isfile(caminho) else "")
        return self._imagens[nome]

    def bandeira(self, idioma):
        return self._imagem(f"idioma-{idioma}.png")

    def icone_perfil(self, pai, nome, cores):
        arquivo = _PERFIS.get(nome.casefold(), (None,))[0]
        imagem = self._imagem(arquivo) if arquivo else ""
        if imagem:
            return tk.Label(pai, image=imagem, bg=cores["realce"], bd=0)
        return tk.Label(pai, text="⚙", font=("Segoe UI Symbol", 17), bg=cores["realce"],
                        fg=cores["texto"], bd=0)
