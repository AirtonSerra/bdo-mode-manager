from pathlib import Path
import subprocess
import sys
import unittest
import uuid

from bdo_manager.infraestrutura.instancia_unica import adquirir_instancia_unica, liberar_instancia_unica

RAIZ = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == "win32", "Mutex nativo do Windows")
class InstanciaUnicaTests(unittest.TestCase):
    def setUp(self):
        self.nome = "Local\\BDOModeManager.Test." + uuid.uuid4().hex
        self.adquirir, self.liberar = adquirir_instancia_unica, liberar_instancia_unica

    def test_segunda_instancia_bloqueada(self):
        handle = self.adquirir(self.nome)
        try:
            self.assertIsNotNone(handle)
            self.assertIsNone(self.adquirir(self.nome))
        finally:
            self.liberar(handle)

    def test_reabrir_depois_de_fechar(self):
        primeiro = self.adquirir(self.nome)
        self.liberar(primeiro)
        segundo = self.adquirir(self.nome)
        try:
            self.assertIsNotNone(segundo)
        finally:
            self.liberar(segundo)

    def test_bloqueio_entre_processos(self):
        codigo = (
            "import sys; from bdo_manager.infraestrutura import instancia_unica as i; "
            "h=i.adquirir_instancia_unica(sys.argv[1]); "
            "print('ready',flush=True); input(); i.liberar_instancia_unica(h)"
        )
        processo = subprocess.Popen(
            [sys.executable, "-c", codigo, self.nome], cwd=RAIZ,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True,
        )
        try:
            self.assertEqual(processo.stdout.readline().strip(), "ready")
            self.assertIsNone(self.adquirir(self.nome))
            processo.communicate("\n", timeout=5)
            self.assertEqual(processo.returncode, 0)
            handle = self.adquirir(self.nome)
            try:
                self.assertIsNotNone(handle)
            finally:
                self.liberar(handle)
        finally:
            if processo.poll() is None:
                processo.kill()
            processo.communicate()


if __name__ == "__main__":
    unittest.main()
