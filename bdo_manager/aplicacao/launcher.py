"""Abrir o jogo depois de aplicar um perfil, pelo launcher ou por um arquivo do usuário."""

from ..dominio.jogo import jogo_em_execucao, launcher_em_execucao

PRONTO, LAUNCHER_ABERTO, INDISPONIVEL = "pronto", "launcher_aberto", "indisponivel"
ARQUIVO_AUSENTE = "arquivo_ausente"


class ServicoLauncher:
    """`arquivo` é o arquivo de inicialização do usuário; vazio significa usar o launcher.

    `sistema` oferece launcher_existe, abrir_launcher, arquivo_existe, arquivo_aceito e executar_arquivo.
    """

    def __init__(self, jogo, listar_processos, sistema):
        self._jogo, self._listar_processos, self._sistema = jogo, listar_processos, sistema

    def aceita(self, arquivo):
        return self._sistema.arquivo_aceito(arquivo)

    def situacao(self, arquivo=""):
        """Só abre com o jogo e o launcher fechados; na dúvida, não abre."""
        if arquivo:
            if not self._sistema.arquivo_existe(arquivo):
                return ARQUIVO_AUSENTE
        elif not self._sistema.launcher_existe(self._jogo.pasta):
            return INDISPONIVEL
        try:
            processos = self._listar_processos()
        except OSError:
            return INDISPONIVEL
        if jogo_em_execucao(processos):
            return INDISPONIVEL
        return LAUNCHER_ABERTO if launcher_em_execucao(processos) else PRONTO

    def abrir(self, arquivo=""):
        """Pode esperar a autorização do Windows: execute fora da thread da interface."""
        if self.situacao(arquivo) != PRONTO:
            return
        if arquivo:
            self._sistema.executar_arquivo(arquivo)
        else:
            self._sistema.abrir_launcher(self._jogo.pasta)
