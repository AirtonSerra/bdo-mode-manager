"""Perfis e DLLs que acompanham o app, e os componentes instalados no jogo."""

import os

from .componentes_jogo import apply_profile, remove_dxvk
from ..dominio.perfis import ARQUIVO_PERFIL, interpretar_configuracao, nome_exibicao
from ..dominio.textos import tr


def ler_configuracao(caminho):
    try:
        with open(caminho, "r", encoding="utf-8-sig") as arquivo:
            return interpretar_configuracao(arquivo)
    except (OSError, UnicodeError):
        return None


class CatalogoPerfis:
    """Cada subpasta de game_modes é um perfil."""

    def __init__(self, pasta_modos, pasta_dlls):
        self._modos, self._dlls = pasta_modos, pasta_dlls

    def nomes(self):
        try:
            return [nome for nome in os.listdir(self._modos)
                    if os.path.isdir(os.path.join(self._modos, nome))]
        except OSError:
            return []

    def configuracao(self, nome):
        return ler_configuracao(os.path.join(self._modos, nome, ARQUIVO_PERFIL))

    def dlls(self):
        try:
            return [nome for nome in os.listdir(self._dlls) if nome.lower().endswith(".dll")
                    and os.path.isfile(os.path.join(self._dlls, nome))]
        except OSError:
            return []

    def arquivo(self, nome):
        """Caminho do dxvk.conf, depois de conferir que o app tem tudo para aplicá-lo."""
        pasta = os.path.join(self._modos, nome)
        if not os.path.isdir(pasta):
            raise FileNotFoundError(tr("A pasta do perfil '{nome}' não foi encontrada.",
                                       nome=nome_exibicao(nome)))
        arquivo = os.path.join(pasta, ARQUIVO_PERFIL)
        if not os.path.isfile(arquivo):
            raise FileNotFoundError(tr(
                "O perfil '{nome}' não possui o arquivo '{arquivo}'.\n\nArquivo esperado:\n{caminho}",
                nome=nome_exibicao(nome), arquivo=ARQUIVO_PERFIL, caminho=arquivo))
        if not os.path.isdir(self._dlls):
            raise FileNotFoundError(tr(
                "A pasta bin64 do programa não foi encontrada.\n\nPasta esperada:\n{caminho}",
                caminho=self._dlls))
        if not self.dlls():
            raise FileNotFoundError(tr(
                "A pasta bin64 do programa não possui nenhuma DLL.\n\nPasta verificada:\n{caminho}",
                caminho=self._dlls))
        return arquivo


class InstalacaoJogo:
    """O que há na bin64 do jogo."""

    def __init__(self, catalogo, pasta_dlls):
        self._catalogo, self._dlls = catalogo, pasta_dlls

    @staticmethod
    def _bin64(pasta):
        return os.path.join(pasta, "bin64")

    def tem_configuracao(self, pasta):
        return os.path.lexists(os.path.join(self._bin64(pasta), ARQUIVO_PERFIL))

    def configuracao(self, pasta):
        return ler_configuracao(os.path.join(self._bin64(pasta), ARQUIVO_PERFIL))

    def tem_componentes(self, pasta):
        return any(os.path.lexists(os.path.join(self._bin64(pasta), nome))
                   for nome in self._catalogo.dlls())

    def aplicar(self, pasta, arquivo):
        apply_profile(self._bin64(pasta), arquivo, self._dlls)

    def remover(self, pasta):
        remove_dxvk(self._bin64(pasta))
