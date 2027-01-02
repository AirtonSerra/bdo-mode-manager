"""Componentes visuais arredondados, sem conhecimento do jogo."""

import math
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .desenho import aba_ppm, com_simbolo, imagem_arredondada, interruptor_ppm, retangulo_ppm
from .paletas import FONTE, FONTE_FORTE

ALTURA_ABA = 38
_SIMBOLO, _FOLGA = 13, 6  # Lado do símbolo dos botões e distância até o texto.


class Cartao(tk.Frame):
    """Frame com fundo arredondado. Os filhos devem usar a cor do cartão."""

    def __init__(self, pai, cor, borda, fundo, raio=10, espessura=1):
        super().__init__(pai, bg=fundo)
        self._raio, self._cor, self._borda = raio, cor, borda
        self._pagina, self._espessura = fundo, espessura
        self._tamanho = None
        self._fundo = tk.Label(self, bg=fundo, bd=0)
        self._fundo.place(x=0, y=0, relwidth=1, relheight=1)
        self.bind("<Configure>", self._desenhar)

    def _desenhar(self, evento=None):
        tamanho = (self.winfo_width(), self.winfo_height())
        if tamanho == self._tamanho or min(tamanho) < 4:
            return
        self._tamanho = tamanho
        self._pintar()

    def _pintar(self):
        self._imagem = imagem_arredondada(self, *self._tamanho, self._raio, self._cor,
                                          self._borda, self._pagina, self._espessura)
        self._fundo.config(image=self._imagem)

    def contorno(self, borda, espessura=1):
        if (borda, espessura) != (self._borda, self._espessura):
            self._borda, self._espessura = borda, espessura
            if self._tamanho is not None:
                self._pintar()


