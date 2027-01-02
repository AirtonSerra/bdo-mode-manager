"""Ponto de entrada e de composição: o único módulo que conhece todas as camadas."""

import os
import subprocess
import sys

from .aplicacao.atualizacao import VERSAO_INDISPONIVEL, ServicoAtualizacao
from .aplicacao.jogo import ServicoJogo
from .aplicacao.launcher import ServicoLauncher
from .aplicacao.perfis import ServicoPerfis
from .aplicacao.preferencias import ServicoPreferencias
from .dominio.erros import ErroAtualizacao
from .infraestrutura import atualizacao_rapida, caminhos, comunidade, launcher, releases
from .infraestrutura.atalho_janela import identificar_processo
from .infraestrutura.busca_jogo import pasta_valida, procurar_jogo
from .infraestrutura.componentes_jogo import cleanup_for_uninstall
from .infraestrutura.configuracao import RepositorioConfiguracao
from .infraestrutura.idioma_windows import idioma_do_windows
from .infraestrutura.instancia_unica import (adquirir_instancia_unica, ativar_janela_existente,
                                             liberar_instancia_unica)
from .infraestrutura.janela_nativa import JanelaNativa
from .infraestrutura.perfis_disco import CatalogoPerfis, InstalacaoJogo
from .infraestrutura.processos import listar_processos
from .infraestrutura.tema_windows import windows_usa_tema_escuro
from .interface.janela import Dependencias, JanelaPrincipal

OPCAO_LIMPEZA = "--uninstall-cleanup"


def ler_versao():
    try:
        with open(os.path.join(caminhos.PASTA_APP, "VERSION"), encoding="utf-8-sig") as arquivo:
            versao = arquivo.read().strip()
        releases.version_tuple(versao)
        return versao
    except (OSError, ErroAtualizacao):
        return VERSAO_INDISPONIVEL


class InstanciaUnica:
    """Mutex do app, liberado uma única vez: ao sair ou antes de abrir a versão nova."""

    def __init__(self):
        self._handle = adquirir_instancia_unica()

    @property
    def adquirida(self):
        return self._handle is not None

    def liberar(self):
        handle, self._handle = self._handle, None
        if handle is not None:
            liberar_instancia_unica(handle)


def abrir_nova_versao(instancia):
    """Abre o EXE atualizado, sem privilégios de administrador."""
    instancia.liberar()
    # Sem esta variável, o executável novo herdaria o ambiente interno do PyInstaller.
    subprocess.Popen([sys.executable], cwd=caminhos.PASTA_APP,
                     env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))


def montar_janela(instancia):
    configuracao = RepositorioConfiguracao(caminhos.PASTA_DADOS, caminhos.PASTA_APP)
    jogo = ServicoJogo(configuracao, pasta_valida, procurar_jogo)
    catalogo = CatalogoPerfis(caminhos.PASTA_MODOS, caminhos.PASTA_DLLS)
    preferencias = ServicoPreferencias(configuracao)
    return JanelaPrincipal(Dependencias(
        jogo=jogo,
        perfis=ServicoPerfis(jogo, catalogo, InstalacaoJogo(catalogo, caminhos.PASTA_DLLS),
                             listar_processos),
        preferencias=preferencias,
        atualizacao=ServicoAtualizacao(
            ler_versao(), releases, atualizacao_rapida, caminhos.PASTA_DADOS,
            caminhos.PASTA_APP if caminhos.EMPACOTADO else None),
        launcher=ServicoLauncher(jogo, listar_processos, launcher),
        criar_janela_nativa=lambda id_tk: JanelaNativa(
            id_tk, caminhos.ICONE, caminhos.comando_para_reabrir(),
            lambda: preferencias.minimizar_para_bandeja),
        windows_usa_tema_escuro=windows_usa_tema_escuro,
        idioma_do_windows=idioma_do_windows,
        abrir_nova_versao=lambda: abrir_nova_versao(instancia),
        abrir_discord=comunidade.abrir_discord, convite_discord=comunidade.CONVITE_DISCORD,
        icone=caminhos.ICONE, pasta_imagens=caminhos.PASTA_IMAGENS, pasta_app=caminhos.PASTA_APP))


def main(argumentos):
    """Retorna o código de saída. O instalador depende dos códigos de --uninstall-cleanup."""
    if atualizacao_rapida.APPLY_OPTION in argumentos:
        # Processo elevado da atualização rápida: roda enquanto o app original mantém o mutex.
        return atualizacao_rapida.apply_from_installed_app(argumentos)
    instancia = InstanciaUnica()
    if not instancia.adquirida:
        if OPCAO_LIMPEZA in argumentos:
            return 3
        ativar_janela_existente()
        return 0
    try:
        if OPCAO_LIMPEZA in argumentos:
            return cleanup_for_uninstall()
        identificar_processo()
        montar_janela(instancia).executar()
        return 0
    finally:
        instancia.liberar()
