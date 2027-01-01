"""Cards dos perfis, com rolagem quando há perfis personalizados."""

import tkinter as tk

from .componentes import Botao, Cartao, criar_rolagem
from .paletas import FONTE, FONTE_FORTE
from .recursos import descricao_perfil
from ..dominio.perfis import eh_original, nome_exibicao
from ..dominio.textos import tr


class CardPerfil(Cartao):
    def __init__(self, pai, cores, recursos, nome, ao_aplicar, alcancavel):
        cor, realce = cores["cartao"], cores["realce"]
        super().__init__(pai, cor, cores["borda"], cores["fundo"])
        self._cores = cores
        self.columnconfigure(1, weight=1)
        moldura = Cartao(self, realce, realce, cor)
        moldura.configure(width=52, height=52)
        moldura.grid(row=0, column=0, padx=(14, 12), pady=12)
        recursos.icone_perfil(moldura, nome, cores).place(relx=0.5, rely=0.5, anchor="center")
        textos = tk.Frame(self, bg=cor)
        textos.grid(row=0, column=1, sticky="ew", pady=10)
        cabecalho = tk.Frame(textos, bg=cor)
        cabecalho.pack(fill="x")
        tk.Label(cabecalho, text=nome_exibicao(nome), font=(FONTE_FORTE, 12), bg=cor,
                 fg=cores["texto"], bd=0, wraplength=210, justify="left").pack(side="left")
        tk.Label(cabecalho, text="DirectX" if eh_original(nome) else "Vulkan", font=(FONTE, 8),
                 bg=realce, fg=cores["texto_secundario"], bd=0, padx=6,
                 pady=1).pack(side="left", padx=(8, 0))
        tk.Label(textos, text=descricao_perfil(nome), font=(FONTE, 9), bg=cor, bd=0,
                 fg=cores["texto_secundario"], anchor="w", justify="left",
                 wraplength=280).pack(fill="x", pady=(3, 0))
        self.acao = Botao(self, cores, fundo=cor, text=tr("Aplicar"), takefocus=alcancavel,
                          command=lambda: ao_aplicar(nome))
        self.acao.grid(row=0, column=2, padx=(10, 14))

    def mostrar(self, ativo, habilitado):
        self.contorno(self._cores["destaque" if ativo else "borda"], 2 if ativo else 1)
        self.acao.estilo("selo" if ativo else "secundario")
        self.acao.config(text=tr("Ativo") if ativo else tr("Aplicar"), simbolo="certo" if ativo else None,
                         state="normal" if habilitado else "disabled")


class ListaPerfis(tk.Frame):
    def __init__(self, pai, cores, recursos, ao_aplicar):
        super().__init__(pai, bg=cores["fundo"])
        self._cores, self._recursos, self._ao_aplicar = cores, recursos, ao_aplicar
        self.cards = {}
        self._canvas = tk.Canvas(self, bg=cores["fundo"], highlightthickness=0)
        self._rolagem = criar_rolagem(self, self._canvas.yview)
        self._canvas.configure(yscrollcommand=self._atualizar_rolagem)
        self._canvas.pack(side="left", fill="both", expand=True)
        self._quadro = tk.Frame(self._canvas, bg=cores["fundo"])
        item = self._canvas.create_window((0, 0), window=self._quadro, anchor="nw")
        self._quadro.bind("<Configure>", lambda evento: self._canvas.configure(
            scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda evento: self._canvas.itemconfigure(
            item, width=evento.width))

    def atualizar(self, nomes, ativo, habilitado, alcancavel=True):
        """Altera os cards existentes: recriá-los a cada mudança faria o painel piscar.

        Retorna True quando a lista mudou e os cards precisaram ser refeitos.
        """
        refazer = list(self.cards) != nomes
        if refazer:
            for card in self.cards.values():
                card.destroy()
            self.cards = {nome: CardPerfil(self._quadro, self._cores, self._recursos, nome,
                                           self._ao_aplicar, alcancavel) for nome in nomes}
            for card in self.cards.values():
                card.pack(fill="x", pady=(0, 8))
        for nome, card in self.cards.items():
            card.mostrar(nome == ativo, habilitado)
        return refazer

    def altura_faltante(self):
        """Pixels que faltam para mostrar todos os cards; zero antes do primeiro layout."""
        altura = self._canvas.winfo_height()
        return 0 if altura <= 1 else max(0, self._quadro.winfo_reqheight() + 8 - altura)

    def rolar(self, unidades):
        if self._rolagem.winfo_manager():
            self._canvas.yview_scroll(unidades, "units")

    def _atualizar_rolagem(self, inicio, fim):
        self._rolagem.set(inicio, fim)
        precisa = float(inicio) > 0.0 or float(fim) < 1.0
        if precisa and not self._rolagem.winfo_manager():
            self._rolagem.pack(side="right", fill="y", padx=(6, 0), before=self._canvas)
        elif not precisa and self._rolagem.winfo_manager():
            self._rolagem.pack_forget()