class Botao(tk.Button):
    """tk.Button arredondado, com teclado, foco e invoke nativos.

    O estado inativo é controlado aqui: o Tk cobre com uma trama a imagem de botões
    desativados, deixando o texto ilegível.
    """

    def __init__(self, pai, cores, estilo="secundario", fundo=None, altura=34, margem=16,
                 largura=None, raio=8, **opcoes):
        self._cores, self._estilo = cores, estilo
        self._fundo = fundo or cores["cartao"]
        self._altura, self._margem = altura, margem
        self._largura, self._raio = largura, raio  # Sem largura, acompanha o texto.
        self._sobre = self._foco = False
        self._chave = None
        self._texto, self._simbolo = opcoes.get("text", ""), opcoes.pop("simbolo", None)
        self._comando = opcoes.pop("command", None)
        self._inativo = opcoes.pop("state", "normal") == "disabled"
        self._alcancavel = opcoes.pop("takefocus", True)
        opcoes.setdefault("font", (FONTE_FORTE, 10))
        super().__init__(pai, compound="center", relief="flat", overrelief="flat", bd=0,
                         highlightthickness=0, padx=0, pady=0, bg=self._fundo,
                         activebackground=self._fundo, command=self._acionar,
                         takefocus=self._alcancavel and not self._inativo, **opcoes)
        for evento, nome, valor in (("<Enter>", "_sobre", True), ("<Leave>", "_sobre", False),
                                    ("<FocusIn>", "_foco", True), ("<FocusOut>", "_foco", False)):
            self.bind(evento, lambda _e, n=nome, v=valor: self._mudar(n, v), add="+")
        self._desenhar()

    def _mudar(self, nome, valor):
        setattr(self, nome, valor)
        self._desenhar()

    def estilo(self, nome):
        if nome == self._estilo:
            return
        self._estilo = nome
        self._desenhar()

    def _acionar(self):
        if not self._inativo and self._comando is not None:
            self._comando()

    def cget(self, opcao):
        if opcao == "state":
            return "disabled" if self._inativo else "normal"
        if opcao == "text":
            return self._texto
        return super().cget(opcao)

    def configure(self, cnf=None, **opcoes):
        """`simbolo` aparece antes do texto: um nome de desenho.SIMBOLOS ou uma imagem."""
        nativas = dict(opcoes)
        self._simbolo = nativas.pop("simbolo", self._simbolo)
        if "text" in nativas:
            self._texto = nativas.pop("text")
        if "state" in nativas:
            self._inativo = nativas.pop("state") == "disabled"
        if "takefocus" in nativas:
            self._alcancavel = nativas["takefocus"]
        if "state" in opcoes or "takefocus" in opcoes:
            nativas["takefocus"] = self._alcancavel and not self._inativo
        resultado = super().configure(cnf, **nativas)
        if self._pronto() and ({"text", "simbolo", "state", "font"} & set(opcoes)):
            self._desenhar()
        return resultado

    config = configure

    def _pronto(self):
        return getattr(self, "_chave", None) is not None

    def _desenhar(self):
        c = self._cores
        inativo = self._inativo
        fundo, sobre, borda, texto = {
            "primario": (c["primario"], c["primario_ativo"], c["primario_borda"], c["primario_texto"]),
            "selo": (c["selo"], c["selo_ativo"], c["destaque"], c["selo_texto"]),
        }.get(self._estilo, (c["botao"], c["botao_ativo"], c["botao_borda"], c["texto"]))
        if inativo:
            fundo, borda, texto = c["botao"], c["borda"], c["botao_inativo_texto"]
        elif self._sobre:
            fundo = sobre
        if self._foco and not inativo:
            borda = c["texto"]
        rotulo, medir = self._texto, tkfont.Font(root=self, font=self.cget("font")).measure
        desenhado = isinstance(self._simbolo, str) and self._simbolo
        if self._simbolo:
            lado = _SIMBOLO if desenhado else self._simbolo.width()
            # O texto fica centralizado na imagem: os espaços reservam o lugar do símbolo.
            rotulo = " " * math.ceil((lado + _FOLGA) / medir(" ")) + rotulo
        largura = self._largura or medir(rotulo) + 2 * self._margem
        forma = (largura, self._altura, self._raio, fundo, borda, self._fundo,
                 2 if self._foco and not inativo else 1)
        chave = (forma, str(self._simbolo), texto if desenhado else None)
        if chave != self._chave:
            self._chave = chave
            dados = retangulo_ppm(*forma)
            if desenhado:
                dados = com_simbolo(dados, forma[0], self._simbolo, _SIMBOLO, self._margem,
                                    (self._altura - _SIMBOLO) // 2, texto)
            self._imagem = tk.PhotoImage(master=self, data=dados, format="ppm")
            if self._simbolo and not desenhado:
                topo = (self._altura - self._simbolo.height()) // 2
                self.tk.call(self._imagem, "copy", self._simbolo, "-to", self._margem, topo)
        super().configure(text=rotulo, image=self._imagem, fg=texto, activeforeground=texto,
                          cursor="arrow" if inativo else "hand2")


class Aba(Botao):
    """Aba de pasta: a ativa não tem linha embaixo e se emenda ao painel do conteúdo."""

    def __init__(self, pai, cores, **opcoes):
        super().__init__(pai, cores, "inativa", cores["topo"], altura=ALTURA_ABA, margem=20, **opcoes)

    def _desenhar(self):
        c = self._cores
        ativa = self._estilo == "ativa"
        preenchimento = c["fundo"] if ativa else c["topo_ativo"] if self._sobre else c["topo"]
        texto = c["texto"] if ativa or self._sobre else c["texto_secundario"]
        largura = tkfont.Font(root=self, font=self.cget("font")).measure(self.cget("text"))
        chave = (largura + 2 * self._margem, self._altura, ativa, preenchimento,
                 c["texto"] if self._foco else c["botao_borda"], c["botao_borda"], c["topo"],
                 2 if self._foco else 1)
        if chave != self._chave:
            self._chave = chave
            self._imagem = tk.PhotoImage(master=self, data=aba_ppm(*chave), format="ppm")
        super(Botao, self).configure(image=self._imagem, fg=texto, activeforeground=texto,
                                     cursor="arrow" if ativa else "hand2")


class Interruptor(tk.Checkbutton):
    """Liga/desliga: um Checkbutton nativo, com teclado e foco, desenhado com imagens."""

    def __init__(self, pai, cores, ligado, ao_mudar):
        self._valor = tk.BooleanVar(pai, ligado)
        fundo = cores["cartao"]
        self._imagens = [tk.PhotoImage(master=pai, format="ppm", data=interruptor_ppm(
            marcado, cores["destaque"] if marcado else cores["botao_borda"], fundo))
            for marcado in (False, True)]
        super().__init__(pai, variable=self._valor, image=self._imagens[0],
                         selectimage=self._imagens[1], indicatoron=False, relief="flat",
                         offrelief="flat", overrelief="flat", bd=0, bg=fundo, selectcolor=fundo,
                         activebackground=fundo, highlightthickness=2, highlightbackground=fundo,
                         highlightcolor=cores["texto"], cursor="hand2",
                         command=lambda: ao_mudar(self._valor.get()))


def desenhar_cartoes(widget):
    """Desenha já os cartões com layout calculado, sem esperar pelos eventos do Tk."""
    if isinstance(widget, Cartao):
        widget._desenhar()
    for filho in widget.winfo_children():
        desenhar_cartoes(filho)


def configurar_ttk(pai, cores):
    """Os controles ttk nativos ignoram o tema escuro; o tema clam aceita as cores do app."""
    estilo = ttk.Style(pai)
    estilo.theme_use("clam")
    # O indicador do tema clam ignora a espessura; o do tema default a respeita.
    if "App.pbar" not in estilo.element_names():
        estilo.element_create("App.pbar", "from", "default", "Horizontal.Progressbar.pbar")
    estilo.layout("App.Horizontal.TProgressbar", [("Horizontal.Progressbar.trough", {
        "sticky": "nswe", "children": [("App.pbar", {"side": "left", "sticky": "ns"})]})])
    estilo.configure("App.Horizontal.TProgressbar", troughcolor=cores["realce"],
                     background=cores["destaque"], bordercolor=cores["realce"],
                     lightcolor=cores["realce"], darkcolor=cores["realce"],
                     thickness=4, borderwidth=0)
    estilo.layout("App.Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {
        "sticky": "ns", "children": [("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
    estilo.configure("App.Vertical.TScrollbar", troughcolor=cores["realce"],
                     background=cores["botao_borda"], bordercolor=cores["realce"],
                     lightcolor=cores["botao_borda"], darkcolor=cores["botao_borda"],
                     gripcount=0, width=10, arrowsize=10)
    estilo.map("App.Vertical.TScrollbar", background=[("active", cores["texto_secundario"])])


def criar_rolagem(pai, comando):
    return ttk.Scrollbar(pai, orient="vertical", command=comando, style="App.Vertical.TScrollbar")


def encurtar_meio(texto, medir, largura):
    """Preserva o início e o fim do caminho, que é a parte mais informativa."""
    if medir(texto) <= largura:
        return texto
    for tamanho in range(len(texto) - 1, 1, -1):
        inicio = tamanho // 3
        curto = texto[:inicio] + "…" + texto[len(texto) - (tamanho - inicio):]
        if medir(curto) <= largura:
            return curto
    return "…"


def titulo_secao(pai, cores, texto):
    return tk.Label(pai, text=texto, font=(FONTE_FORTE, 12), bg=cores["fundo"],
                    fg=cores["texto"], anchor="w", bd=0)
