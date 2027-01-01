import json
from pathlib import Path
import tempfile
import unittest

from bdo_manager.aplicacao.preferencias import ServicoPreferencias
from bdo_manager.infraestrutura.configuracao import RepositorioConfiguracao


class ConfiguracaoTests(unittest.TestCase):
    def setUp(self):
        temporario = tempfile.TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        self.programa, self.dados = Path(temporario.name) / "app", Path(temporario.name) / "dados"
        self.programa.mkdir()
        self.config = self.dados / "config.json"
        self.repositorio = RepositorioConfiguracao(str(self.dados), str(self.programa))

    def preferencias(self):
        servico = ServicoPreferencias(self.repositorio)
        return servico.tema, servico.verificar_atualizacoes, servico.minimizar_ao_aplicar

    def test_cria_dados_fora_da_instalacao(self):
        self.repositorio.salvar(pasta_bdo="C:/Jogos/BDO")
        self.assertEqual(self.repositorio.pasta_jogo(), "C:/Jogos/BDO")
        self.assertFalse((self.programa / "config.json").exists())

    def test_migra_configuracao_antiga(self):
        (self.programa / "config.json").write_text('{"pasta_bdo": "C:/BDO"}')
        self.assertEqual(self.repositorio.pasta_jogo(), "C:/BDO")
        self.assertEqual(json.loads(self.config.read_text()), {"pasta_bdo": "C:/BDO"})

    def test_configuracao_atual_tem_prioridade(self):
        self.repositorio.salvar(pasta_bdo="C:/Novo")
        (self.programa / "config.json").write_text('{"pasta_bdo": "C:/Antigo"}')
        self.assertEqual(self.repositorio.pasta_jogo(), "C:/Novo")

    def test_pasta_e_preferencias_nao_se_sobrescrevem(self):
        self.repositorio.salvar(pasta_bdo="C:/BDO")
        ServicoPreferencias(self.repositorio).mudar("tema", "claro")
        self.repositorio.salvar(pasta_bdo="D:/BDO")
        self.assertEqual(json.loads(self.config.read_text(encoding="utf-8")),
                         {"pasta_bdo": "D:/BDO", "tema": "claro"})

    def test_preferencias_ausentes_ou_invalidas_usam_o_padrao(self):
        padrao = ("sistema", True, True)
        self.assertEqual(self.preferencias(), padrao)
        self.dados.mkdir()
        for conteudo in ("{", "[]", '{"tema": "azul", "verificar_atualizacoes": "nao"}', '{"tema": []}'):
            with self.subTest(conteudo=conteudo):
                self.config.write_text(conteudo)
                self.assertEqual(self.preferencias(), padrao)

    def test_padrao_das_opcoes_de_comportamento(self):
        servico = ServicoPreferencias(self.repositorio)
        self.assertTrue(servico.abrir_launcher)
        self.assertTrue(servico.minimizar_ao_aplicar)
        self.assertFalse(servico.minimizar_para_bandeja)

    def test_preferencias_sao_lidas_na_proxima_abertura(self):
        servico = ServicoPreferencias(self.repositorio)
        for nome, valor in (("tema", "escuro"), ("verificar_atualizacoes", False),
                            ("minimizar_ao_aplicar", False)):
            servico.mudar(nome, valor)
        self.assertEqual(self.preferencias(), ("escuro", False, False))
        with self.assertRaises(ValueError):
            servico.mudar("pasta_bdo", "C:/")

    def test_configuracao_corrompida_ou_tipo_invalido(self):
        self.dados.mkdir()
        for conteudo in ("{", "[]", '{"pasta_bdo": 123}'):
            with self.subTest(conteudo=conteudo):
                self.config.write_text(conteudo)
                self.assertEqual(self.repositorio.pasta_jogo(), "")


if __name__ == "__main__":
    unittest.main()
