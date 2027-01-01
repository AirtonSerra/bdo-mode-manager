"""Janelas modais com o tema do app, no lugar do messagebox do Tk."""

import textwrap
import tkinter as tk

from .componentes import Botao, criar_rolagem
from .desenho import SIMBOLOS, com_simbolo, retangulo_ppm
from .moldura import arredondar_janela
from .paletas import FONTE, FONTE_FORTE
from ..dominio.perfis import nome_exibicao
from ..dominio.textos import tr

_SIMBOLOS = {"info": ("i", "texto_secundario"), "sucesso": ("certo", "sucesso"), "erro": ("erro", "erro"),
             "aviso": ("!", "aviso"), "confirmacao": ("?", "destaque")}


class Dialogos:
    """Ponto único para mensagens. `obter_cores` acompanha a troca de tema."""

    def __init__(self, janela, obter_cores, recursos, preparar_janela=lambda: None):
        self._janela, self._obter_cores, self._recursos = janela, obter_cores, recursos
        self._preparar_janela = preparar_janela

    def _exibir(self, *args, **opcoes):
        self._preparar_janela()
        return _Popup(self._janela, self._obter_cores(), self._recursos, *args, **opcoes).exibir()

    def informar(self, titulo, mensagem):
        return self._exibir(titulo, mensagem, "info")

    def erro(self, titulo, mensagem):
        return self._exibir(titulo, mensagem, "erro")

    def avisar(self, titulo, mensagem):
        return self._exibir(titulo, mensagem, "aviso")

    def confirmar(self, titulo, mensagem):
        return self._exibir(titulo, mensagem, "confirmacao")

    def perfil_aplicado(self, nome, abrira_launcher=False):
        mensagem = (tr("O launcher do Black Desert será aberto em seguida.") if abrira_launcher
                    else tr("Você já pode abrir o Black Desert."))
        return self._exibir(tr("Perfil aplicado com sucesso"), mensagem, "sucesso", perfil=nome)


