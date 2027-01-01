"""Listar, reconhecer e aplicar perfis."""

from ..dominio.erros import ErroParaUsuario
from ..dominio.jogo import jogo_em_execucao
from ..dominio.perfis import (ORIGINAL, Deteccao, eh_original, identificar_perfil, nome_exibicao,
                              ordenar_perfis)
from ..dominio.textos import tr


class ServicoPerfis:
    def __init__(self, jogo, catalogo, instalacao, listar_processos):
        self._jogo, self._catalogo, self._instalacao = jogo, catalogo, instalacao
        self._listar_processos = listar_processos

    def listar(self):
        return [ORIGINAL] + [nome for nome in ordenar_perfis(self._catalogo.nomes())
                             if not eh_original(nome)]

    def detectar(self):
        if not self._jogo.encontrado:
            return Deteccao(None, tr("Jogo não selecionado"))
        pasta = self._jogo.pasta
        if not self._instalacao.tem_configuracao(pasta):
            if self._instalacao.tem_componentes(pasta):
                return Deteccao(None, tr("Sem configuração instalada"))
            return Deteccao(ORIGINAL, tr("Reconhecido"))
        perfis = {nome: self._catalogo.configuracao(nome)
                  for nome in ordenar_perfis(self._catalogo.nomes())}
        return identificar_perfil(self._instalacao.configuracao(pasta), perfis)

    def aplicar(self, nome):
        """Altera os arquivos do jogo. Toda falha chega como ErroParaUsuario."""
        try:
            self._exigir_pasta()
            # Original significa ausência de DXVK: remove em vez de copiar arquivos.
            origem = None if eh_original(nome) else self._catalogo.arquivo(nome)
            self._exigir_jogo_fechado()
            if origem is None:
                self._instalacao.remover(self._jogo.pasta)
            else:
                self._instalacao.aplicar(self._jogo.pasta, origem)
        except ErroParaUsuario:
            raise
        except PermissionError as erro:
            raise ErroParaUsuario(
                tr("BDO Mode Manager - Erro de permissão"),
                tr("O Windows não permitiu alterar os arquivos.\n\n"
                   "Possíveis causas:\n\n"
                   "• O Black Desert está aberto.\n"
                   "• A pasta bin64 não permite gravação.\n"
                   "• Execute o programa como administrador.")) from erro
        except Exception as erro:
            raise ErroParaUsuario(
                tr("BDO Mode Manager - Erro"),
                tr("Não foi possível aplicar o perfil '{nome}'.\n\nDetalhes do erro:\n\n{erro}",
                   nome=nome_exibicao(nome), erro=erro)) from erro

    def _exigir_pasta(self):
        if not self._jogo.pasta:
            raise ValueError(tr("A pasta do Black Desert não foi definida.\n\n"
                                "Selecione a pasta do BDO antes de aplicar um perfil."))
        if not self._jogo.encontrado:
            raise ValueError(tr("A pasta do Black Desert configurada é inválida.\n\n"
                                "Ela precisa conter uma pasta chamada:\n\nbin64"))

    def _exigir_jogo_fechado(self):
        try:
            processos = self._listar_processos()
        except OSError as erro:
            raise ErroParaUsuario(
                tr("Não foi possível verificar o jogo"),
                tr("Não foi possível verificar se o Black Desert está aberto.\n\n"
                   "Nenhum arquivo foi alterado. Tente novamente antes de continuar.")) from erro
        if jogo_em_execucao(processos):
            raise ErroParaUsuario(
                tr("Black Desert está aberto"),
                tr("Feche o Black Desert antes de aplicar um perfil.\n\nNenhum arquivo foi alterado."),
                aviso=True)
