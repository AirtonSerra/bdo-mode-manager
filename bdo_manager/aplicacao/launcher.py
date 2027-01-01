"""Abrir o launcher do jogo depois de aplicar um perfil."""

from ..dominio.jogo import jogo_em_execucao, launcher_em_execucao


class ServicoLauncher:
    def __init__(self, jogo, listar_processos, existe, abrir):
        self._jogo, self._listar_processos = jogo, listar_processos
        self._existe, self._abrir = existe, abrir

    def pode_abrir(self):
        """Só com o jogo e o launcher fechados; na dúvida, não abre."""
        if not self._existe(self._jogo.pasta):
            return False
        try:
            processos = self._listar_processos()
        except OSError:
            return False
        return not jogo_em_execucao(processos) and not launcher_em_execucao(processos)

    def abrir(self):
        """Pode esperar a autorização do Windows: execute fora da thread da interface."""
        if self.pode_abrir():
            self._abrir(self._jogo.pasta)
