"""Janela principal: ciclo de vida, tema e ligação entre visão e controladores."""

from dataclasses import dataclass
import os
import threading
import time
import tkinter as tk
from types import SimpleNamespace
from typing import Any, Callable

from .componentes import configurar_ttk, desenhar_cartoes
from .controlador_atualizacao import ControladorAtualizacao
from .controlador_launcher import ControladorLauncher
from .controlador_perfis import ControladorPerfis
from .dialogos import Dialogos
from .moldura import arredondar_janela
from .paletas import CLARO, ESCURO
from .recursos import Recursos
from .visao import Visao
from ..dominio.textos import definir_idioma, idioma_atual, idioma_para_windows

LARGURA, ALTURA = 520, 728
# Com mais perfis que isto, a lista usa rolagem em vez de aumentar a janela.
MAXIMO_SEM_ROLAGEM = 4


@dataclass(frozen=True)
class Dependencias:
    """Tudo que a interface recebe pronto de aplicativo.py."""
    jogo: Any
    perfis: Any
    preferencias: Any
    atualizacao: Any
    launcher: Any
    criar_janela_nativa: Callable
    windows_usa_tema_escuro: Callable
    idioma_do_windows: Callable
    abrir_nova_versao: Callable
    icone: str
    pasta_imagens: str
    pasta_app: str


