"""Servidor do Discord onde os usuários enviam feedback."""

import os

# Fica gravado nas versões instaladas: apagar este convite quebra o botão em todas elas.
CONVITE_DISCORD = "https://discord.gg/v543T28Vpy"


def abrir_discord():
    """Abre no navegador padrão, que oferece o aplicativo do Discord se ele existir."""
    os.startfile(CONVITE_DISCORD)
