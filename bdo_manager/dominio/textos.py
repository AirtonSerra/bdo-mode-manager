"""Idiomas do app. Os textos ficam em português no código; cada tradução é um catálogo.

Use tr("Texto com {valor}", valor=...) no momento de exibir, nunca em constantes de módulo:
assim a troca de idioma alcança todos os textos.
"""

from typing import Dict, NamedTuple

from .textos_en import EN
from .textos_es import ES


class Idioma(NamedTuple):
    codigo: str
    nome: str  # No próprio idioma, para ser reconhecido por quem o procura.
    windows: int  # Identificador primário (LANGID) do idioma no Windows.
    textos: Dict[str, str]


# Para incluir um idioma, siga "Novo idioma" em CLAUDE.md.
IDIOMAS = {idioma.codigo: idioma for idioma in (
    Idioma("pt", "Português", 0x16, {}),
    Idioma("en", "English", 0x09, EN),
    Idioma("es", "Español", 0x0A, ES),
)}
_PADRAO = "en"  # Para Windows em um idioma sem tradução.
_atual = IDIOMAS["pt"]


def definir_idioma(codigo):
    global _atual
    _atual = IDIOMAS[codigo]


def idioma_atual():
    return _atual.codigo


def idioma_para_windows(identificador):
    return next((idioma.codigo for idioma in IDIOMAS.values()
                 if idioma.windows == identificador), _PADRAO)


def tr(texto, **valores):
    """Traduz para o idioma atual; sem tradução, mantém o português."""
    texto = _atual.textos.get(texto, texto)
    return texto.format(**valores) if valores else texto
