import ast
from pathlib import Path
import tkinter as tk
import unittest


class PopupTests(unittest.TestCase):
    def verificar_popup(self, escuro, tipo, acao, esperado):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.geometry("560x740")
        root.update()
        source = (Path(__file__).resolve().parents[1] / "BDO_Mode_Manager.pyw").read_text(encoding="utf-8")
        ctx = {"tk": tk, "janela": root, "windows_usa_tema_escuro": lambda: escuro}
        exec(source[source.index("TEMA_ESCURO ="):source.index("def bdo_valido")], ctx)
        tree = ast.parse(source)
        tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef)
                     and n.name in {"exibir_popup", "criar_icone_perfil", "dados_visuais_perfil",
                                    "nome_perfil_exibicao"}]
        exec(compile(tree, "popup", "exec"), ctx)
        observacoes = []

        def verificar_e_fechar():
            popup = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel))
            observacoes.append((popup.cget("bg"), root.grab_current() is popup,
                                any(isinstance(w, tk.Toplevel) for w in root.winfo_children())))
            if acao == "fechar":
                popup.event_generate("<Escape>")
            else:
                def visitar(widget):
                    if isinstance(widget, tk.Button) and widget.cget("text") == acao:
                        widget.invoke()
                        return True
                    return any(visitar(filho) for filho in widget.winfo_children())
                visitar(popup)

        # Fecha apenas a janela de teste; nenhuma operacao no jogo e executada.
        root.after(300, verificar_e_fechar)
        timeout = root.after(3000, lambda: [w.destroy() for w in root.winfo_children()])
        resultado = ctx["exibir_popup"]("Teste", "Mensagem de teste", tipo,
                                        perfil="Semi Batata" if tipo == "sucesso" else None)
        root.after_cancel(timeout)
        self.assertEqual(resultado, esperado)
        self.assertEqual(observacoes, [(ctx["COR_FUNDO"], True, True)])

    def test_confirmacao_clara_sim(self):
        self.verificar_popup(False, "confirmacao", "Sim", True)

    def test_confirmacao_escura_nao(self):
        self.verificar_popup(True, "confirmacao", "Não", False)

    def test_confirmacao_escape_cancela(self):
        self.verificar_popup(True, "confirmacao", "fechar", False)

    def test_sucesso_claro(self):
        self.verificar_popup(False, "sucesso", "OK", "ok")

    def test_erro_escuro(self):
        self.verificar_popup(True, "erro", "OK", "ok")


if __name__ == "__main__":
    unittest.main()
