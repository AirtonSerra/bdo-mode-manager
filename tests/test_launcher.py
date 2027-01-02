from pathlib import Path
import queue
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

from bdo_manager.aplicacao.launcher import ARQUIVO_AUSENTE, INDISPONIVEL, LAUNCHER_ABERTO, PRONTO, ServicoLauncher
from bdo_manager.infraestrutura import launcher
from bdo_manager.interface import controlador_launcher
from bdo_manager.interface.controlador_launcher import ControladorLauncher
from bdo_manager.interface.janela import JanelaPrincipal


class LauncherTests(unittest.TestCase):
    """O launcher real nunca é aberto: a abertura é sempre substituída."""

    def setUp(self):
        self.processos, self.abrir = Mock(return_value={"explorer.exe"}), Mock()
        self.existe, self.executar = Mock(return_value=True), Mock()
        self.arquivo_existe = Mock(return_value=True)
        sistema = SimpleNamespace(
            launcher_existe=self.existe, abrir_launcher=self.abrir, executar_arquivo=self.executar,
            arquivo_existe=self.arquivo_existe, arquivo_aceito=launcher.arquivo_aceito)
        self.servico = ServicoLauncher(Mock(pasta="C:/BDO"), self.processos, sistema)
        self.app = Mock()
        self.app.em_dialogo.return_value = False
        self.preferencias = Mock(abrir_jogo="launcher", arquivo_inicializacao="",
                                 ao_aplicar="minimizar")
        self.controlador = ControladorLauncher(self.app, self.servico, self.preferencias)

    def test_so_abre_com_jogo_e_launcher_fechados(self):
        for processo in ("BlackDesert64.exe", "BlackDesertLauncher.exe", "BlackDesertPatcher32.pae"):
            self.processos.return_value = {processo}
            self.servico.abrir()
            self.assertNotEqual(self.controlador.prever()[0], PRONTO)
        self.processos.side_effect = OSError("falha")
        self.servico.abrir()
        self.abrir.assert_not_called()
        self.processos.side_effect, self.processos.return_value = None, {"explorer.exe"}
        self.assertEqual(self.controlador.prever()[0], PRONTO)
        self.servico.abrir()
        self.abrir.assert_called_once_with("C:/BDO")

    def test_sem_launcher_na_pasta_nao_tenta_abrir(self):
        self.existe.return_value = False
        self.assertNotEqual(self.controlador.prever()[0], PRONTO)
        self.servico.abrir()
        self.abrir.assert_not_called()
        for pasta in ("", str(Path(__file__).parent)):
            self.assertFalse(launcher.launcher_existe(pasta))

    def test_opcao_desligada_nao_consulta_processos(self):
        self.preferencias.abrir_jogo = "nao"
        self.assertNotEqual(self.controlador.prever()[0], PRONTO)
        self.processos.assert_not_called()

    def test_mensagem_segue_a_opcao_escolhida(self):
        vai_abrir = (PRONTO, "O Black Desert será aberto depois que você clicar em OK.")
        pode_abrir = (INDISPONIVEL, "Você já pode abrir o Black Desert.")
        self.assertEqual(self.controlador.prever(), vai_abrir)
        self.processos.return_value = {"BlackDesertLauncher.exe"}
        self.assertEqual(self.controlador.prever(),
                         (LAUNCHER_ABERTO, "O launcher do Black Desert já está aberto."))
        self.preferencias.abrir_jogo = "nao"
        self.assertEqual(self.controlador.prever(), pode_abrir)
        self.processos.return_value = set()
        self.preferencias.abrir_jogo = "arquivo"
        self.preferencias.arquivo_inicializacao = "C:/jogo.bat"
        self.assertEqual(self.controlador.prever(), vai_abrir)

    def test_arquivo_do_usuario_substitui_o_launcher(self):
        self.existe.return_value = False  # Não depende do launcher na pasta do jogo.
        self.preferencias.abrir_jogo = "arquivo"
        self.preferencias.arquivo_inicializacao = "C:/jogo.bat"
        concluir = Mock()
        resultados = queue.Queue()
        self.controlador.executar(resultados, self.controlador._arquivo())
        self.controlador.acompanhar(resultados, concluir)
        self.executar.assert_called_once_with("C:/jogo.bat")
        self.abrir.assert_not_called()
        concluir.assert_called_once()
        self.processos.return_value = {"BlackDesert64.exe"}
        self.servico.abrir("C:/jogo.bat")
        self.executar.assert_called_once()

    def test_arquivo_ausente_avisa_antes_e_mantem_o_app_aberto(self):
        self.preferencias.abrir_jogo = "arquivo"
        self.preferencias.arquivo_inicializacao = "C:/sumiu.bat"
        self.arquivo_existe.return_value = False
        situacao, mensagem = self.controlador.prever()
        self.assertEqual(situacao, ARQUIVO_AUSENTE)
        self.assertIn("C:/sumiu.bat", mensagem)
        janela = Mock(_preferencias=self.preferencias)
        janela.launcher.prever.return_value = (situacao, mensagem)
        JanelaPrincipal.perfil_aplicado(janela, "Batata")
        janela.dialogos.perfil_aplicado.assert_called_once_with("Batata", mensagem)
        janela.launcher.abrir.assert_not_called()
        janela._concluir_aplicacao.assert_not_called()

    def test_arquivo_removido_avisa_qual_e(self):
        self.preferencias.abrir_jogo = "arquivo"
        self.preferencias.arquivo_inicializacao = "C:/sumiu.bat"
        self.executar.side_effect = FileNotFoundError()
        resultados, concluir = queue.Queue(), Mock()
        self.controlador.executar(resultados, "C:/sumiu.bat")
        self.controlador.acompanhar(resultados, concluir)
        self.assertIn("C:/sumiu.bat", self.app.dialogos.erro.call_args.args[1])
        concluir.assert_not_called()

    def test_escolher_arquivo(self):
        windows = controlador_launcher.os.environ["SystemRoot"]
        casos = (("", None, False), ("C:/Jogos/iniciar.BAT", "C:\\Jogos\\iniciar.BAT", False),
                 ("C:/Jogos/leia.txt", None, True), (windows + "/System32/cmd.exe", None, True))
        for escolhido, salvo, erro in casos:
            with self.subTest(escolhido=escolhido), patch.object(
                    controlador_launcher.filedialog, "askopenfilename", return_value=escolhido):
                self.app.reset_mock()
                self.preferencias.reset_mock()
                self.controlador.escolher("arquivo")
                self.assertEqual(self.preferencias.mudar.mock_calls, [
                    call("arquivo_inicializacao", salvo), call("abrir_jogo", "arquivo")] if salvo else [])
                self.assertEqual(self.app.dialogos.erro.called, erro)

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
        startfile.assert_called_once_with("C:\\BDO\\BlackDesertLauncher.exe", "open", cwd="C:\\BDO")

    def test_bat_abre_como_administrador_na_pasta_dele(self):
        # Sem administrador, o Windows ignora os núcleos que o .bat escolhe para o launcher.
        for nome, operacao in (("iniciar jogo.BAT", "runas"), ("a.cmd", "runas"),
                               ("a.vbs", "open"), ("a.exe", "open")):
            with self.subTest(nome=nome), patch.object(launcher.os, "startfile", create=True) as startfile:
                launcher.executar_arquivo("C:\\BDO\\" + nome)
                startfile.assert_called_once_with("C:\\BDO\\" + nome, operacao, cwd="C:\\BDO")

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

    def test_app_so_minimiza_ou_fecha_depois_de_abrir_o_launcher(self):
        janela = Mock(_preferencias=self.preferencias)
        janela.launcher.prever.return_value = (PRONTO, "vai abrir")
        JanelaPrincipal.perfil_aplicado(janela, "Batata")
        janela.dialogos.perfil_aplicado.assert_called_once_with("Batata", "vai abrir")
        janela.launcher.abrir.assert_called_once_with(janela._concluir_aplicacao)
        janela._concluir_aplicacao.assert_not_called()
        janela.launcher.prever.return_value = (INDISPONIVEL, "pode abrir")
        JanelaPrincipal.perfil_aplicado(janela, "Original")
        janela._concluir_aplicacao.assert_called_once()

    def test_depois_de_aplicar_segue_a_escolha(self):
        for escolha in ("nada", "minimizar", "fechar"):
            janela = Mock(_preferencias=SimpleNamespace(ao_aplicar=escolha))
            JanelaPrincipal._concluir_aplicacao(janela)
            acao = {"minimizar": janela.nativa.minimizar, "fechar": janela.fechar}.get(escolha)
            self.assertEqual(janela.tk.after_idle.mock_calls, [call(acao)] if acao else [])


if __name__ == "__main__":
    unittest.main()
