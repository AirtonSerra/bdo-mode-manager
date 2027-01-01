import tkinter as tk
import unittest

from bdo_manager.interface import componentes, desenho, paletas


class PaletaTests(unittest.TestCase):
    def test_textos_legiveis_nos_dois_temas(self):
        pares = [(texto, fundo) for texto in ("texto", "texto_secundario") for fundo in
                 ("topo", "fundo", "cartao", "realce")]
        pares += [("texto", "botao"), ("texto", "botao_ativo"), ("botao_inativo_texto", "botao"),
                  ("primario_texto", "primario"), ("primario_texto", "primario_ativo"),
                  ("selo_texto", "selo"), ("selo_texto", "selo_ativo")]
        pares += [(texto, fundo) for texto in ("sucesso", "erro", "aviso") for fundo in
                  ("fundo", "cartao")]
        self.verificar(pares, 4.5)

    def test_contornos_visiveis_nos_dois_temas(self):
        self.verificar([(borda, fundo) for borda in ("botao_borda", "primario_borda", "destaque")
                        for fundo in ("topo", "fundo", "cartao")], 3)

    def verificar(self, pares, minimo):
        for nome, cores in (("claro", paletas.CLARO), ("escuro", paletas.ESCURO)):
            for frente, fundo in pares:
                with self.subTest(tema=nome, frente=frente, fundo=fundo):
                    self.assertGreaterEqual(paletas.contraste(cores[frente], cores[fundo]), minimo)

    def test_temas_definem_as_mesmas_cores(self):
        self.assertEqual(paletas.CLARO.keys(), paletas.ESCURO.keys())


class DesenhoTests(unittest.TestCase):
    def test_retangulo_tem_tamanho_cores_e_simetria(self):
        for largura, altura in ((40, 20), (41, 21), (8, 8), (5, 5)):
            with self.subTest(largura=largura, altura=altura):
                dados = desenho.retangulo_ppm(largura, altura, 8, "#ffffff", "#ff0000", "#000000")
                cabecalho = b"P6 %d %d 255\n" % (largura, altura)
                self.assertTrue(dados.startswith(cabecalho))
                pixels = dados[len(cabecalho):]
                self.assertEqual(len(pixels), largura * altura * 3)
                linhas = [pixels[i:i + largura * 3] for i in range(0, len(pixels), largura * 3)]
                self.assertEqual(linhas, linhas[::-1])
        dados = desenho.retangulo_ppm(40, 20, 8, "#ffffff", "#ff0000", "#000000")
        pixels = dados[-40 * 20 * 3:]
        centro = (10 * 40 + 20) * 3
        self.assertEqual(pixels[:3], b"\0\0\0")
        self.assertEqual(pixels[centro:centro + 3], b"\xff\xff\xff")

    def test_realce_do_mouse_no_topo_e_perceptivel(self):
        for cores in (paletas.CLARO, paletas.ESCURO):
            self.assertGreaterEqual(paletas.contraste(cores["topo_ativo"], cores["topo"]), 1.2)
            self.assertGreaterEqual(paletas.contraste(cores["texto"], cores["topo_ativo"]), 4.5)

    def test_aba_ativa_emenda_no_painel_e_inativa_tem_linha(self):
        for ativa, esperado in ((True, b"\xff\xff\xff"), (False, b"\x00\x00\xff")):
            dados = desenho.aba_ppm(60, 38, ativa, "#ffffff", "#ff0000", "#0000ff", "#000000")
            cabecalho = b"P6 60 38 255\n"
            self.assertEqual(len(dados), len(cabecalho) + 60 * 38 * 3)
            ultima = dados[-60 * 3:]
            self.assertEqual(ultima[30 * 3:31 * 3], esperado)

    def test_caminho_longo_preserva_inicio_e_fim(self):
        caminho = "C:\\Program Files (x86)\\Steam\\steamapps\\common\\Black Desert Online"
        curto = componentes.encurtar_meio(caminho, len, 30)
        self.assertEqual(len(curto), 30)
        self.assertTrue(curto.startswith("C:\\"))
        self.assertTrue(curto.endswith("Black Desert Online"))
        self.assertEqual(componentes.encurtar_meio("C:\\BDO", len, 30), "C:\\BDO")


class BotaoTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.root.withdraw()

    def test_texto_estado_e_acao(self):
        chamadas = []
        botao = componentes.Botao(self.root, paletas.CLARO, text="Aplicar", state="disabled",
                             command=lambda: chamadas.append(1))
        largura = botao.winfo_reqwidth()
        botao.invoke()
        self.assertEqual(chamadas, [])
        self.assertEqual(botao.cget("state"), "disabled")
        self.assertFalse(int(botao.cget("takefocus")))
        botao.config(text="Atualizar para 10.20.30", state="normal")
        self.root.update_idletasks()
        self.assertGreater(botao.winfo_reqwidth(), largura)
        self.assertTrue(int(botao.cget("takefocus")))
        botao.estilo("primario")
        self.assertEqual(str(botao.cget("fg")), paletas.CLARO["primario_texto"])
        botao.invoke()
        self.assertEqual(chamadas, [1])


class InterruptorTests(unittest.TestCase):
    def test_alterna_e_informa_o_valor(self):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        valores = []
        interruptor = componentes.Interruptor(root, paletas.ESCURO, True, valores.append)
        interruptor.invoke()
        interruptor.invoke()
        self.assertEqual(valores, [False, True])


class SimboloTests(unittest.TestCase):
    def test_simbolo_e_suavizado_sem_alterar_o_resto_da_imagem(self):
        base = desenho.retangulo_ppm(40, 20, 8, "#ffffff", "#ffffff", "#ffffff")
        for nome in desenho.SIMBOLOS:
            dados = desenho.com_simbolo(base, 40, nome, 12, 4, 4, "#000000")
            self.assertEqual(len(dados), len(base))
            inicio = len(b"P6 40 20 255\n")
            tons = {(x, y): dados[inicio + (y * 40 + x) * 3] for y in range(20) for x in range(40)}
            self.assertIn(0, tons.values())
            self.assertTrue(any(0 < tom < 255 for tom in tons.values()))
            self.assertTrue(all(tom == 255 for (x, y), tom in tons.items()
                                if not (4 <= x < 16 and 4 <= y < 16)))

    def test_botao_mostra_e_retira_o_simbolo_sem_mudar_o_texto(self):
        raiz = tk.Tk()
        self.addCleanup(raiz.destroy)
        raiz.withdraw()
        botao = componentes.Botao(raiz, paletas.CLARO, text="Ativo")
        largura = botao.winfo_reqwidth()
        botao.config(simbolo="certo")
        self.assertEqual(botao.cget("text"), "Ativo")
        self.assertGreater(botao.winfo_reqwidth(), largura)
        botao.config(simbolo=None)
        self.assertEqual(botao.winfo_reqwidth(), largura)


if __name__ == "__main__":
    unittest.main()
