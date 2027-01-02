import ctypes
from pathlib import Path
import sys
import time
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from bdo_manager.infraestrutura import animacao_bandeja, bandeja, janela_nativa
from bdo_manager.infraestrutura.bandeja import ABRIR, FECHAR, MENSAGEM_BANDEJA, IconeBandeja

RAIZ = Path(__file__).resolve().parents[1]
CLIQUE, CLIQUE_DIREITO = 0x0202, 0x0205


@unittest.skipUnless(sys.platform == "win32", "Bandeja do Windows")
class BandejaTests(unittest.TestCase):
    """Usa uma janela real; só o registro do ícone no Windows é substituído."""

    def setUp(self):
        self.tk = tk.Tk()
        self.addCleanup(lambda: self.tk.winfo_exists() and self.tk.destroy())
        self.tk.overrideredirect(True)
        self.tk.update()
        atalho = patch.object(janela_nativa, "configurar_atalho")
        atalho.start()
        self.addCleanup(atalho.stop)
        duracao = patch.object(animacao_bandeja, "DURACAO", 0.001)
        duracao.start()
        self.addCleanup(duracao.stop)
        self.ligada = True
        self.nativa = janela_nativa.JanelaNativa(
            self.tk.winfo_id(), str(RAIZ / "assets/bdo-mode-manager-spirit-outline.ico"), [],
            lambda: self.ligada)
        self.icone = self.nativa._bandeja
        self.icone._notificar = Mock(return_value=1)
        self.nativa.configurar()
        self.user32 = self.nativa._user32

    def visivel(self):
        return bool(ctypes.windll.user32.IsWindowVisible(ctypes.c_void_p(self.nativa.hwnd)))

    def enviar(self, mensagem, wparam=0, lparam=0):
        return self.user32.SendMessageW(self.nativa.hwnd, mensagem, wparam, lparam)

    def test_minimizar_esconde_e_clique_reabre(self):
        self.nativa.minimizar()
        self.assertFalse(self.visivel())
        self.assertTrue(self.icone.visivel)
        self.enviar(MENSAGEM_BANDEJA, 1, CLIQUE)
        self.assertTrue(self.visivel())
        self.assertFalse(self.icone.visivel)
        self.assertEqual([c.args[0] for c in self.icone._notificar.call_args_list], [0, 2])

    def acompanhar_quadros(self):
        """Registra (progresso, ponto, janela visível) de cada quadro, mantendo o desenho real."""
        quadros, animacao = [], self.nativa._animacao
        permitida = patch.object(animacao, "_permitida", return_value=True)
        permitida.start()
        self.addCleanup(permitida.stop)
        original = animacao._quadro

        def quadro(progresso, ponto):
            original(progresso, ponto)
            quadros.append((progresso, ponto, self.visivel()))
        animacao._quadro = quadro
        return quadros

    def test_anima_ate_o_icone_e_de_volta(self):
        quadros = self.acompanhar_quadros()
        self.icone.posicao = Mock(return_value=(300, 400))
        self.nativa.minimizar()
        self.assertEqual(quadros[0], (1, (300, 400), True))  # A imagem cobre antes de esconder.
        self.assertEqual(quadros[-1], (0, (300, 400), False))
        self.assertIsNone(self.nativa._animacao._camada)
        quadros.clear()
        self.nativa.trazer_para_frente()
        self.assertEqual(quadros[-1], (1, (300, 400), False))
        self.assertIsNotNone(self.nativa._animacao._camada)  # Cobre a primeira pintura.
        limite = time.monotonic() + 3
        while self.nativa._animacao._camada and time.monotonic() < limite:
            self.tk.update()
            time.sleep(0.01)
        self.assertIsNone(self.nativa._animacao._camada)

    def test_sem_animacao_ou_posicao_esconde_direto(self):
        quadros = self.acompanhar_quadros()
        for permitida, posicao in ((False, (300, 400)), (True, None)):
            with self.subTest(permitida=permitida):
                self.nativa._animacao._permitida.return_value = permitida
                self.icone.posicao = Mock(return_value=posicao)
                self.nativa.minimizar()
                self.assertFalse(self.visivel())
                self.nativa.trazer_para_frente()
                self.assertTrue(self.visivel())
        self.assertEqual(quadros, [])

    def test_posicao_usa_a_bandeja_se_o_icone_nao_for_localizado(self):
        self.nativa.minimizar()
        self.icone._localizar = Mock(return_value=1)
        with patch.object(self.icone, "_user32") as user32:
            user32.FindWindowW.return_value = None
            self.assertIsNone(self.icone.posicao())

    def test_minimizar_pela_barra_de_tarefas_tambem_vai_para_a_bandeja(self):
        self.enviar(0x0112, 0xF020)
        self.assertFalse(self.visivel())

    def test_desligada_ou_sem_icone_minimiza_normalmente(self):
        for ligada, registrado in ((False, 1), (True, 0)):
            with self.subTest(ligada=ligada):
                self.ligada, self.icone._notificar.return_value = ligada, registrado
                self.nativa.minimizar()
                self.assertTrue(self.visivel())
                self.assertTrue(self.user32.IsIconic(self.nativa.hwnd))
                self.nativa.trazer_para_frente()

    def test_segunda_abertura_e_dialogo_tiram_da_bandeja(self):
        for voltar in (lambda: self.enviar(janela_nativa.MENSAGEM_ATIVAR), self.nativa.reexibir):
            self.nativa.minimizar()
            self.assertFalse(self.visivel())
            voltar()
            self.assertTrue(self.visivel())
            self.assertFalse(self.icone.visivel)

    def test_mensagem_restaura_janela_minimizada(self):
        self.ligada = False
        self.nativa.minimizar()
        self.nativa.reexibir()
        self.assertFalse(self.user32.IsIconic(self.nativa.hwnd))

    def test_com_mensagem_aberta_nao_esconde_a_janela(self):
        popup = tk.Toplevel(self.tk)
        popup.transient(self.tk)
        popup.update()
        self.nativa.minimizar()
        self.assertFalse(self.icone.visivel)
        self.assertTrue(self.visivel())

    def test_menu_abre_ou_fecha(self):
        with patch.object(self.icone, "_escolher_no_menu", side_effect=[None, ABRIR, FECHAR]):
            self.nativa.minimizar()
            self.enviar(MENSAGEM_BANDEJA, 1, CLIQUE_DIREITO)
            self.assertFalse(self.visivel())
            self.enviar(MENSAGEM_BANDEJA, 1, CLIQUE_DIREITO)
            self.assertTrue(self.visivel())
            self.nativa.minimizar()
            fechar = Mock()
            self.tk.protocol("WM_DELETE_WINDOW", fechar)
            self.enviar(MENSAGEM_BANDEJA, 1, CLIQUE_DIREITO)
            fechar.assert_not_called()
            self.tk.update()
            fechar.assert_called_once()

    def test_fechar_o_app_remove_o_icone(self):
        self.nativa.minimizar()
        self.tk.destroy()
        self.assertFalse(self.icone.visivel)
        self.assertEqual(self.icone._notificar.call_args.args[0], 2)
        self.tk = tk.Tk()

    def test_icone_volta_quando_o_explorer_reinicia(self):
        self.nativa.minimizar()
        self.icone._notificar.reset_mock()
        self.enviar(self.icone._barra_recriada)
        self.assertEqual(self.icone._notificar.call_args.args[0], 0)

    def test_sem_icone_visivel_ignora_mensagens(self):
        self.assertIsNone(IconeBandeja().tratar(bandeja.MENSAGEM_BANDEJA, CLIQUE))


if __name__ == "__main__":
    unittest.main()
