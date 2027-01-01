import queue
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from bdo_manager import aplicativo
from bdo_manager.aplicacao.atualizacao import ServicoAtualizacao
from bdo_manager.dominio.erros import ErroAtualizacao, PrecisaInstalador
from bdo_manager.interface import controlador_atualizacao
from bdo_manager.interface.controlador_atualizacao import ControladorAtualizacao

NOVA = SimpleNamespace(version="1.4.0", hot_update=True)


class UpdateFlowTests(unittest.TestCase):
    def setUp(self):
        self.releases, self.rapida, self.app = Mock(), Mock(), Mock()
        self.app.em_dialogo.return_value = False
        self.criar()
        substituto = patch.object(controlador_atualizacao, "threading")
        self.thread = substituto.start().Thread
        self.addCleanup(substituto.stop)

    def criar(self, versao="1.3.0", pasta_app="C:/App"):
        self.servico = ServicoAtualizacao(versao, self.releases, self.rapida, "dados", pasta_app)
        self.controlador = ControladorAtualizacao(self.app, self.servico)

    def executar(self, etapa):
        eventos = []
        self.servico.executar(etapa, lambda evento, valor: eventos.append((evento, valor)))
        return eventos

    def receber(self, etapa, *eventos, manual=True):
        resultados = queue.Queue()
        for evento in eventos:
            resultados.put(evento)
        self.servico.ocupado = True
        self.controlador.acompanhar(etapa, resultados, manual)
        return resultados

    def etapa_iniciada(self):
        return self.thread.call_args.kwargs["args"][0]

    def rodape(self):
        return self.app.visao.rodape.mostrar.call_args

    def test_consulta_limpa_downloads_antigos_sem_tocar_na_interface(self):
        self.releases.check_update.return_value = NOVA
        self.assertEqual(self.executar("consulta"), [("concluido", NOVA)])
        self.releases.clean_downloads.assert_called_once_with("dados")
        self.assertEqual(self.app.mock_calls, [])
        self.assertIsNone(self.servico.release)

    def test_erros_internos_recebem_mensagem_generica(self):
        for erro, texto in ((ErroAtualizacao("Sem conexão"), "Sem conexão"),
                            (ValueError("detalhe"), "Não foi possível concluir a atualização.")):
            self.releases.check_update.side_effect = erro
            (evento, mensagem), = self.executar("consulta")
            self.assertEqual(evento, "erro")
            self.assertTrue(mensagem.startswith(texto))

    def test_inicio_nao_bloqueia_e_impede_repeticao(self):
        self.controlador.iniciar("consulta")
        self.controlador.iniciar("consulta")
        self.controlador.acionar()
        self.thread.return_value.start.assert_called_once()
        self.app.agendar.assert_called_once()
        self.assertFalse(self.rodape().kwargs["habilitado"])

    def test_falha_mantem_app_aberto_e_permite_repetir(self):
        self.receber("download", ("erro", "Sem conexão"))
        self.app.fechar.assert_not_called()
        self.app.dialogos.erro.assert_called_once()
        self.assertTrue(self.rodape().kwargs["habilitado"])

    def test_falha_na_abertura_do_app_nao_exibe_janela(self):
        self.receber("consulta", ("erro", "Sem conexão"), manual=False)
        self.app.dialogos.erro.assert_not_called()

    def test_falha_do_instalador_descarta_o_download(self):
        self.servico.release, self.servico.download = NOVA, object()
        self.receber("instalacao", ("erro", "alterado"))
        self.assertEqual(self.servico.proxima_etapa(), "download")

    def test_app_fecha_somente_depois_de_abrir_o_instalador(self):
        self.receber("download", ("progresso", 50), ("concluido", "arquivo"))
        self.app.fechar.assert_not_called()
        self.assertEqual(self.etapa_iniciada(), "instalacao")
        self.receber("instalacao", ("concluido", None))
        self.app.fechar.assert_called_once()

    def test_resultado_espera_outra_janela_fechar(self):
        self.app.em_dialogo.return_value = True
        resultados = self.receber("instalacao", ("concluido", None))
        self.app.fechar.assert_not_called()
        self.assertFalse(resultados.empty())
        self.app.agendar.assert_called_once()

    def test_verificacao_ao_abrir_pode_ser_desligada(self):
        self.controlador.verificar_ao_abrir(False)
        self.thread.assert_not_called()
        self.controlador.verificar_ao_abrir(True)
        self.assertEqual(self.etapa_iniciada(), "consulta")

    def test_versao_desconhecida_nao_consulta(self):
        self.criar("indisponível")
        self.controlador.verificar_ao_abrir(True)
        self.controlador.acionar()
        self.thread.assert_not_called()
        self.app.dialogos.erro.assert_called_once()

    def test_cancelar_confirmacao_nao_baixa(self):
        self.servico.release = NOVA
        self.app.dialogos.confirmar.return_value = False
        for rapida in (True, False):
            self.servico.rapida = rapida
            self.controlador.acionar()
        self.thread.assert_not_called()

    def test_atualizacao_rapida_exige_app_instalado_e_arquivos_publicados(self):
        for pasta, publicada, esperado in (("C:/App", True, True), (None, True, False),
                                           ("C:/App", False, False)):
            self.criar(pasta_app=pasta)
            self.receber("consulta", ("concluido", SimpleNamespace(version="1.4.0", hot_update=publicada)))
            self.assertIs(self.servico.rapida, esperado)
            self.controlador.acionar()
            self.assertEqual(self.etapa_iniciada(), "rapida" if esperado else "download")

    def test_atualizacao_rapida_concluida_reabre(self):
        self.servico.release = NOVA
        self.assertEqual(self.executar("rapida"),
                         [("aplicando", None), ("concluido", self.rapida.apply_staged.return_value)])
        self.receber("rapida", ("aplicando", None), ("concluido", None))
        self.app.reabrir.assert_called_once()

    def test_atualizacao_rapida_indisponivel_oferece_instalador(self):
        self.servico.release, self.servico.rapida = NOVA, True
        self.rapida.download_changes.side_effect = PrecisaInstalador("termos")
        self.receber("rapida", *self.executar("rapida"))
        self.assertFalse(self.servico.rapida)
        self.assertEqual(self.etapa_iniciada(), "download")
        self.app.reabrir.assert_not_called()

    def test_nova_versao_so_abre_depois_de_liberar_o_mutex(self):
        ordem = []
        with patch.object(aplicativo, "subprocess") as subprocess:
            subprocess.Popen.side_effect = lambda *args, **opcoes: ordem.append("abre")
            aplicativo.abrir_nova_versao(Mock(liberar=lambda: ordem.append("libera")))
        self.assertEqual(ordem, ["libera", "abre"])


if __name__ == "__main__":
    unittest.main()