class JanelaPrincipal:
    def __init__(self, dependencias):
        self._dep = dependencias
        self._preferencias = dependencias.preferencias
        definir_idioma(self._idioma_escolhido())
        self.tk = self._criar_janela()
        self.nativa = None
        self.recursos = Recursos(self.tk, dependencias.pasta_imagens)
        self.dialogos = Dialogos(self.tk, lambda: self.cores, self.recursos,
                                 self._sair_da_bandeja)
        self.perfis = ControladorPerfis(self, dependencias.jogo, dependencias.perfis,
                                        dependencias.pasta_app)
        self.atualizacao = ControladorAtualizacao(self, dependencias.atualizacao)
        self.launcher = ControladorLauncher(self, dependencias.launcher, self._preferencias)
        self._acoes = SimpleNamespace(
            minimizar=lambda: self.nativa.minimizar(), fechar=self.fechar,
            atualizar=self.atualizacao.acionar, selecionar_pasta=self.perfis.selecionar_pasta,
            aplicar=self.perfis.aplicar, mudar_tema=self.mudar_tema,
            mudar_idioma=self.mudar_idioma)
        self._definir_cores()
        self.visao = self._montar_visao("perfis")
        self.tk.bind("<Map>", self._restaurar)
        self.tk.bind("<MouseWheel>", self._rolar)

    # ------------------------------------------------- serviços aos controladores

    def agendar(self, espera, funcao, *args):
        return self.tk.after(espera, funcao, *args)

    def em_dialogo(self):
        return self.tk.grab_current() is not None

    def _sair_da_bandeja(self):
        if self.nativa is not None:
            self.nativa.sair_da_bandeja()

    def fechar(self):
        self.tk.destroy()

    def reabrir(self):
        self._dep.abrir_nova_versao()
        self.fechar()

    def perfil_aplicado(self, nome):
        abrir = self.launcher.previsto()
        self.dialogos.perfil_aplicado(nome, abrira_launcher=abrir)
        if abrir:
            self.launcher.abrir(self._fechar_se_escolhido)
        else:
            self._fechar_se_escolhido()

    def _fechar_se_escolhido(self):
        if self._preferencias.fechar_ao_aplicar and not self._dep.atualizacao.ocupado:
            self.tk.after_idle(self.fechar)

    def ajustar_altura(self):
        self.tk.after_idle(self._ajustar_altura)

    def _ajustar_altura(self):
        """Reserva espaço para os perfis do app; além deles, a lista usa rolagem."""
        self.tk.update_idletasks()
        lista = self.visao.perfis.lista
        if len(lista.cards) > MAXIMO_SEM_ROLAGEM:
            return
        tela, atual = self.tk.winfo_screenheight(), self.tk.winfo_height()
        altura = min(atual + lista.altura_faltante(), tela - 80)
        if altura > atual:
            y = max(0, min(self.tk.winfo_y(), tela - altura - 60))
            self.tk.geometry(f"{self.tk.winfo_width()}x{altura}+{self.tk.winfo_x()}+{y}")

    # ------------------------------------------------------------ tema e idioma

    def _tema_escuro(self):
        if self._preferencias.tema == "sistema":
            return self._dep.windows_usa_tema_escuro()
        return self._preferencias.tema == "escuro"

    def _definir_cores(self):
        self.escuro = self._tema_escuro()
        self.cores = ESCURO if self.escuro else CLARO
        self.tk.configure(bg=self.cores["fundo"])
        configurar_ttk(self.tk, self.cores)

    def _montar_visao(self, aba):
        visao = Visao(self.tk, self.cores, self.escuro, self.recursos, self._acoes,
                      self._preferencias, self._dep.atualizacao.versao, aba)
        visao.place(relwidth=1, relheight=1)
        visao.lower()
        return visao

    def mudar_tema(self, preferencia):
        self._preferencias.mudar("tema", preferencia)
        if self._tema_escuro() == self.escuro:
            self.visao.configuracoes.mostrar_escolhas()
            return
        # O botão clicado será destruído: aguarda o Tk concluir o clique.
        self.tk.after_idle(self._trocar_visao, "tema")

    def _idioma_escolhido(self):
        if self._preferencias.idioma == "sistema":
            return idioma_para_windows(self._dep.idioma_do_windows())
        return self._preferencias.idioma

    def mudar_idioma(self, preferencia):
        self._preferencias.mudar("idioma", preferencia)
        if self._idioma_escolhido() == idioma_atual():
            self.visao.configuracoes.mostrar_escolhas()
            return
        definir_idioma(self._idioma_escolhido())
        self.tk.after_idle(self._trocar_visao, "idioma")

    def _trocar_visao(self, escolha):
        """Monta por baixo da visão atual, que só sai quando a nova estiver pronta."""
        self._definir_cores()
        anterior = self.visao
        self.visao = self._montar_visao(anterior.aba_atual)
        self.perfis.apresentar()
        self.atualizacao.apresentar()
        self.tk.update_idletasks()
        desenhar_cartoes(self.visao)
        self.tk.update_idletasks()
        anterior.destroy()
        arredondar_janela(self.tk, self.cores["borda"])
        botoes = self.visao.configuracoes.escolhas[escolha]
        botoes[getattr(self._preferencias, escolha)].focus_set()

    # ----------------------------------------------------------- ciclo de vida

    def _criar_janela(self):
        janela = tk.Tk()
        # O Windows pinta os botões nativos de cinza-claro antes de o Tk desenhá-los. A janela
        # fica transparente até a primeira pintura terminar; veja _revelar.
        janela.attributes("-alpha", 0.0)
        janela.title("BDO Mode Manager")  # Usado para achar a janela já aberta.
        if os.path.isfile(self._dep.icone):
            janela.iconbitmap(default=self._dep.icone)
        tela_x, tela_y = janela.winfo_screenwidth(), janela.winfo_screenheight()
        altura = min(ALTURA, tela_y - 80)
        janela.geometry(f"{LARGURA}x{altura}+{(tela_x - LARGURA) // 2}+{(tela_y - altura) // 2}")
        janela.resizable(True, True)
        janela.minsize(LARGURA, altura)
        janela.overrideredirect(True)
        return janela

    def executar(self):
        self.tk.after(0, self._mostrar)
        self.tk.after(1500, lambda: self.atualizacao.verificar_ao_abrir(
            self._preferencias.verificar_atualizacoes))
        self.tk.mainloop()

    def _mostrar(self):
        self.tk.update_idletasks()
        self.nativa = self._dep.criar_janela_nativa(self.tk.winfo_id())
        self.nativa.configurar()
        arredondar_janela(self.tk, self.cores["borda"])
        # O Windows registra o estilo na próxima exibição da janela.
        self.tk.withdraw()
        self.tk.after(10, self._concluir_abertura)

    def _concluir_abertura(self):
        self.tk.deiconify()
        # Uma unidade de rede indisponível pode travar a validação da pasta salva:
        # nesse caso a janela aparece mesmo assim, sem depender da thread do Tk.
        garantia = threading.Timer(1.5, self.nativa.tornar_opaca)
        garantia.daemon = True
        garantia.start()
        # A janela já existe quando a validação da pasta começa.
        self.tk.after(20, self.perfis.iniciar)
        self.tk.after(40, self._revelar)

    def _revelar(self):
        """Exibe a janela já pintada, depois de processar os desenhos pendentes."""
        # Só eventos de janela e desenhos: update() também executaria outros temporizadores.
        sem_espera, eventos_janela, ociosos = 2, 4, 32
        limite = time.monotonic() + 0.5
        try:
            while (time.monotonic() < limite
                   and self.tk.tk.dooneevent(sem_espera | eventos_janela | ociosos)):
                pass
            self.tk.attributes("-alpha", 1.0)
        except tk.TclError:
            pass  # O aplicativo foi fechado durante a abertura.

    def _restaurar(self, evento):
        try:
            if evento.widget is self.tk and self.nativa and self.tk.state() == "normal":
                self.tk.after_idle(self.nativa.configurar)
        except tk.TclError:
            pass

    def _rolar(self, evento):
        if self.visao.aba_atual == "perfis":
            self.visao.perfis.lista.rolar(int(-evento.delta / 120))
