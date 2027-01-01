import queue
import unittest
from unittest.mock import Mock, patch

from bdo_manager.aplicacao.jogo import ServicoJogo
from bdo_manager.dominio.perfis import Deteccao
from bdo_manager.interface import controlador_perfis
from bdo_manager.interface.controlador_perfis import ControladorPerfis


class BuscaInicialTests(unittest.TestCase):
    def setUp(self):
        self.configuracao, self.procurar = Mock(), Mock(return_value="")
        self.validas = {"C:/BDO"}
        self.jogo = ServicoJogo(self.configuracao, lambda pasta: pasta in self.validas, self.procurar)
        self.app = Mock()
        self.pagina = self.app.visao.perfis
        perfis = Mock(detectar=Mock(return_value=Deteccao(None, "Jogo não selecionado")))
        self.controlador = ControladorPerfis(self.app, self.jogo, perfis, "C:/App")
        for alvo, valor in (("threading", Mock()), ("time", Mock(monotonic=lambda: 100))):
            substituto = patch.object(controlador_perfis, alvo, valor)
            substituto.start()
            self.addCleanup(substituto.stop)

    @property
    def thread(self):
        return controlador_perfis.threading.Thread

    def status(self):
        chamada = self.pagina.mostrar_jogo.call_args
        return chamada.args, chamada.kwargs.get("buscando", False)

    def test_pasta_salva_valida_nao_inicia_busca(self):
        self.configuracao.pasta_jogo.return_value = "C:/BDO"
        self.controlador.iniciar()
        self.assertEqual(self.jogo.pasta, "C:/BDO")
        self.thread.assert_not_called()
        self.procurar.assert_not_called()
        self.assertEqual(self.status(), (("Black Desert encontrado", "sucesso", "C:/BDO"), False))

    def test_pasta_ausente_ou_movida_busca_em_segundo_plano(self):
        for salva in ("", "C:/Antigo"):
            self.thread.reset_mock()
            self.app.reset_mock()
            self.configuracao.pasta_jogo.return_value = salva
            self.controlador.iniciar()
            self.thread.return_value.start.assert_called_once()
            self.procurar.assert_not_called()
            self.assertTrue(self.jogo.buscando)
            self.assertTrue(self.status()[1])
            self.app.agendar.assert_called_once()

    def test_thread_publica_resultado_sem_acessar_widgets(self):
        resultados = queue.Queue()
        self.configuracao.pasta_jogo.return_value = ""
        self.procurar.return_value = "D:/BDO"
        self.controlador.executar_busca(resultados)
        self.assertEqual(resultados.get_nowait(), ("D:/BDO", False))
        self.configuracao.pasta_jogo.side_effect = OSError("disco indisponível")
        self.controlador.executar_busca(resultados)
        self.assertEqual(resultados.get_nowait(), ("", True))
        self.assertEqual(self.app.mock_calls, [])

    def test_resultado_encontrado_e_salvo(self):
        resultados = queue.Queue()
        resultados.put(("C:/BDO", False))
        self.controlador.acompanhar_busca(resultados, 112)
        self.assertEqual(self.jogo.pasta, "C:/BDO")
        self.configuracao.salvar.assert_called_once_with(pasta_bdo="C:/BDO")

    def test_sem_instalacao_libera_selecao_manual(self):
        self.jogo.buscando = True
        resultados = queue.Queue()
        resultados.put(("", False))
        self.controlador.acompanhar_busca(resultados, 112)
        (texto, tom), buscando = self.status()
        self.assertIn("Clique em Alterar pasta", texto)
        self.assertEqual((tom, buscando, self.jogo.buscando), ("erro", False, False))
        self.configuracao.salvar.assert_not_called()

    def test_timeout_encerra_a_busca_e_ignora_resultado_tardio(self):
        resultados = queue.Queue()
        self.controlador.acompanhar_busca(resultados, 99)
        self.assertFalse(self.jogo.buscando)
        self.jogo.pasta = "D:/EscolhaManual"
        resultados.put(("C:/ResultadoTardio", False))
        self.app.agendar.assert_not_called()
        self.assertEqual(self.jogo.pasta, "D:/EscolhaManual")

    def test_selecao_manual_recusa_pasta_invalida(self):
        with patch.object(controlador_perfis.filedialog, "askdirectory", return_value="C:/Outra"):
            self.controlador.selecionar_pasta()
        self.app.dialogos.erro.assert_called_once()
        self.assertEqual(self.jogo.pasta, "")

    def test_situacao_so_aparece_sem_perfil_ativo(self):
        detectar = self.controlador._perfis.detectar
        self.controlador.apresentar_perfis()
        self.pagina.mostrar_situacao.assert_called_with("Jogo não selecionado")
        detectar.return_value = Deteccao("Batata", "Batata")
        self.controlador.apresentar_perfis()
        self.pagina.mostrar_situacao.assert_called_with("")

    def test_estado_e_reapresentado_apos_troca_de_tema(self):
        self.controlador.concluir_busca("", True)
        antes = self.status()
        self.app.visao = Mock()
        self.pagina = self.app.visao.perfis
        self.controlador.apresentar()
        self.assertEqual(self.status(), antes)


if __name__ == "__main__":
    unittest.main()
