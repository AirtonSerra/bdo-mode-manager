"""Abertura do launcher do Black Desert ou do arquivo de inicialização do usuário."""

import os

from ..dominio.jogo import EXTENSOES_INICIALIZACAO, LAUNCHER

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
    executar_arquivo(os.path.join(pasta, LAUNCHER))


def arquivo_existe(caminho):
    return os.path.isfile(caminho)


def arquivo_aceito(caminho):
    """Recusa também os programas do Windows: são o destino de atalhos como `cmd /c start ...`."""
    windows = os.path.normcase(os.environ.get("SystemRoot", r"C:\Windows")) + os.sep
    return (caminho.lower().endswith(EXTENSOES_INICIALIZACAO)
            and not os.path.normcase(caminho).startswith(windows))


def executar_arquivo(caminho):
    """Abre como no Explorador, a partir da pasta do arquivo; .bat e .cmd, como administrador.

    O launcher exige administrador: iniciado por um .bat comum, ele abre, mas o Windows
    ignora os núcleos escolhidos em `start /affinity`.
    """
    operacao = "runas" if caminho.lower().endswith((".bat", ".cmd")) else "open"
    try:
        os.startfile(caminho, operacao, cwd=os.path.dirname(caminho))
    except OSError as erro:
        if erro.winerror != _CANCELADO:
            raise
