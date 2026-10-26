import ast
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import Mock
from game_installation import apply_profile, remove_dxvk


class ProtecaoJogoAbertoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        raiz = Path(self.temp.name)
        self.bin64 = raiz / "jogo" / "bin64"
        self.bin64.mkdir(parents=True)
        modos = raiz / "modos"
        (modos / "Teste").mkdir(parents=True)
        (modos / "Teste" / "dxvk.conf").write_text("novo", encoding="utf-8")
        (self.bin64 / "dxvk.conf").write_text("original", encoding="utf-8")
        (self.bin64 / "d3d11.dll").write_bytes(b"original dll")
        self.dlls = raiz / "dlls"
        self.dlls.mkdir()
        for nome in ("d3d11.dll", "dxgi.dll"):
            (self.dlls / nome).write_bytes(b"dll do app")
        self.scope = {
            "os": os, "shutil": shutil, "messagebox": Mock(),
            "PASTA_BDO": str(self.bin64.parent), "PASTA_MODOS": str(modos),
            "NOME_ARQUIVO": "dxvk.conf", "apply_profile": apply_profile, "remove_dxvk": remove_dxvk,
            "PASTA_DADOS": str(raiz / "dados"), "PASTA_BIN64_PROGRAMA": str(self.dlls),
        }
        script = Path(__file__).resolve().parents[1] / "BDO_Mode_Manager.pyw"
        arvore = ast.parse(script.read_text(encoding="utf-8"))
        arvore.body = [no for no in arvore.body if isinstance(no, ast.FunctionDef)]
        exec(compile(arvore, "app", "exec"), self.scope)
        self.scope.update(
            listar_processos_windows=Mock(return_value={"BlackDesert64.exe"}),
            validar_bin64_programa=Mock(return_value=(True, "")),
            listar_dlls_programa=Mock(return_value=["d3d11.dll"]),
            aplicar_perfil_gerenciado=Mock(side_effect=lambda pasta, config: apply_profile(pasta, config, self.dlls)),
            atualizar_modo_instalado=Mock(),
            mostrar_sucesso_perfil=Mock(),
        )

    def assert_preservado(self):
        self.assertEqual((self.bin64 / "dxvk.conf").read_text(), "original")
        self.assertEqual((self.bin64 / "d3d11.dll").read_bytes(), b"original dll")
        self.assertFalse((self.bin64 / "dxvk.conf.bdm_backup").exists())

    def test_aplicar_bloqueado(self):
        self.scope["trocar_modo"]("Teste")
        self.assert_preservado()
        self.scope["aplicar_perfil_gerenciado"].assert_not_called()
        self.scope["messagebox"].showwarning.assert_called_once()
        self.scope["mostrar_sucesso_perfil"].assert_not_called()

    def test_remover_bloqueado_antes_da_confirmacao(self):
        self.scope["desinstalar"]()
        self.assert_preservado()
        self.scope["messagebox"].askyesno.assert_not_called()

    def test_jogo_aberto_durante_confirmacao(self):
        self.scope["listar_processos_windows"].side_effect = [set(), {"blackdesert64.bin"}]
        self.scope["messagebox"].askyesno.return_value = True
        self.scope["desinstalar"]()
        self.assert_preservado()

    def test_falha_de_consulta_bloqueia_ambas_operacoes(self):
        self.scope["listar_processos_windows"].side_effect = OSError("falha")
        self.scope["trocar_modo"]("Teste")
        self.scope["desinstalar"]()
        self.assert_preservado()
        self.assertEqual(self.scope["messagebox"].showerror.call_count, 2)

    def test_aplicar_com_jogo_fechado(self):
        self.scope["listar_processos_windows"].return_value = {"explorer.exe"}
        self.scope["mostrar_sucesso_perfil"].side_effect = (
            lambda nome: self.scope["atualizar_modo_instalado"].assert_not_called())
        self.scope["trocar_modo"]("Teste")
        self.assertEqual((self.bin64 / "dxvk.conf").read_text(), "novo")
        self.scope["aplicar_perfil_gerenciado"].assert_called_once()
        self.scope["mostrar_sucesso_perfil"].assert_called_once_with("Teste")
        self.scope["messagebox"].showerror.assert_not_called()
        self.scope["atualizar_modo_instalado"].assert_called_once()

    def test_falha_ao_aplicar_nao_exibe_sucesso(self):
        self.scope["listar_processos_windows"].return_value = set()
        self.scope["aplicar_perfil_gerenciado"].side_effect = OSError("falha na copia")
        self.scope["trocar_modo"]("Teste")
        self.assert_preservado()
        self.scope["mostrar_sucesso_perfil"].assert_not_called()
        self.scope["messagebox"].showerror.assert_called_once()

    def test_remover_com_jogo_fechado(self):
        self.scope["listar_processos_windows"].return_value = set()
        self.scope["messagebox"].askyesno.return_value = True
        self.scope["trocar_modo"]("Teste")
        self.scope["atualizar_modo_instalado"].reset_mock()
        self.scope["messagebox"].showinfo.side_effect = (
            lambda *args: self.scope["atualizar_modo_instalado"].assert_not_called())
        self.scope["desinstalar"]()
        self.scope["atualizar_modo_instalado"].assert_called_once()
        self.assertFalse((self.bin64 / "dxvk.conf").exists())
        self.assertFalse((self.bin64 / "d3d11.dll").exists())
        self.assertFalse((self.bin64 / "dxgi.dll").exists())

    def test_aplicar_original_remove_dxvk_sem_copiar_perfil(self):
        self.scope["listar_processos_windows"].return_value = set()
        self.scope["messagebox"].askyesno.return_value = True
        self.scope["trocar_modo"]("Teste")
        self.scope["aplicar_perfil_gerenciado"].reset_mock()
        self.scope["trocar_modo"]("Original")
        self.assertFalse((self.bin64 / "dxvk.conf").exists())
        self.assertFalse((self.bin64 / "d3d11.dll").exists())
        self.assertFalse((self.bin64 / "dxgi.dll").exists())
        self.scope["aplicar_perfil_gerenciado"].assert_not_called()

    def test_cancelar_original_preserva_instalacao(self):
        self.scope["listar_processos_windows"].return_value = set()
        self.scope["messagebox"].askyesno.return_value = False
        self.scope["trocar_modo"]("Original")
        self.assert_preservado()
        self.scope["atualizar_modo_instalado"].assert_not_called()


if __name__ == "__main__":
    unittest.main()
