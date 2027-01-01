"""Erros que atravessam as camadas."""


class ErroParaUsuario(Exception):
    """Falha esperada, já com o título e o texto que a interface deve mostrar."""

    def __init__(self, titulo, mensagem, aviso=False):
        super().__init__(mensagem)
        self.titulo, self.mensagem, self.aviso = titulo, mensagem, aviso


class ErroAtualizacao(RuntimeError):
    """Falha ao consultar, baixar ou aplicar uma atualização."""


class PrecisaInstalador(ErroAtualizacao):
    """A atualização rápida não se aplica; o instalador completo continua disponível."""