class _Popup:
    def __init__(self, janela, cores, recursos, titulo, mensagem, tipo, perfil=None):
        self._janela, self._cores, self._fundo = janela, cores, cores["cartao"]
        self._resultado = False if tipo == "confirmacao" else "ok"
        self._foco_anterior = janela.focus_get()
        self._controles = []
        self._arraste = (0, 0)
        # Nasce transparente: o Windows pinta botões nativos de cinza-claro antes do Tk.
        self._dialogo = tk.Toplevel(janela, bg=self._fundo)
        self._dialogo.attributes("-alpha", 0.0)
        self._dialogo.withdraw()
        self._dialogo.title(titulo)
        self._dialogo.transient(janela)
        self._dialogo.overrideredirect(True)
        self._dialogo.resizable(False, False)
        self._dialogo.configure(highlightbackground=cores["borda"], highlightcolor=cores["borda"],
                                highlightthickness=1)
        self._conteudo = tk.Frame(self._dialogo, bg=self._fundo, padx=24, pady=22)
        self._conteudo.pack(fill="both", expand=True)
        self._montar_cabecalho(titulo, tipo)
        if perfil is not None:
            self._montar_perfil(recursos, perfil)
        self._montar_mensagem(mensagem)
        self._foco = self._montar_botoes(tipo)
        self._vincular_teclas(self._dialogo)
        self._dialogo.protocol("WM_DELETE_WINDOW", self._fechar)

    def exibir(self):
        dialogo = self._dialogo
        dialogo.update_idletasks()
        if arredondar_janela(dialogo, self._cores["borda"]):
            dialogo.configure(highlightthickness=0)
            dialogo.update_idletasks()
        self._centralizar()
        dialogo.deiconify()
        dialogo.wait_visibility()
        dialogo.update_idletasks()
        dialogo.attributes("-alpha", 1.0)
        dialogo.lift()
        dialogo.grab_set()
        self._foco.focus_set()
        self._janela.wait_window(dialogo)
        anterior = self._foco_anterior
        (anterior if anterior is not None and anterior.winfo_exists() else self._janela).focus_set()
        return self._resultado

    def _fechar(self, valor=None):
        if valor is not None:
            self._resultado = valor
        self._dialogo.grab_release()
        self._dialogo.destroy()

    def _centralizar(self):
        janela, dialogo = self._janela, self._dialogo
        largura, altura = dialogo.winfo_reqwidth(), dialogo.winfo_reqheight()
        x = janela.winfo_rootx() + (janela.winfo_width() - largura) // 2
        y = janela.winfo_rooty() + (janela.winfo_height() - altura) // 2
        x = max(0, min(x, janela.winfo_screenwidth() - largura))
        y = max(0, min(y, janela.winfo_screenheight() - altura - 40))
        dialogo.geometry(f"+{x}+{y}")

    def _montar_cabecalho(self, titulo, tipo):
        simbolo, tom = _SIMBOLOS[tipo]
        cor, fundo = self._cores[tom], self._fundo
        cabecalho = tk.Frame(self._conteudo, bg=fundo)
        cabecalho.pack(fill="x", pady=(0, 14))
        selo = retangulo_ppm(32, 32, 16, fundo, cor, fundo, 2)
        desenhado = simbolo in SIMBOLOS
        if desenhado:
            selo = com_simbolo(selo, 32, simbolo, 14, 9, 9, cor)
        self._selo = tk.PhotoImage(master=self._dialogo, data=selo, format="ppm")
        marcador = tk.Label(cabecalho, text="" if desenhado else simbolo, image=self._selo, compound="center",
                            font=(FONTE, 12, "bold"), bg=fundo, fg=cor, bd=0)
        marcador.pack(side="left", padx=(0, 12))
        legenda = tk.Label(cabecalho, text=titulo, font=(FONTE_FORTE, 13), bg=fundo,
                           fg=self._cores["texto"], wraplength=350, justify="left")
        legenda.pack(side="left")
        for widget in (self._conteudo, cabecalho, marcador, legenda):
            widget.bind("<ButtonPress-1>", self._iniciar_arraste)
            widget.bind("<B1-Motion>", self._arrastar)

    def _iniciar_arraste(self, evento):
        self._arraste = (evento.x_root - self._dialogo.winfo_rootx(),
                         evento.y_root - self._dialogo.winfo_rooty())

    def _arrastar(self, evento):
        x, y = evento.x_root - self._arraste[0], evento.y_root - self._arraste[1]
        self._dialogo.geometry(f"+{max(0, x)}+{max(0, y)}")

    def _montar_perfil(self, recursos, perfil):
        realce = self._cores["realce"]
        linha = tk.Frame(self._conteudo, bg=realce, padx=12, pady=8)
        linha.pack(fill="x", pady=(0, 14))
        recursos.icone_perfil(linha, perfil, self._cores).pack(side="left")
        tk.Label(linha, text=nome_exibicao(perfil), font=(FONTE_FORTE, 11), fg=self._cores["texto"],
                 bg=realce).pack(side="left", padx=(10, 0))

    def _montar_mensagem(self, mensagem):
        """Mensagens longas ganham rolagem, sem ultrapassar a altura da tela."""
        janela, fundo = self._janela, self._fundo
        linhas = sum(max(1, len(textwrap.wrap(linha, width=48))) for linha in mensagem.split("\n"))
        altura = min(janela.winfo_screenheight(), janela.winfo_height())
        limite = max(3, min(16, (altura - 280) // 22))
        if linhas <= limite:
            largura = min(400, max(220, janela.winfo_screenwidth() - 100))
            tk.Label(self._conteudo, text=mensagem, font=(FONTE, 10), bg=fundo,
                     fg=self._cores["texto_secundario"], justify="left",
                     wraplength=largura).pack(anchor="w", pady=(0, 22))
            return
        area = tk.Frame(self._conteudo, bg=fundo)
        area.pack(fill="both", expand=True, pady=(0, 20))
        corpo = tk.Text(area, width=48, height=limite, wrap="word", font=(FONTE, 10), bg=fundo,
                        fg=self._cores["texto"], relief="flat", highlightthickness=0,
                        selectbackground=self._cores["botao_ativo"],
                        selectforeground=self._cores["texto"])
        rolagem = criar_rolagem(area, corpo.yview)
        corpo.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        corpo.pack(side="left", fill="both", expand=True)
        corpo.insert("1.0", mensagem)
        corpo.configure(state="disabled")

    def _montar_botoes(self, tipo):
        """Retorna o botão que recebe o foco inicial."""
        area = tk.Frame(self._conteudo, bg=self._fundo)
        area.pack(fill="x")

        def botao(texto, valor, estilo):
            controle = Botao(area, self._cores, estilo, self._fundo, text=texto, margem=26,
                             command=lambda: self._fechar(valor))
            controle.pack(side="right", padx=(8, 0))
            return controle

        if tipo != "confirmacao":
            return botao("OK", "ok", "primario")
        foco = botao(tr("Não"), False, "secundario")
        botao(tr("Sim"), True, "primario")
        return foco

    def _vincular_teclas(self, widget):
        if isinstance(widget, (tk.Button, tk.Text)):
            self._controles.append(widget)
        widget.bind("<Return>", self._confirmar)
        for tecla in ("<Escape>", "<Alt-F4>"):
            widget.bind(tecla, self._cancelar)
        widget.bind("<Tab>", lambda evento: self._avancar_foco(evento, 1))
        for tecla in ("<Shift-Tab>", "<ISO_Left_Tab>"):
            widget.bind(tecla, lambda evento: self._avancar_foco(evento, -1))
        for filho in widget.winfo_children():
            self._vincular_teclas(filho)

    def _confirmar(self, evento):
        (evento.widget if isinstance(evento.widget, tk.Button) else self._foco).invoke()
        return "break"

    def _cancelar(self, evento):
        self._fechar()
        return "break"

    def _avancar_foco(self, evento, direcao):
        controles = self._controles
        indice = controles.index(evento.widget) if evento.widget in controles else 0
        controles[(indice + direcao) % len(controles)].focus_set()
        return "break"
