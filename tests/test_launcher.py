from pathlib import Path
import queue
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

from bdo_manager.aplicacao.launcher import ServicoLauncher
from bdo_manager.infraestrutura import launcher
from bdo_manager.interface.controlador_launcher import ControladorLauncher
from bdo_manager.interface.janela import JanelaPrincipal


class LauncherTests(unittest.TestCase):
    """O launcher real nunca é aberto: a abertura é sempre substituída."""

    def setUp(self):
        self.processos, self.abrir = Mock(return_value={"explorer.exe"}), Mock()
        self.existe = Mock(return_value=True)
        self.servico = ServicoLauncher(Mock(pasta="C:/BDO"), self.processos, self.existe, self.abrir)
        self.app = Mock()
        self.app.em_dialogo.return_value = False
        self.preferencias = SimpleNamespace(abrir_launcher=True, minimizar_ao_aplicar=True)
        self.controlador = ControladorLauncher(self.app, self.servico, self.preferencias)

    def test_so_abre_com_jogo_e_launcher_fechados(self):
        for processo in ("BlackDesert64.exe", "BlackDesertLauncher.exe", "BlackDesertPatcher32.pae"):
            self.processos.return_value = {processo}
            self.servico.abrir()
            self.assertFalse(self.controlador.previsto())
        self.processos.side_effect = OSError("falha")
        self.servico.abrir()
        self.abrir.assert_not_called()
        self.processos.side_effect, self.processos.return_value = None, {"explorer.exe"}
        self.assertTrue(self.controlador.previsto())
        self.servico.abrir()
        self.abrir.assert_called_once_with("C:/BDO")

    def test_sem_launcher_na_pasta_nao_tenta_abrir(self):
        self.existe.return_value = False
        self.assertFalse(self.controlador.previsto())
        self.servico.abrir()
        self.abrir.assert_not_called()
        for pasta in ("", str(Path(__file__).parent)):
            self.assertFalse(launcher.launcher_existe(pasta))

    def test_opcao_desligada_nao_consulta_processos(self):
        self.preferencias.abrir_launcher = False
        self.assertFalse(self.controlador.previsto())
        self.processos.assert_not_called()

    def test_recusar_a_autorizacao_nao_e_erro(self):
        for codigo, falha in ((1223, False), (2, True)):
            erro = OSError()
            erro.winerror = codigo
            with patch.object(launcher.os, "startfile", side_effect=erro, create=True):
                if falha:
                    self.assertRaises(OSError, launcher.abrir_launcher, "C:/BDO")
                else:
                    launcher.abrir_launcher("C:/BDO")

    def test_usa_a_pasta_do_jogo(self):
        with patch.object(launcher.os, "startfile", create=True) as startfile:
            launcher.abrir_launcher("C:\\BDO")
        startfile.assert_called_once_with("C:\\BDO\\BlackDesertLauncher.exe", cwd="C:\\BDO")

    def test_edicao_da_steam_abre_pela_steam(self):
        with tempfile.TemporaryDirectory() as pasta:
            jogo = Path(pasta, "steamapps", "common", "Black Desert Online")
            jogo.mkdir(parents=True)
            with patch.object(launcher.os, "startfile", create=True) as startfile:
                launcher.abrir_launcher(str(jogo))
                self.assertTrue(startfile.call_args.args[0].endswith("BlackDesertLauncher.exe"))
                Path(pasta, "steamapps", "appmanifest_582660.acf").touch()
                launcher.abrir_launcher(str(jogo) + "\\")
        startfile.assert_called_with("steam://rungameid/582660")

    def test_falha_avisa_e_mantem_o_app_aberto(self):
        self.abrir.side_effect = FileNotFoundError()
        resultados, concluir = queue.Queue(), Mock()
        self.controlador.executar(resultados)
        self.assertEqual(self.app.mock_calls, [])
        self.controlador.acompanhar(resultados, concluir)
        self.app.dialogos.erro.assert_called_once()
        concluir.assert_not_called()

    def test_app_so_minimiza_depois_de_abrir_o_launcher(self):
        janela = Mock(_preferencias=self.preferencias)
        janela.launcher.previsto.return_value = True
        JanelaPrincipal.perfil_aplicado(janela, "Batata")
        janela.dialogos.perfil_aplicado.assert_called_once_with("Batata", abrira_launcher=True)
        janela.launcher.abrir.assert_called_once_with(janela._minimizar_se_escolhido)
        janela._minimizar_se_escolhido.assert_not_called()
        janela.launcher.previsto.return_value = False
        JanelaPrincipal.perfil_aplicado(janela, "Original")
        janela._minimizar_se_escolhido.assert_called_once()

    def test_minimiza_so_se_a_opcao_estiver_ligada(self):
        for ligada in (True, False):
            janela = Mock(_preferencias=SimpleNamespace(minimizar_ao_aplicar=ligada))
            JanelaPrincipal._minimizar_se_escolhido(janela)
            self.assertEqual(janela.tk.after_idle.mock_calls,
                             [call(janela.nativa.minimizar)] if ligada else [])


if __name__ == "__main__":
    unittest.main()
