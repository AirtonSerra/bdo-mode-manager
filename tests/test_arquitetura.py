"""Protege as regras de dependência descritas em CLAUDE.md."""

import ast
from pathlib import Path
import unittest

PACOTE = Path(__file__).resolve().parents[1] / "bdo_manager"
PROIBIDO = {
    "dominio": {"aplicacao", "infraestrutura", "interface", "aplicativo"},
    "aplicacao": {"infraestrutura", "interface", "aplicativo"},
    "infraestrutura": {"aplicacao", "interface", "aplicativo"},
    "interface": {"infraestrutura", "aplicativo"},
}
# Camadas internas não conhecem o sistema operacional, a rede nem o Tk.
DETALHES = {"tkinter", "ctypes", "winreg", "subprocess", "urllib", "os", "pathlib", "shutil"}
LIMITE_LINHAS = 450


def importacoes(arquivo):
    """Nomes de topo externos e camadas do pacote importados, mesmo dentro de funções."""
    for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            for nome in no.names:
                yield from nome.name.split(".")[:2]
        elif isinstance(no, ast.ImportFrom):
            partes = (no.module or "").split(".")
            if no.level == 2 and not no.module:
                partes = [nome.name for nome in no.names]
            yield from partes[:2]


class ArquiteturaTests(unittest.TestCase):
    def test_dependencias_apontam_para_dentro(self):
        for camada, proibidas in PROIBIDO.items():
            arquivos = list((PACOTE / camada).rglob("*.py"))
            self.assertTrue(arquivos)
            for arquivo in arquivos:
                usadas = set(importacoes(arquivo))
                if camada in ("dominio", "aplicacao"):
                    proibidas = proibidas | DETALHES
                elif camada == "infraestrutura":
                    proibidas = proibidas | {"tkinter"}
                with self.subTest(arquivo=arquivo.name):
                    self.assertEqual(usadas & proibidas, set())

    def test_modulos_nao_voltam_a_crescer(self):
        for arquivo in PACOTE.rglob("*.py"):
            with self.subTest(arquivo=arquivo.name):
                linhas = len(arquivo.read_text(encoding="utf-8").splitlines())
                self.assertLessEqual(linhas, LIMITE_LINHAS, "Divida o módulo por responsabilidade.")


if __name__ == "__main__":
    unittest.main()
