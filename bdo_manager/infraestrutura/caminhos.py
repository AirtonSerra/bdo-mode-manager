"""Onde ficam os arquivos do app e os dados do usuário."""

import os
from pathlib import Path
import sys

EMPACOTADO = bool(getattr(sys, "frozen", False))
# No EXE, os recursos ficam ao lado do executável; no código-fonte, na raiz do repositório.
PASTA_APP = str(Path(sys.executable).parent if EMPACOTADO else Path(__file__).resolve().parents[2])
PASTA_MODOS = os.path.join(PASTA_APP, "game_modes")
PASTA_DLLS = os.path.join(PASTA_APP, "bin64")
PASTA_IMAGENS = os.path.join(PASTA_APP, "assets")
ICONE = os.path.join(PASTA_IMAGENS, "bdo-mode-manager-spirit-outline.ico")
# Separados dos arquivos instalados e preservados nas atualizações.
PASTA_DADOS = os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local"),
    "BDOModeManager")


def comando_para_reabrir():
    if EMPACOTADO:
        return [sys.executable]
    return [os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "wscript.exe"),
            os.path.join(PASTA_APP, "launch.vbs")]
