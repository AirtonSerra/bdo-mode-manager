"""Abertura do launcher do Black Desert."""

import os

from ..dominio.jogo import LAUNCHER

_ID_STEAM = "582660"  # Black Desert na loja Steam.
_CANCELADO = 1223  # ERROR_CANCELLED: o usuário recusou a autorização do Windows.


def launcher_existe(pasta):
    """Algumas instalações podem não ter o launcher na pasta do jogo."""
    return bool(pasta) and os.path.isfile(os.path.join(pasta, LAUNCHER))


def _instalado_pela_steam(pasta):
    comum, _ = os.path.split(os.path.normpath(pasta))
    biblioteca, nome = os.path.split(comum)
    return (nome.casefold() == "common"
            and os.path.isfile(os.path.join(biblioteca, f"appmanifest_{_ID_STEAM}.acf")))


def abrir_launcher(pasta):
    """O launcher pede administrador, e esta chamada só retorna depois da resposta do usuário."""
    if _instalado_pela_steam(pasta):
        # O executável é o mesmo da outra edição: só a Steam informa a ele a conta Steam.
        os.startfile(f"steam://rungameid/{_ID_STEAM}")
        return
    try:
        os.startfile(os.path.join(pasta, LAUNCHER), cwd=pasta)
    except OSError as erro:
        if erro.winerror != _CANCELADO:
            raise
