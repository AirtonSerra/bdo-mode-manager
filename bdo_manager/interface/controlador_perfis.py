"""Liga a aba Perfis aos casos de uso de jogo e de perfis."""

import os
import queue
import threading
import time
from tkinter import filedialog

from ..dominio.erros import ErroParaUsuario
from ..dominio.textos import tr

# A busca se limita a 10 s; um disco indisponível ainda pode bloquear uma chamada de I/O.
TEMPO_LIMITE_BUSCA = 12


class ControladorPerfis:
    """`app` oferece visao, dialogos, agendar, ajustar_altura e perfil_aplicado."""

    def __init__(self, app, jogo, perfis, pasta_inicial):
        self._app, self._jogo, self._perfis = app, jogo, perfis
        self._pasta_inicial = pasta_inicial
        self._aviso_busca = None

    # ------------------------------------------------------------ apresentação

    def apresentar(self):
        """Repõe todo o estado na visão atual; também serve após a troca de tema."""
        pagina = self._app.visao.perfis
        if self._jogo.buscando:
            pagina.mostrar_jogo(tr("Localizando a instalação do Black Desert…"),
                                "texto_secundario", buscando=True)
        elif self._jogo.encontrado:
            pagina.mostrar_jogo(tr("Black Desert encontrado"), "sucesso", self._jogo.pasta)
        else:
            pagina.mostrar_jogo(tr(self._aviso_busca or "Black Desert não encontrado"), "erro")
        self.apresentar_perfis()

    def apresentar_perfis(self):
        visao = self._app.visao
        ativo, situacao = self._perfis.detectar()
        # Com um perfil ativo, o destaque do card já informa a situação.
        visao.perfis.mostrar_situacao(tr("Aguardando a localização do jogo…") if self._jogo.buscando
                                      else "" if ativo else situacao)
        habilitado = bool(self._jogo.pasta) and not self._jogo.buscando
        if visao.perfis.lista.atualizar(self._perfis.listar(), ativo, habilitado,
                                        visao.aba_atual == "perfis"):
            self._app.ajustar_altura()

    # ------------------------------------------------------------ pasta do jogo

    def iniciar(self):
        """Validar somente o caminho salvo não exige uma nova varredura dos discos."""
        pasta = self._jogo.pasta_salva()
        if pasta:
            self.concluir_busca(pasta)
        else:
            self.buscar()

    def buscar(self):
        self._jogo.buscando = True
        self.apresentar()
        resultados = queue.Queue()
        threading.Thread(target=self.executar_busca, args=(resultados,), daemon=True).start()
        self.acompanhar_busca(resultados, time.monotonic() + TEMPO_LIMITE_BUSCA)

    def executar_busca(self, resultados):
        """Somente I/O, em segundo plano: widgets são atualizados pela thread do Tk."""
        try:
            resultados.put((self._jogo.localizar(), False))
        except Exception:
            resultados.put(("", True))

    def acompanhar_busca(self, resultados, limite):
        try:
            pasta, falhou = resultados.get_nowait()
        except queue.Empty:
            if time.monotonic() >= limite:
                self.concluir_busca("", True)
            else:
                self._app.agendar(100, self.acompanhar_busca, resultados, limite)
            return
        self.concluir_busca(pasta, falhou)

    def concluir_busca(self, pasta, falhou=False):
        self._jogo.definir(pasta)
        self._aviso_busca = (
            "Não foi possível concluir a busca. Selecione a pasta do jogo." if falhou
            else "BDO não encontrado. Clique em Alterar pasta para selecionar.")
        self.apresentar()

    def selecionar_pasta(self):
        atual = self._jogo.pasta
        pasta = filedialog.askdirectory(
            title=tr("Selecione a pasta do Black Desert"),
            initialdir=atual if atual and os.path.isdir(atual) else self._pasta_inicial)
        if not pasta:
            return
        pasta = os.path.normpath(pasta)
        if not self._jogo.pasta_valida(pasta):
            self._app.dialogos.erro(
                tr("BDO Mode Manager - Caminho inválido"),
                tr("A pasta selecionada não é uma instalação válida do Black Desert.\n\n"
                   "A pasta precisa conter:\n\nbin64\n\nPasta selecionada:\n{pasta}", pasta=pasta))
            return
        self._jogo.definir(pasta)
        self.apresentar()

    # ------------------------------------------------------------------- perfis

    def aplicar(self, nome):
        try:
            self._perfis.aplicar(nome)
        except ErroParaUsuario as erro:
            mostrar = self._app.dialogos.avisar if erro.aviso else self._app.dialogos.erro
            mostrar(erro.titulo, erro.mensagem)
        else:
            self._app.perfil_aplicado(nome)
        finally:
            self.apresentar_perfis()
