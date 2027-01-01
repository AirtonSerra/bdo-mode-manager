"""Abre o launcher do jogo depois de um perfil aplicado, se o usuário quiser."""

import queue
import threading

from ..dominio.textos import tr


class ControladorLauncher:
    """`app` oferece dialogos, agendar e em_dialogo."""

    def __init__(self, app, servico, preferencias):
        self._app, self._servico, self._preferencias = app, servico, preferencias

    def previsto(self):
        return self._preferencias.abrir_launcher and self._servico.pode_abrir()

    def abrir(self, ao_concluir):
        resultados = queue.Queue()
        threading.Thread(target=self.executar, args=(resultados,), daemon=True).start()
        self.acompanhar(resultados, ao_concluir)

    def executar(self, resultados):
        try:
            self._servico.abrir()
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
            self._app.dialogos.erro(
                tr("Launcher não aberto"),
                tr("O perfil foi aplicado, mas não foi possível abrir o launcher do Black Desert.\n\n"
                   "Abra o jogo como você costuma fazer."))
