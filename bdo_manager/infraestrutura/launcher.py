"""Abertura do launcher do Black Desert."""

import os

from ..dominio.jogo import LAUNCHER

_CANCELADO = 1223  # ERROR_CANCELLED: o usuário recusou a autorização do Windows.


def launcher_existe(pasta):
    """Algumas instalações podem não ter o launcher na pasta do jogo."""
    return bool(pasta) and os.path.isfile(os.path.join(pasta, LAUNCHER))


def abrir_launcher(pasta):
    """O launcher pede administrador, e esta chamada só retorna depois da resposta do usuário."""
    try:
        os.startfile(os.path.join(pasta, LAUNCHER), cwd=pasta)
    except OSError as erro:
        if erro.winerror != _CANCELADO:
            raise
