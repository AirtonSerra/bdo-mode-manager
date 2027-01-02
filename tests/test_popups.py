from pathlib import Path
import tkinter as tk
import unittest

from bdo_manager.interface.dialogos import Dialogos
from bdo_manager.interface.paletas import CLARO, ESCURO
from bdo_manager.interface.recursos import Recursos


class PopupTests(unittest.TestCase):
    def verificar(self, cores, abrir, acao, esperado):
        raiz = tk.Tk()
        self.addCleanup(raiz.destroy)
        raiz.geometry("560x740")
        raiz.update()
        recursos = Recursos(raiz, str(Path(__file__).resolve().parents[1] / "assets"))
        dialogos = Dialogos(raiz, lambda: cores, recursos)
        observado = []

        def botoes(widget):
            for filho in widget.winfo_children():
                if isinstance(filho, tk.Button):
                    yield filho
                yield from botoes(filho)

        def verificar_e_fechar():
            popup = next(w for w in raiz.winfo_children() if isinstance(w, tk.Toplevel))
            observado.append((popup.cget("bg"), raiz.grab_current() is popup))
            if acao == "fechar":
                popup.event_generate("<Escape>")
            else:
                next(b for b in botoes(popup) if b.cget("text") == acao).invoke()

        raiz.after(300, verificar_e_fechar)
        limite = raiz.after(3000, lambda: [w.destroy() for w in raiz.winfo_children()])
        resultado = abrir(dialogos)
        raiz.after_cancel(limite)
        self.assertEqual(resultado, esperado)
        self.assertEqual(observado, [(cores["cartao"], True)])

    def test_confirmacao_clara_sim(self):
        self.verificar(CLARO, lambda d: d.confirmar("Teste", "Mensagem"), "Sim", True)

    def test_confirmacao_escura_nao(self):
        self.verificar(ESCURO, lambda d: d.confirmar("Teste", "Mensagem"), "Não", False)

    def test_confirmacao_escape_cancela(self):
        self.verificar(ESCURO, lambda d: d.confirmar("Teste", "Mensagem"), "fechar", False)

    def test_perfil_aplicado_claro(self):
        self.verificar(CLARO, lambda d: d.perfil_aplicado("Semi Batata", "Mensagem"), "OK", "ok")

    def test_erro_longo_escuro(self):
        self.verificar(ESCURO, lambda d: d.erro("Teste", "Linha de detalhe\n" * 40), "OK", "ok")


if __name__ == "__main__":
    unittest.main()
