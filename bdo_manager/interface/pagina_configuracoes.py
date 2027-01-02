"""Aba Configurações."""

import tkinter as tk

from .componentes import Botao, Cartao, Interruptor, titulo_secao
from .dica import Ajuda, Dica
from .paletas import FONTE_FORTE
from ..dominio.textos import IDIOMAS, tr

_LARGURA_ESCOLHAS = 370
_TEMAS = (("sistema", "Igual ao Windows"), ("claro", "Claro"), ("escuro", "Escuro"))
_AO_APLICAR = (("nada", "Manter aberto"), ("minimizar", "Minimizar"), ("fechar", "Fechar"))
_ABRIR_JOGO = (("nao", "Não"), ("launcher", "Launcher"), ("arquivo", "Meu arquivo"))
_OPCOES = (
    ("verificar_atualizacoes", "Procurar atualizações ao abrir",
     "Apenas avisa. Nada é baixado sem a sua confirmação."),
    ("minimizar_para_bandeja", "Minimizar para a bandeja",
     "O gerenciador fica só ao lado do relógio do Windows."),
)


class PaginaConfiguracoes(tk.Frame):
    def __init__(self, pai, cores, recursos, preferencias, ao_mudar_tema, ao_mudar_idioma,
                 ao_mudar_abertura):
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
        titulo_secao(self, cores, tr("Depois de aplicar um perfil")).pack(fill="x", pady=(12, 8))
        self._montar_depois_de_aplicar(ao_mudar_abertura)
        titulo_secao(self, cores, tr("Comportamento")).pack(fill="x", pady=(12, 8))
        self._montar_comportamento()
        self.mostrar_escolhas()

    def _cartao(self):
        cores = self._cores
        cartao = Cartao(self, cores["cartao"], cores["borda"], cores["fundo"])
        cartao.pack(fill="x")
        return cartao

    def _divisoria(self, cartao):
        tk.Frame(cartao, bg=self._cores["borda"], height=1).pack(fill="x", padx=16)

    def _montar_escolha(self, cartao, nome, titulo, opcoes, ao_mudar):
        """Botões exclusivos (valor, texto, símbolo); `nome` é a preferência correspondente.

        O que não couber ao lado do título continua na linha de baixo. Devolve a linha.
        """
        cor = self._cores["cartao"]
        linha = tk.Frame(cartao, bg=cor)
        linha.pack(fill="x", padx=16, pady=7)
        self._titulo(linha, titulo)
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
        return linha

    def mostrar_escolhas(self):
        for nome, botoes in self.escolhas.items():
            for valor, botao in botoes.items():
                escolhido = valor == getattr(self._preferencias, nome)
                botao.estilo("selo" if escolhido else "secundario")
        arquivo = self._preferencias.arquivo_inicializacao
        self._dica_arquivo.texto = arquivo
        explicacao = tr("Não: você abre o jogo quando quiser.\n"
                        "Launcher: abre o launcher do Black Desert.\n"
                        "Meu arquivo: executa o arquivo que você usa para iniciar o jogo. "
                        "Arquivos .bat e .cmd abrem como administrador. Clique de novo para trocar.\n\n"
                        "O jogo só é aberto se ele e o launcher estiverem fechados.")
        if arquivo:
            explicacao += "\n\n" + tr("Arquivo escolhido: {arquivo}", arquivo=arquivo)
        self.ajuda_abertura.dica.texto = explicacao

    def _mudar_ao_aplicar(self, valor):
        self._preferencias.mudar("ao_aplicar", valor)
        self.mostrar_escolhas()

    def _montar_depois_de_aplicar(self, ao_mudar_abertura):
        cartao = self._cartao()
        self._montar_escolha(cartao, "ao_aplicar", tr("Gerenciador"), [
            (valor, tr(texto), None) for valor, texto in _AO_APLICAR], self._mudar_ao_aplicar)
        self._divisoria(cartao)
        linha = self._montar_escolha(cartao, "abrir_jogo", tr("Abrir o jogo"), [
            (valor, tr(texto), None) for valor, texto in _ABRIR_JOGO], ao_mudar_abertura)
        self.ajuda_abertura = self._ajuda(linha)
        self._dica_arquivo = Dica(self.escolhas["abrir_jogo"]["arquivo"], self._cores)

    def _montar_comportamento(self):
        cartao = self._cartao()
        for posicao, (nome, titulo, descricao) in enumerate(_OPCOES):
            if posicao:
                self._divisoria(cartao)
            linha = tk.Frame(cartao, bg=self._cores["cartao"])
            linha.pack(fill="x", padx=16, pady=7)
            Interruptor(linha, self._cores, getattr(self._preferencias, nome),
                        lambda ligado, n=nome: self._preferencias.mudar(n, ligado)).pack(side="right")
            self._titulo(linha, tr(titulo))
            self._ajuda(linha, tr(descricao))

    def _titulo(self, linha, texto):
        tk.Label(linha, text=texto, font=(FONTE_FORTE, 10), bg=self._cores["cartao"],
                 fg=self._cores["texto"], anchor="w", bd=0).pack(side="left")

    def _ajuda(self, linha, texto=""):
        ajuda = Ajuda(linha, self._cores)
        ajuda.dica.texto = texto
        ajuda.pack(side="left", padx=(8, 0))
        return ajuda
