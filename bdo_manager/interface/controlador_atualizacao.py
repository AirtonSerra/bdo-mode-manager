"""Liga o botão de atualização às etapas do ServicoAtualizacao."""

import queue
import threading

from ..aplicacao.atualizacao import (APLICANDO, CONSULTA, DOWNLOAD, ERRO, INSTALACAO,
                                     INSTALADOR, PROGRESSO, RAPIDA)
from ..dominio.textos import tr

_INICIO = {CONSULTA: "Verificando atualizações…", DOWNLOAD: "Baixando atualização…",
           RAPIDA: "Preparando atualização…", INSTALACAO: "Abrindo instalador…"}


class ControladorAtualizacao:
    """`app` oferece visao, dialogos, agendar, em_dialogo, fechar e reabrir."""

    def __init__(self, app, servico):
        self._app, self._servico = app, servico
        # Guardada sem traduzir, para acompanhar a troca de idioma.
        self.mensagem, self._valores = "", {}

    def apresentar(self):
        servico = self._servico
        if servico.download is not None:
            texto = tr("Instalar atualização")
        elif servico.release is not None:
            texto = tr("Atualizar para {versao}", versao=servico.release.version)
        else:
            texto = tr("Verificar atualização")
        self._app.visao.rodape.mostrar(tr(self.mensagem, **self._valores), texto,
                                       destaque=servico.release is not None,
                                       habilitado=not servico.ocupado)

    def _avisar(self, mensagem, **valores):
        self.mensagem, self._valores = mensagem, valores
        self.apresentar()

    def verificar_ao_abrir(self, permitido):
        if permitido and self._servico.versao_conhecida:
            self.iniciar(CONSULTA, manual=False)

    def acionar(self):
        servico = self._servico
        if servico.ocupado:
            return
        if not servico.versao_conhecida:
            self._app.dialogos.erro(tr("Versão indisponível"), tr(
                "Reinstale o gerenciador para recuperar a identificação da versão."))
            return
        etapa = servico.proxima_etapa()
        if etapa not in (RAPIDA, DOWNLOAD) or self._confirmar(etapa):
            self.iniciar(etapa)

    def _confirmar(self, etapa):
        versao = self._servico.release.version
        if etapa == RAPIDA:
            texto = tr("Deseja atualizar para a versão {versao}?\n\n"
                       "Só o que mudou será baixado. Autorize o Windows quando solicitado; o "
                       "gerenciador reabre sozinho, com suas configurações preservadas.", versao=versao)
        else:
            texto = tr("Deseja baixar e instalar a versão {versao}?\n\n"
                       "O gerenciador será fechado quando o instalador abrir. Suas configurações "
                       "serão preservadas. Conclua a atualização no assistente e autorize o Windows "
                       "quando solicitado.", versao=versao)
        return self._app.dialogos.confirmar(tr("Atualizar aplicativo"), texto)

    def iniciar(self, etapa, manual=True):
        if self._servico.ocupado:
            return
        self._servico.ocupado = True
        self._avisar(_INICIO[etapa])
        resultados = queue.Queue()
        # A thread só faz I/O e publica eventos; nunca acessa widgets.
        threading.Thread(target=self._servico.executar, daemon=True, args=(
            etapa, lambda evento, valor: resultados.put((evento, valor)))).start()
        self._app.agendar(100, self.acompanhar, etapa, resultados, manual)

    def acompanhar(self, etapa, resultados, manual):
        # Não fecha o app nem abre outro modal durante uma confirmação em andamento.
        while not self._app.em_dialogo():
            try:
                evento, valor = resultados.get_nowait()
            except queue.Empty:
                break
            if evento == PROGRESSO:
                self._avisar("Baixando atualização… {valor}%", valor=valor)
            elif evento == APLICANDO:
                self._avisar("Aguardando autorização do Windows…")
            else:
                self._servico.registrar(etapa, evento, valor)
                self._concluir(etapa, evento, valor, manual)
                return
        self._app.agendar(100, self.acompanhar, etapa, resultados, manual)

    def _concluir(self, etapa, evento, valor, manual):
        if evento == INSTALADOR:
            self._avisar("Use o instalador para atualizar.")
            if self._app.dialogos.confirmar(
                    tr("Usar o instalador completo?"),
                    tr("{motivo}\n\nO aplicativo continua funcionando. "
                       "Deseja baixar o instalador completo desta versão?", motivo=valor)):
                self.iniciar(DOWNLOAD)
        elif evento == ERRO:
            self._avisar("Não foi possível atualizar. Tente novamente.")
            if manual:
                self._app.dialogos.erro(tr("Atualização não concluída"), valor)
        elif etapa == CONSULTA:
            if valor:
                self._avisar("Nova versão disponível: {versao}", versao=valor.version)
            else:
                self._avisar("Você está na versão mais recente.")
            if manual and valor is None:
                self._app.dialogos.informar(
                    tr("Aplicativo atualizado"),
                    tr("Você já está usando a versão mais recente disponível."))
        elif etapa == DOWNLOAD:
            self.iniciar(INSTALACAO)
        elif etapa == RAPIDA:
            self._app.reabrir()
        else:
            # O Windows aceitou a abertura; o instalador assume o restante.
            self._app.fechar()
