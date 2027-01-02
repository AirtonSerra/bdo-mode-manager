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
        return servico.tema, servico.verificar_atualizacoes, servico.ao_aplicar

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
        padrao = ("sistema", True, "nada")
        self.assertEqual(self.preferencias(), padrao)
        self.dados.mkdir()
        for conteudo in ("{", "[]", '{"tema": "azul", "verificar_atualizacoes": "nao"}', '{"tema": []}',
                         '{"ao_aplicar": "sumir"}', '{"ao_aplicar": []}'):
            with self.subTest(conteudo=conteudo):
                self.config.write_text(conteudo)
                self.assertEqual(self.preferencias(), padrao)

    def test_padrao_das_opcoes_de_comportamento(self):
        servico = ServicoPreferencias(self.repositorio)
        self.assertEqual(servico.abrir_jogo, "nao")
        self.assertEqual(servico.ao_aplicar, "nada")
        self.assertEqual((servico.tema, servico.idioma), ("sistema", "sistema"))
        self.assertTrue(servico.verificar_atualizacoes)
        self.assertFalse(servico.minimizar_para_bandeja)

    def test_escolha_da_versao_1_4_0_e_mantida(self):
        self.dados.mkdir()
        for antiga, nova in (("false", "nada"), ("true", "minimizar")):
            self.config.write_text('{"minimizar_ao_aplicar": %s}' % antiga)
            self.assertEqual(ServicoPreferencias(self.repositorio).ao_aplicar, nova)
        for antiga, nova in (("false", "nao"), ("true", "launcher")):
            self.config.write_text('{"abrir_launcher": %s}' % antiga)
            self.assertEqual(ServicoPreferencias(self.repositorio).abrir_jogo, nova)
        ServicoPreferencias(self.repositorio).mudar("ao_aplicar", "fechar")
        self.assertEqual(ServicoPreferencias(self.repositorio).ao_aplicar, "fechar")

    def test_arquivo_de_inicializacao_precisa_estar_definido(self):
        self.dados.mkdir()
        for conteudo, esperado in (('{"abrir_jogo": "arquivo"}', "nao"),
                                   ('{"abrir_jogo": "arquivo", "arquivo_inicializacao": 3}', "nao"),
                                   ('{"abrir_jogo": "arquivo", "arquivo_inicializacao": "C:/a.bat"}',
                                    "arquivo")):
            with self.subTest(conteudo=conteudo):
                self.config.write_text(conteudo)
                self.assertEqual(ServicoPreferencias(self.repositorio).abrir_jogo, esperado)

    def test_preferencias_sao_lidas_na_proxima_abertura(self):
        servico = ServicoPreferencias(self.repositorio)
        for nome, valor in (("tema", "escuro"), ("verificar_atualizacoes", False),
                            ("ao_aplicar", "fechar")):
            servico.mudar(nome, valor)
        self.assertEqual(self.preferencias(), ("escuro", False, "fechar"))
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
