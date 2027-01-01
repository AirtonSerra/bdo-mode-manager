from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from bdo_manager.aplicacao.jogo import ServicoJogo
from bdo_manager.aplicacao.perfis import ServicoPerfis
from bdo_manager.infraestrutura.busca_jogo import pasta_valida
from bdo_manager.infraestrutura.perfis_disco import CatalogoPerfis, InstalacaoJogo


RAIZ = Path(__file__).resolve().parents[1]


class DeteccaoPerfisTests(unittest.TestCase):
    def setUp(self):
        self.temporario = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporario.cleanup)
        self.raiz = Path(self.temporario.name)
        self.bin64 = self.raiz / "jogo" / "bin64"
        self.bin64.mkdir(parents=True)
        self.modos = self.raiz / "modos"
        self.modos.mkdir()
        self.jogo = ServicoJogo(Mock(), pasta_valida, Mock())
        self.jogo.pasta = str(self.bin64.parent)
        catalogo = CatalogoPerfis(str(self.modos), str(RAIZ / "bin64"))
        self.perfis = ServicoPerfis(self.jogo, catalogo,
                                    InstalacaoJogo(catalogo, str(RAIZ / "bin64")), Mock())

    def perfil(self, nome, texto):
        pasta = self.modos / nome
        pasta.mkdir(exist_ok=True)
        (pasta / "dxvk.conf").write_bytes(texto.encode("utf-8"))

    def instalar(self, texto):
        (self.bin64 / "dxvk.conf").write_bytes(texto.encode("utf-8"))

    def detectar(self):
        return self.perfis.detectar()

    def test_perfis_do_projeto_com_lf_crlf_e_bom(self):
        for nome in ("Normal", "Batata"):
            texto = (RAIZ / "game_modes" / nome / "dxvk.conf").read_text(encoding="utf-8")
            self.perfil(nome, texto.replace("\n", "\r\n"))
        for nome in ("Normal", "Batata"):
            with self.subTest(nome=nome):
                texto = (RAIZ / "game_modes" / nome / "dxvk.conf").read_text(encoding="utf-8")
                self.instalar("\ufeff" + texto)
                self.assertEqual(self.detectar()[0], nome)

    def test_perfil_arbitrario_com_formatacao_diferente(self):
        self.perfil("Meu perfil", "dxvk.enableAsync = True\ndxvk.hud = fps\n")
        self.instalar("# Outro comentário\n\ndxvk.hud=fps\n dxvk.enableAsync=true \n")
        self.assertEqual(self.detectar()[0], "Meu perfil")

    def test_mudanca_real_nao_e_reconhecida(self):
        self.perfil("Meu perfil", "dxvk.hud = fps\n")
        self.instalar("dxvk.hud = frametimes\n")
        self.assertEqual(self.detectar(), (None, "Configuração personalizada ou desconhecida"))

    def test_opcao_comentada_nao_e_ativa(self):
        self.perfil("Normal", "# d3d11.disableMsaa = True\n")
        self.instalar("d3d11.disableMsaa = True\n")
        self.assertIsNone(self.detectar()[0])

    def test_perfis_equivalentes_nao_escolhem_primeiro(self):
        self.perfil("A", "dxvk.hud=fps\n")
        self.perfil("B", "dxvk.hud = fps\n")
        self.instalar("dxvk.hud=fps\n")
        self.assertEqual(self.detectar(), (None, "Perfis equivalentes: A, B"))

    def test_sem_pasta_do_jogo(self):
        for pasta in ("", str(self.raiz / "inexistente")):
            self.jogo.pasta = pasta
            self.assertEqual(self.detectar(), (None, "Jogo não selecionado"))

    def test_lista_comeca_pelo_original_e_segue_a_ordem_do_app(self):
        for nome in ("Zeta", "Normal", "Semi Batata", "original", "Batata", "alfa"):
            self.perfil(nome, "a=1")
        self.assertEqual(self.perfis.listar(),
                         ["Original", "Batata", "Semi Batata", "Normal", "alfa", "Zeta"])

    def test_configuracao_que_e_pasta_nao_e_original(self):
        (self.bin64 / "dxvk.conf").mkdir()
        self.assertEqual(self.detectar(), (None, "Configuração ilegível ou inválida"))

    def test_arquivo_ausente(self):
        self.assertEqual(self.detectar(), ("Original", "Reconhecido"))

    def test_dll_sem_configuracao_nao_e_original(self):
        (self.bin64 / "dxgi.dll").write_bytes(b"dll")
        self.assertEqual(self.detectar(), (None, "Sem configuração instalada"))

    def test_configuracao_sem_dll_nao_e_original(self):
        self.instalar("dxvk.hud=fps")
        self.assertIsNone(self.detectar()[0])

    def test_configuracao_invalida_nao_e_ignorada(self):
        for texto in ("linha inválida", "dxvk.hud=fps\ndxvk.hud=frametimes"):
            with self.subTest(texto=texto):
                self.instalar(texto)
                self.assertEqual(self.detectar(), (None, "Configuração ilegível ou inválida"))

    def test_valor_textual_preserva_maiusculas(self):
        self.perfil("A", "dxvk.hud=FPS\n")
        self.instalar("dxvk.hud=fps\n")
        self.assertIsNone(self.detectar()[0])


if __name__ == "__main__":
    unittest.main()
