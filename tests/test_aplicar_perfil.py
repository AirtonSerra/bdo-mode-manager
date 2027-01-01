from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from bdo_manager.aplicacao.jogo import ServicoJogo
from bdo_manager.aplicacao.perfis import ServicoPerfis
from bdo_manager.dominio.erros import ErroParaUsuario
from bdo_manager.infraestrutura import perfis_disco
from bdo_manager.infraestrutura.busca_jogo import pasta_valida
from bdo_manager.infraestrutura.perfis_disco import CatalogoPerfis, InstalacaoJogo
from bdo_manager.interface.controlador_perfis import ControladorPerfis


class AplicarPerfilTests(unittest.TestCase):
    """Usa arquivos reais em pastas temporárias; nada toca no jogo instalado."""

    def setUp(self):
        temporario = tempfile.TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        raiz = Path(temporario.name)
        self.bin64, self.modos, self.dlls = raiz / "jogo/bin64", raiz / "modos", raiz / "dlls"
        for pasta in (self.bin64, self.modos / "Teste", self.modos / "Vazio", self.dlls):
            pasta.mkdir(parents=True)
        (self.modos / "Teste/dxvk.conf").write_text("a = novo", encoding="utf-8")
        (self.bin64 / "dxvk.conf").write_text("original", encoding="utf-8")
        (self.bin64 / "d3d11.dll").write_bytes(b"original dll")
        for nome in ("d3d11.dll", "dxgi.dll"):
            (self.dlls / nome).write_bytes(b"dll do app")
        self.processos = Mock(return_value={"explorer.exe"})
        self.jogo = ServicoJogo(Mock(), pasta_valida, Mock())
        self.jogo.pasta = str(self.bin64.parent)
        catalogo = CatalogoPerfis(str(self.modos), str(self.dlls))
        self.perfis = ServicoPerfis(self.jogo, catalogo, InstalacaoJogo(catalogo, str(self.dlls)),
                                    self.processos)
        self.app = Mock()
        self.controlador = ControladorPerfis(self.app, self.jogo, self.perfis, "")

    def conteudo(self):
        return {item.name: item.read_bytes() for item in self.bin64.iterdir()}

    def assert_preservado(self):
        self.assertEqual(self.conteudo(), {"dxvk.conf": b"original", "d3d11.dll": b"original dll"})

    def falhar(self, nome="Teste"):
        with self.assertRaises(ErroParaUsuario) as contexto:
            self.perfis.aplicar(nome)
        self.assert_preservado()
        return contexto.exception

    def test_jogo_aberto_bloqueia_todos_os_perfis(self):
        self.processos.return_value = {"BlackDesert64.exe"}
        for nome in ("Teste", "Original"):
            with self.subTest(nome=nome):
                self.assertTrue(self.falhar(nome).aviso)

    def test_falha_na_consulta_de_processos_bloqueia(self):
        self.processos.side_effect = OSError("falha")
        for nome in ("Teste", "Original"):
            with self.subTest(nome=nome):
                self.assertFalse(self.falhar(nome).aviso)

    def test_aplicar_preserva_dll_existente(self):
        self.perfis.aplicar("Teste")
        self.assertEqual(self.conteudo(), {"dxvk.conf": b"a = novo", "d3d11.dll": b"original dll",
                                           "dxgi.dll": b"dll do app"})
        self.assertEqual(self.perfis.detectar().nome, "Teste")

    def test_original_remove_componentes_e_pode_ser_repetido(self):
        (self.bin64 / "outro.dll").write_bytes(b"terceiro")
        for _ in range(2):
            self.perfis.aplicar("Original")
            self.assertEqual(self.conteudo(), {"outro.dll": b"terceiro"})
        self.assertEqual(self.perfis.detectar().nome, "Original")

    def test_perfil_incompleto_ou_inexistente(self):
        self.assertIn("não possui o arquivo", self.falhar("Vazio").mensagem)
        self.assertIn("não foi encontrada", self.falhar("Inexistente").mensagem)

    def test_app_sem_dlls(self):
        for dll in self.dlls.iterdir():
            dll.unlink()
        self.assertIn("nenhuma DLL", self.falhar().mensagem)

    def test_pasta_do_jogo_ausente_ou_invalida(self):
        for pasta, texto in (("", "não foi definida"), (str(self.dlls), "é inválida")):
            self.jogo.pasta = pasta
            self.assertIn(texto, self.falhar().mensagem)

    def test_falta_de_permissao_tem_mensagem_propria(self):
        with patch.object(perfis_disco, "apply_profile", side_effect=PermissionError("negado")):
            self.assertIn("permissão", self.falhar().titulo)

    def test_sucesso_e_igual_em_qualquer_perfil_e_vem_antes_do_painel(self):
        for nome in ("Teste", "Original"):
            self.app.reset_mock()
            self.controlador.aplicar(nome)
            chamadas = [chamada[0] for chamada in self.app.mock_calls]
            self.assertEqual(chamadas[0], "perfil_aplicado")
            self.assertIn("visao.perfis.lista.atualizar", chamadas[1:])
            self.app.perfil_aplicado.assert_called_once_with(nome)
            self.app.dialogos.confirmar.assert_not_called()

    def test_falha_nao_exibe_sucesso_e_atualiza_o_painel(self):
        self.processos.return_value = {"blackdesert.exe"}
        self.controlador.aplicar("Teste")
        self.app.dialogos.avisar.assert_called_once()
        self.app.perfil_aplicado.assert_not_called()
        self.app.visao.perfis.lista.atualizar.assert_called_once()


if __name__ == "__main__":
    unittest.main()
