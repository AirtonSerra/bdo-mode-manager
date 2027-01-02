"""Composição da janela: barra de título, cabeçalho, abas e rodapé."""

import tkinter as tk

from .barra_titulo import BarraTitulo
from .componentes import ALTURA_ABA, Aba, Botao, Cartao
from .dica import Dica
from .pagina_configuracoes import PaginaConfiguracoes
from .pagina_perfis import PaginaPerfis
from .paletas import FONTE, FONTE_FORTE
from .rodape import Rodape
from ..dominio.textos import tr


class Visao(tk.Frame):
    """Uma árvore de widgets em um tema. A troca de tema monta outra Visao.

    Não guarda estado do app: os controladores o reapresentam em cada Visao nova.
    """

    def __init__(self, janela, cores, escuro, recursos, acoes, preferencias, versao, aba):
        super().__init__(janela, bg=cores["topo"])
        self._cores = cores
        BarraTitulo(self, cores, recursos, acoes.minimizar, acoes.fechar).pack(fill="x", side="top")
        self._montar_cabecalho(recursos)
        self.rodape = Rodape(self, cores, escuro, versao, acoes.atualizar)
        self.rodape.pack(side="bottom", fill="x", padx=14, pady=12)
        fichario, area = self._montar_fichario()
        self.perfis = PaginaPerfis(area, cores, recursos, acoes.selecionar_pasta, acoes.aplicar)
        self.configuracoes = PaginaConfiguracoes(area, cores, recursos, preferencias,
                                                 acoes.mudar_tema, acoes.mudar_idioma,
                                                 acoes.mudar_abertura)
        self._abas = {}
        posicao = 14
        for nome, texto, pagina in (("perfis", tr("Perfis"), self.perfis),
                                    ("configuracoes", tr("Configurações"), self.configuracoes)):
            pagina.grid(row=0, column=0, sticky="nsew")
            botao = Aba(fichario, cores, text=texto, command=lambda alvo=nome: self.mostrar_aba(alvo))
            botao.place(x=posicao, y=0)
            posicao += botao.winfo_reqwidth() + 4
            self._abas[nome] = (pagina, botao)
        self._montar_feedback(fichario, acoes.enviar_feedback)
        self.mostrar_aba(aba)

    def _montar_feedback(self, fichario, comando):
        """No canto oposto às abas: junto de minimizar, receberia cliques por engano."""
        self.feedback = Botao(fichario, self._cores, fundo=self._cores["topo"], altura=28, margem=12,
                              text=tr("Enviar feedback"), font=(FONTE, 9), command=comando)
        self.feedback.place(relx=1, x=0, y=(ALTURA_ABA - 28) // 2 - 2, anchor="ne")
        Dica(self.feedback, self._cores, tr("Abre o Discord do BDO Mode Manager."))

    def _montar_cabecalho(self, recursos):
        fundo = self._cores["topo"]
        cabecalho = tk.Frame(self, bg=fundo)
        cabecalho.pack(fill="x", padx=24, pady=(8, 12))
        tk.Label(cabecalho, image=recursos.mascote, bg=fundo, bd=0).pack(side="left", padx=(0, 14))
        titulos = tk.Frame(cabecalho, bg=fundo)
        titulos.pack(side="left", fill="x", expand=True)
        tk.Label(titulos, text=tr("Escolha o visual do jogo"), font=(FONTE_FORTE, 18), bg=fundo,
                 fg=self._cores["texto"], anchor="w", bd=0).pack(fill="x")
        tk.Label(titulos, text=tr("Mais desempenho ou mais detalhes no Black Desert"),
                 font=(FONTE, 10), bg=fundo, bd=0, fg=self._cores["texto_secundario"],
                 anchor="w").pack(fill="x", pady=(2, 0))

    def _montar_fichario(self):
        """O quadro começa sob as abas; a ativa cobre 1 px da borda e se emenda ao conteúdo."""
        cores = self._cores
        fichario = tk.Frame(self, bg=cores["topo"])
        fichario.pack(fill="both", expand=True, padx=14)
        quadro = Cartao(fichario, cores["fundo"], cores["botao_borda"], cores["topo"])
        quadro.pack(fill="both", expand=True, pady=(ALTURA_ABA - 1, 0))
        area = tk.Frame(quadro, bg=cores["fundo"])
        area.pack(fill="both", expand=True, padx=12, pady=(14, 12))
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)
        return fichario, area

    def mostrar_aba(self, escolhida):
        """As páginas ficam sempre montadas: trocar apenas a ordem evita piscar."""
        self.aba_atual = escolhida
        for nome, (pagina, botao) in self._abas.items():
            botao.estilo("ativa" if nome == escolhida else "inativa")
            definir_foco_teclado(pagina, nome == escolhida)
        self._abas[escolhida][0].tkraise()


def definir_foco_teclado(widget, permitido):
    """Impede que o Tab alcance os controles da página escondida."""
    if isinstance(widget, (tk.Button, tk.Checkbutton)):
        widget.configure(takefocus=permitido)
    for filho in widget.winfo_children():
        definir_foco_teclado(filho, permitido)
