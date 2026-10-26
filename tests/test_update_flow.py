import ast
from pathlib import Path
import queue
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import app_update


class UpdateFlowTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse((Path(__file__).resolve().parents[1] / "BDO_Mode_Manager.pyw").read_text(encoding="utf-8"))
        names = {"executar_tarefa_atualizacao", "texto_botao_atualizacao", "acompanhar_atualizacao",
                 "iniciar_tarefa_atualizacao", "acionar_atualizacao", "verificar_atualizacao_automatica",
                 "atualizar_visual_botao_atualizacao"}
        tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        self.ctx = {"queue": queue, "threading": Mock(), "app_update": Mock(UpdateError=app_update.UpdateError),
                    "ESTADO_ATUALIZACAO": {"ocupado": False, "release": None, "download": None},
                    "VERSAO_APLICATIVO": "1.2.0", "PASTA_DADOS": "dados",
                    "sys": SimpleNamespace(frozen=False), "os": Mock(),
                    "TEMA_ESCURO": True, "COR_BOTAO": "#333333", "COR_TEXTO": "#ffffff",
                    "COR_BOTAO_ATIVO": "#444444", "COR_BORDA": "#444444", "COR_SUCESSO": "#4ade80"}
        for name in ("janela", "botao_atualizar", "atualizacao_var", "fechar_janela", "messagebox"):
            self.ctx[name] = Mock()
        self.ctx["janela"].grab_current.return_value = None
        exec(compile(tree, "update_flow", "exec"), self.ctx)

    def test_worker_only_publishes_result_without_touching_ui(self):
        results = queue.Queue()
        self.ctx["executar_tarefa_atualizacao"]("consulta", results)
        self.assertEqual(results.get()[0], "concluido")
        self.ctx["atualizacao_var"].assert_not_called()
        self.ctx["janela"].after.assert_not_called()

    def test_thread_started_without_blocking_main_window(self):
        self.ctx["iniciar_tarefa_atualizacao"]("consulta", True)
        self.ctx["threading"].Thread.return_value.start.assert_called_once()
        self.ctx["botao_atualizar"].config.assert_called_with(state="disabled")
        self.ctx["janela"].after.assert_called_once()

    def test_failure_keeps_app_open_and_allows_retry(self):
        results = queue.Queue()
        results.put(("erro", "Sem conexão"))
        self.ctx["acompanhar_atualizacao"]("download", results, True)
        self.ctx["fechar_janela"].assert_not_called()
        self.ctx["messagebox"].showerror.assert_called_once()
        self.assertFalse(self.ctx["ESTADO_ATUALIZACAO"]["ocupado"])

    def test_startup_failure_is_non_modal(self):
        results = queue.Queue()
        results.put(("erro", "Sem conexão"))
        self.ctx["acompanhar_atualizacao"]("consulta", results, False)
        self.ctx["messagebox"].showerror.assert_not_called()

    def test_app_closes_only_after_installer_was_started(self):
        results = queue.Queue()
        results.put(("concluido", None))
        self.ctx["acompanhar_atualizacao"]("instalacao", results, True)
        self.ctx["fechar_janela"].assert_called_once()

    def test_result_waits_while_another_popup_is_open(self):
        results = queue.Queue()
        results.put(("concluido", None))
        self.ctx["janela"].grab_current.return_value = object()
        self.ctx["acompanhar_atualizacao"]("instalacao", results, True)
        self.ctx["fechar_janela"].assert_not_called()
        self.assertFalse(results.empty())

    def test_cancel_download_confirmation_does_not_start_thread(self):
        self.ctx["ESTADO_ATUALIZACAO"]["release"] = SimpleNamespace(version="1.3.0")
        self.ctx["messagebox"].askyesno.return_value = False
        self.ctx["acionar_atualizacao"]()
        self.ctx["threading"].Thread.assert_not_called()


if __name__ == "__main__":
    unittest.main()
