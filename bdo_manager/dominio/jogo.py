"""Fatos sobre o Black Desert."""

PROCESSOS_JOGO = frozenset({
    "blackdesert.exe", "blackdesert.bin", "blackdesert64.exe",
    "blackdesert64.bin", "blackdesert32.exe", "blackdesert32.bin",
})

LAUNCHER = "BlackDesertLauncher.exe"
# O launcher passa o controle ao atualizador, que também é a janela com o botão de jogar.
PROCESSOS_LAUNCHER = frozenset({LAUNCHER.casefold(), "blackdesertpatcher32.pae"})

# Arquivos do usuário que podem iniciar o jogo. Atalhos (.lnk) ficam de fora: o Windows
# devolve só o destino deles, sem os parâmetros.
EXTENSOES_INICIALIZACAO = (".bat", ".cmd", ".exe", ".vbs")


def jogo_em_execucao(processos):
    return not PROCESSOS_JOGO.isdisjoint(nome.casefold() for nome in processos)


def launcher_em_execucao(processos):
    return not PROCESSOS_LAUNCHER.isdisjoint(nome.casefold() for nome in processos)
