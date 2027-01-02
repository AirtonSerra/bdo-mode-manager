import ast
import configparser
from pathlib import Path
import re
import tkinter as tk
import unittest
from unittest.mock import Mock

from bdo_manager.aplicacao.atualizacao import ServicoAtualizacao
from bdo_manager.aplicacao.preferencias import ServicoPreferencias
from bdo_manager.dominio.erros import ErroAtualizacao
from bdo_manager.dominio.perfis import nome_exibicao
from bdo_manager.dominio.textos import IDIOMAS, definir_idioma, idioma_para_windows, tr
from bdo_manager.interface.controlador_atualizacao import ControladorAtualizacao
from bdo_manager.interface.pagina_configuracoes import PaginaConfiguracoes
from bdo_manager.interface.paletas import CLARO
from bdo_manager.interface.recursos import Recursos

RAIZ = Path(__file__).resolve().parents[1]
PACOTE = RAIZ / "bdo_manager"
# Nomes próprios, fontes, chaves internas, reticências de corte e a frase escondida da versão.
SEM_TRADUCAO = {"BDO Mode Manager", "DXVK - Normal", "Volei, BDO e fazer live", "Segoe UI",
                "Segoe UI Semibold", "Segoe UI Symbol", "Segoe MDL2 Assets", "Português", "Español",
                "semi batata", "…"}
ERROS = {"UpdateError", "NeedsInstaller", "ErroAtualizacao", "PrecisaInstalador", "tr"}


def textos_do_codigo():
    """Textos exibidos: todos os das camadas com mensagens e os dos erros da infraestrutura."""
    for camada in ("dominio", "aplicacao", "interface", "infraestrutura"):
        for arquivo in (PACOTE / camada).glob("*.py"):
            if arquivo.name.startswith("textos"):
                continue
            arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
            if camada == "infraestrutura":
                raizes = [argumento for no in ast.walk(arvore) if isinstance(no, ast.Call)
                          and getattr(no.func, "id", "") in ERROS for argumento in no.args]
            else:
                raizes = [arvore]
            docs = {id(no.value) for no in ast.walk(arvore) if isinstance(no, ast.Expr)}
            # Nomes de evento e de opção do Tk e mensagens para programadores não são exibidos.
            docs |= {id(filho) for no in ast.walk(arvore) if isinstance(no, ast.Call)
                     and getattr(no.func, "id", "") == "ValueError" for filho in ast.walk(no)
                     if not any(isinstance(neto, ast.Call) for neto in no.args)}
            for raiz in raizes:
                for no in ast.walk(raiz):
                    if isinstance(no, ast.Constant) and isinstance(no.value, str) and id(no) not in docs:
                        yield arquivo.name, no.value


def parece_frase(texto):
    return bool(re.search(r"[áâãàéêíóôõúçÁÉÍÓÚ…]|[A-Za-z]{2,}.* .*[A-Za-z]{2,}", texto))


class IdiomasTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(definir_idioma, "pt")
        self.traducoes = [idioma for idioma in IDIOMAS.values() if idioma.codigo != "pt"]

    def test_todo_texto_exibido_tem_traducao(self):
        textos = list(textos_do_codigo())
        for idioma in self.traducoes:
            faltam = {(arquivo, texto) for arquivo, texto in textos if parece_frase(texto)
                      and texto not in SEM_TRADUCAO and texto not in idioma.textos}
            self.assertEqual(faltam, set(), idioma.codigo)

    def test_catalogos_nao_tem_sobras_e_sao_equivalentes(self):
        usados = {texto for _, texto in textos_do_codigo()}
        for idioma in self.traducoes:
            with self.subTest(idioma=idioma.codigo):
                self.assertEqual(set(idioma.textos) - usados, set())
                self.assertEqual(set(idioma.textos), set(self.traducoes[0].textos))
                for original, traduzido in idioma.textos.items():
                    self.assertEqual(sorted(re.findall(r"{\w+}", original)),
                                     sorted(re.findall(r"{\w+}", traduzido)), original)

    def test_cada_idioma_tem_bandeira_instalador_e_documentos(self):
        instalador = (RAIZ / "installer/BDO_Mode_Manager.iss").read_text(encoding="utf-8")
        chaves = set()
        for codigo in IDIOMAS:
            with self.subTest(idioma=codigo):
                self.assertTrue((RAIZ / f"assets/idioma-{codigo}.png").is_file())
                self.assertIn(f'Name: "{codigo}"; MessagesFile:', instalador)
                mensagens = configparser.RawConfigParser(delimiters=("=",))
                mensagens.read(RAIZ / f"installer/idiomas/{codigo}.isl", encoding="utf-8-sig")
                mensagens = dict(mensagens["CustomMessages"])
                chaves = chaves or set(mensagens)
                self.assertEqual(set(mensagens), chaves)
                self.assertTrue((RAIZ / "installer" / mensagens["avisoarquivo"]).is_file())
                sufixo = "" if codigo == "pt" else f".{codigo}"
                self.assertTrue((RAIZ / f"README{sufixo}.md").is_file())
        usadas = {nome.lower() for nome in re.findall(r"CustomMessage\('(\w+)'\)|{cm:(\w+)}", instalador)
                  for nome in nome if nome}
        self.assertEqual(usadas, chaves)

    def test_idioma_do_windows_ignora_a_regiao_e_cai_em_ingles(self):
        casos = {0x0416: "pt", 0x0816: "pt", 0x0409: "en", 0x0809: "en",
                 0x040A: "es", 0x0C0A: "es", 0x080A: "es", 0x2C0A: "es", 0x580A: "es",
                 0x0407: "en", 0x0412: "en", 0x0410: "en"}
        for identificador, esperado in casos.items():
            self.assertEqual(idioma_para_windows(identificador & 0x3FF), esperado, hex(identificador))

    def test_perfis_do_usuario_nao_sao_traduzidos(self):
        definir_idioma("en")
        self.assertEqual([nome_exibicao(nome) for nome in ("Batata", "Semi Batata", "Normal", "Perfis")],
                         ["Potato", "Semi Potato", "DXVK - Normal", "Perfis"])

    def test_erros_da_atualizacao_chegam_traduzidos(self):
        releases = Mock()
        releases.check_update.side_effect = ErroAtualizacao("A resposta do GitHub não é válida.")
        definir_idioma("es")
        publicar = Mock()
        ServicoAtualizacao("1.0.0", releases, Mock(), "").executar("consulta", publicar)
        publicar.assert_called_once_with("erro", "La respuesta de GitHub no es válida.")

    def test_mensagem_do_rodape_acompanha_a_troca(self):
        app = Mock()
        controlador = ControladorAtualizacao(app, ServicoAtualizacao("1.0.0", Mock(), Mock(), ""))
        controlador._avisar("Nova versão disponível: {versao}", versao="2.0.0")
        for codigo, texto in (("en", "New version available: 2.0.0"),
                              ("es", "Nueva versión disponible: 2.0.0")):
            definir_idioma(codigo)
            controlador.apresentar()
            self.assertEqual(app.visao.rodape.mostrar.call_args.args[0], texto)

    def test_preferencia_invalida_usa_o_windows(self):
        for valor in ("xx", None, [], 3):
            self.assertEqual(ServicoPreferencias(Mock(ler=lambda v=valor: {"idioma": v})).idioma, "sistema")
        self.assertEqual(ServicoPreferencias(Mock(ler=lambda: {"idioma": "es"})).idioma, "es")

    def test_configuracoes_cabem_na_janela_em_todos_os_idiomas(self):
        raiz = tk.Tk()
        self.addCleanup(raiz.destroy)
        raiz.withdraw()
        recursos = Recursos(raiz, str(RAIZ / "assets"))
        preferencias = ServicoPreferencias(Mock(ler=dict))
        for codigo in IDIOMAS:
            definir_idioma(codigo)
            pagina = PaginaConfiguracoes(raiz, CLARO, recursos, preferencias, Mock(), Mock(), Mock())
            raiz.update_idletasks()
            with self.subTest(idioma=codigo):
                self.assertEqual(set(pagina.escolhas["idioma"]), {"sistema", *IDIOMAS})
                self.assertLessEqual(pagina.winfo_reqwidth(), 466)
                # Espaço da aba em uma tela com 768 px de altura, onde a janela encolhe.
                self.assertLessEqual(pagina.winfo_reqheight(), 444)
                for modo in ("nao", "launcher", "arquivo"):
                    preferencias.abrir_jogo = modo
                    preferencias.arquivo_inicializacao = "C:/" + "W" * 80 + ".bat"
                    pagina.mostrar_escolhas()
                    raiz.update_idletasks()
                    self.assertLessEqual(pagina.winfo_reqwidth(), 466, modo)
                # O caminho completo do arquivo aparece na explicação.
                self.assertIn("W" * 80, pagina.ajuda_abertura.dica.texto)
            pagina.destroy()

    def test_texto_sem_traducao_continua_em_portugues(self):
        definir_idioma("en")
        self.assertEqual(tr("Texto novo {n}", n=1), "Texto novo 1")


if __name__ == "__main__":
    unittest.main()
