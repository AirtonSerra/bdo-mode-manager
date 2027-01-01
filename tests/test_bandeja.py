import ctypes
from pathlib import Path
import sys
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from bdo_manager.infraestrutura import bandeja, janela_nativa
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
