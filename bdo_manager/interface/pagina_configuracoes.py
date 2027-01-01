"""Aba Configurações."""

import tkinter as tk

from .componentes import Botao, Cartao, Interruptor, titulo_secao
from .paletas import FONTE, FONTE_FORTE
from ..dominio.textos import IDIOMAS, tr

_LARGURA_ESCOLHAS = 370
_TEMAS = (("sistema", "Igual ao Windows"), ("claro", "Claro"), ("escuro", "Escuro"))
_OPCOES = (
    ("verificar_atualizacoes", "Procurar atualizações ao abrir",
     "Apenas avisa. Nada é baixado sem a sua confirmação."),
    ("abrir_launcher", "Abrir o launcher depois de aplicar um perfil",
     "Só abre se o jogo e o launcher estiverem fechados."),
    ("minimizar_ao_aplicar", "Minimizar depois de aplicar um perfil",
     "Sai da frente depois da mensagem de sucesso."),
    ("minimizar_para_bandeja", "Minimizar para a bandeja",
     "O gerenciador fica só ao lado do relógio do Windows."),
)


class PaginaConfiguracoes(tk.Frame):
    def __init__(self, pai, cores, recursos, preferencias, ao_mudar_tema, ao_mudar_idioma):
        super().__init__(pai, bg=cores["fundo"])
        self._cores, self._preferencias = cores, preferencias
        self.escolhas = {}
        titulo_secao(self, cores, tr("Aparência e idioma")).pack(fill="x", pady=(0, 8))
        cartao = self._cartao()
        self._montar_escolha(cartao, "tema", tr("Tema"), [
            (valor, tr(texto), None) for valor, texto in _TEMAS], ao_mudar_tema)
        self._divisoria(cartao)
        self._montar_escolha(cartao, "idioma", tr("Idioma"), [
            ("sistema", tr("Igual ao Windows"), None),
            *((idioma.codigo, idioma.nome, recursos.bandeira(idioma.codigo))
              for idioma in IDIOMAS.values())], ao_mudar_idioma)
        self.mostrar_escolhas()
        titulo_secao(self, cores, tr("Comportamento")).pack(fill="x", pady=(12, 8))
        self._montar_comportamento()

    def _cartao(self):
        cores = self._cores
        cartao = Cartao(self, cores["cartao"], cores["borda"], cores["fundo"])
        cartao.pack(fill="x")
        return cartao

    def _divisoria(self, cartao):
        tk.Frame(cartao, bg=self._cores["borda"], height=1).pack(fill="x", padx=16)

    def _montar_escolha(self, cartao, nome, titulo, opcoes, ao_mudar):
        """Botões exclusivos (valor, texto, símbolo); `nome` é a preferência correspondente.

        O que não couber ao lado do título continua na linha de baixo.
        """
        cor = self._cores["cartao"]
        linha = tk.Frame(cartao, bg=cor)
        linha.pack(fill="x", padx=16, pady=9)
        tk.Label(linha, text=titulo, font=(FONTE_FORTE, 10), bg=cor, fg=self._cores["texto"],
                 anchor="w", bd=0).pack(side="left")
        area = tk.Frame(linha, bg=cor)
        area.pack(side="right")
        self.escolhas[nome] = {}
        fila, largura = None, _LARGURA_ESCOLHAS
        for valor, texto, simbolo in opcoes:
            botao = Botao(area, self._cores, text=texto, simbolo=simbolo, margem=12,
                          command=lambda v=valor: ao_mudar(v))
            largura += botao.winfo_reqwidth() + 8
            if largura > _LARGURA_ESCOLHAS:
                fila = tk.Frame(area, bg=cor)
                fila.pack(anchor="e", pady=(0 if not self.escolhas[nome] else 8, 0))
                largura = botao.winfo_reqwidth() + 8
            botao.pack(in_=fila, side="left", padx=(8, 0))
            botao.lift()
            self.escolhas[nome][valor] = botao

    def mostrar_escolhas(self):
        for nome, botoes in self.escolhas.items():
            for valor, botao in botoes.items():
                escolhido = valor == getattr(self._preferencias, nome)
                botao.estilo("selo" if escolhido else "secundario")

    def _montar_comportamento(self):
        cartao = self._cartao()
        for indice, (nome, titulo, descricao) in enumerate(_OPCOES):
            if indice:
                self._divisoria(cartao)
            linha = tk.Frame(cartao, bg=self._cores["cartao"])
            linha.pack(fill="x", padx=16, pady=8)
            Interruptor(linha, self._cores, getattr(self._preferencias, nome),
                        lambda ligado, n=nome: self._preferencias.mudar(n, ligado)).pack(side="right")
            self._textos(linha, tr(titulo), tr(descricao)).pack(side="left", fill="x", expand=True)

    def _textos(self, pai, titulo, descricao):
        cores, cor = self._cores, self._cores["cartao"]
        textos = tk.Frame(pai, bg=cor)
        tk.Label(textos, text=titulo, font=(FONTE_FORTE, 10), bg=cor, fg=cores["texto"],
                 anchor="w", bd=0).pack(fill="x")
        tk.Label(textos, text=descricao, font=(FONTE, 9), bg=cor, fg=cores["texto_secundario"],
                 anchor="w", justify="left", bd=0, wraplength=340).pack(fill="x", pady=(2, 0))
        return textos
