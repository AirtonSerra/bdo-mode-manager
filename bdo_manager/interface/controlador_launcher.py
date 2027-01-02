"""Abre o jogo depois de um perfil aplicado, do modo que o usuário escolher."""

import os
import queue
import threading
from tkinter import filedialog

from ..aplicacao.launcher import ARQUIVO_AUSENTE, INDISPONIVEL, LAUNCHER_ABERTO, PRONTO
from ..dominio.jogo import EXTENSOES_INICIALIZACAO
from ..dominio.textos import tr


class ControladorLauncher:
    """`app` oferece dialogos, agendar, em_dialogo e visao."""

    def __init__(self, app, servico, preferencias):
        self._app, self._servico, self._preferencias = app, servico, preferencias

    def _arquivo(self):
        usar = self._preferencias.abrir_jogo == "arquivo"
        return self._preferencias.arquivo_inicializacao if usar else ""

    def prever(self):
        """(situação do serviço, o que dizer ao usuário na mensagem de sucesso)."""
        arquivo, situacao = self._arquivo(), INDISPONIVEL
        if self._preferencias.abrir_jogo != "nao":
            situacao = self._servico.situacao(arquivo)
        if situacao == PRONTO:
            return situacao, tr("O Black Desert será aberto depois que você clicar em OK.")
        if situacao == LAUNCHER_ABERTO:
            return situacao, tr("O launcher do Black Desert já está aberto.")
        if situacao == ARQUIVO_AUSENTE:
            return situacao, tr("O jogo não será aberto, porque este arquivo não foi encontrado:\n\n"
                                "{arquivo}\n\nEscolha outro em Configurações.", arquivo=arquivo)
        return situacao, tr("Você já pode abrir o Black Desert.")

    def escolher(self, modo):
        """Escolha feita na aba Configurações; `arquivo` pede o arquivo a cada clique."""
        if modo == "arquivo":
            arquivo = self._pedir_arquivo()
            if not arquivo:
                return
            self._preferencias.mudar("arquivo_inicializacao", arquivo)
        self._preferencias.mudar("abrir_jogo", modo)
        self._app.visao.configuracoes.mostrar_escolhas()

    def _pedir_arquivo(self):
        atual = os.path.dirname(self._preferencias.arquivo_inicializacao)
        caminho = filedialog.askopenfilename(
            title=tr("Escolha o arquivo que inicia o Black Desert"),
            initialdir=atual if os.path.isdir(atual) else None,
            filetypes=[(tr("Arquivos de inicialização"), " ".join("*" + e for e in EXTENSOES_INICIALIZACAO))])
        if not caminho:
            return ""
        caminho = os.path.normpath(caminho)
        if not self._servico.aceita(caminho):
            self._app.dialogos.erro(
                tr("Arquivo não aceito"),
                tr("Escolha o arquivo .bat, .cmd, .vbs ou .exe que você usa para iniciar o jogo.\n\n"
                   "Atalhos não funcionam aqui. Se você usa um atalho com parâmetros, copie o "
                   "comando dele para um arquivo .bat."))
            return ""
        return caminho

    def abrir(self, ao_concluir):
        resultados = queue.Queue()
        threading.Thread(target=self.executar, args=(resultados, self._arquivo()), daemon=True).start()
        self.acompanhar(resultados, ao_concluir)

    def executar(self, resultados, arquivo=""):
        try:
            self._servico.abrir(arquivo)
        except Exception:
            resultados.put(False)
        else:
            resultados.put(True)

    def acompanhar(self, resultados, ao_concluir):
        # Não abre outro modal nem fecha o app durante uma mensagem.
        if self._app.em_dialogo() or resultados.empty():
            self._app.agendar(100, self.acompanhar, resultados, ao_concluir)
        elif resultados.get_nowait():
            ao_concluir()
        else:
            self._app.dialogos.erro(tr("Black Desert não aberto"), self._motivo())

    def _motivo(self):
        arquivo = self._arquivo()
        if arquivo:
            return tr("O perfil foi aplicado, mas não foi possível executar:\n\n{arquivo}\n\n"
                      "Confira se o arquivo ainda existe ou escolha outro em Configurações.",
                      arquivo=arquivo)
        return tr("O perfil foi aplicado, mas não foi possível abrir o launcher do Black Desert.\n\n"
                  "Abra o jogo como você costuma fazer.")
