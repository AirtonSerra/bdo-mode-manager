"""Etapas da atualização do app: consulta, atualização rápida, download e instalação."""

from ..dominio.erros import ErroAtualizacao, PrecisaInstalador
from ..dominio.textos import tr

CONSULTA, DOWNLOAD, RAPIDA, INSTALACAO = "consulta", "download", "rapida", "instalacao"
# Eventos publicados por executar().
PROGRESSO, APLICANDO, CONCLUIDO, INSTALADOR, ERRO = (
    "progresso", "aplicando", "concluido", "instalador", "erro")
VERSAO_INDISPONIVEL = "indisponível"


class ServicoAtualizacao:
    """Estado da atualização. `pasta_app` é None quando o app roda pelo código-fonte."""

    def __init__(self, versao, releases, rapida, pasta_dados, pasta_app=None):
        self.versao = versao
        self._releases, self._rapida = releases, rapida
        self._pasta_dados, self._pasta_app = pasta_dados, pasta_app
        self.ocupado = False
        self.release = None
        self.download = None
        self.rapida = False
        self._etapas = {CONSULTA: self._consultar, DOWNLOAD: self._baixar,
                        RAPIDA: self._atualizar_rapido, INSTALACAO: self._abrir_instalador}

    @property
    def versao_conhecida(self):
        return self.versao != VERSAO_INDISPONIVEL

    def proxima_etapa(self):
        if self.download is not None:
            return INSTALACAO
        if self.release is not None:
            return RAPIDA if self.rapida else DOWNLOAD
        return CONSULTA

    def executar(self, etapa, publicar):
        """Roda em segundo plano: faz I/O e publica (evento, valor), sem mudar o estado."""
        try:
            publicar(CONCLUIDO, self._etapas[etapa](publicar))
        except PrecisaInstalador as erro:
            publicar(INSTALADOR, tr(str(erro)))
        except Exception as erro:
            publicar(ERRO, tr(str(erro)) if isinstance(erro, ErroAtualizacao) else tr(
                "Não foi possível concluir a atualização. Verifique a conexão e tente novamente."))

    def _consultar(self, publicar):
        # Antes de qualquer download: remove instaladores de atualizações anteriores.
        self._releases.clean_downloads(self._pasta_dados)
        return self._releases.check_update(self.versao)

    def _baixar(self, publicar):
        return self._releases.download_update(
            self.release, self._pasta_dados, progress=lambda valor: publicar(PROGRESSO, valor))

    def _atualizar_rapido(self, publicar):
        arquivos = self._rapida.download_changes(
            self.release.version, self._pasta_app, self._pasta_dados,
            progress=lambda valor: publicar(PROGRESSO, valor))
        publicar(APLICANDO, None)
        return self._rapida.apply_staged(arquivos)

    def _abrir_instalador(self, publicar):
        return self._releases.launch_installer(self.download, self._pasta_app)

    def registrar(self, etapa, evento, valor):
        """Atualiza o estado com o evento final de uma etapa, na thread da interface."""
        self.ocupado = False
        if evento == INSTALADOR:
            self.rapida = False
        elif evento == ERRO:
            if etapa == INSTALACAO:
                # O arquivo pode ter sido removido ou modificado: a nova tentativa baixa de novo.
                self.download = None
        elif etapa == CONSULTA:
            self.release = valor
            # Só o app instalado pode trocar os próprios arquivos.
            self.rapida = bool(valor and valor.hot_update and self._pasta_app)
        elif etapa == DOWNLOAD:
            self.download = valor
