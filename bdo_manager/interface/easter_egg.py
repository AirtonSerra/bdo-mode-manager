"""Interação escondida no número da versão."""

import colorsys


class VersaoEasterEgg:
    """Cliques repetidos na versão animam as cores do rodapé."""

    def __init__(self, versao, frase, cores, escuro):
        self.cor, self.escuro = cores["texto_secundario"], escuro
        self.versao = versao
        self.frase = frase
        self.texto_original = versao.cget("text")
        self.cliques = 0
        self.tom = 0.0
        self.animacao = None
        self.expiracao = None
        self.contagem = None
        versao.bind("<Button-1>", self.clicar)
        versao.bind("<Destroy>", self.limpar)

    def clicar(self, evento=None):
        if self.contagem is not None:
            self.versao.after_cancel(self.contagem)
        self.cliques += 1
        self.contagem = self.versao.after(900, self.zerar_cliques)
        if self.cliques in (3, 20):
            if self.cliques == 20:
                self.versao.config(text="Volei, BDO e fazer live")
            if self.expiracao is not None:
                self.versao.after_cancel(self.expiracao)
            self.expiracao = self.versao.after(8000, self.restaurar)
            if self.animacao is None:
                self.animar()
        if self.cliques >= 20:
            self.cliques = 0

    def zerar_cliques(self):
        self.cliques = 0
        self.contagem = None

    def animar(self):
        rgb = colorsys.hsv_to_rgb(self.tom, 0.8, 1.0 if self.escuro else 0.7)
        cor = "#" + "".join(f"{round(canal * 255):02x}" for canal in rgb)
        self.versao.config(fg=cor)
        self.frase.config(fg=cor)
        self.tom = (self.tom + 0.025) % 1.0
        self.animacao = self.versao.after(70, self.animar)

    def limpar(self, evento=None):
        for nome in ("animacao", "expiracao", "contagem"):
            timer = getattr(self, nome)
            if timer is not None:
                self.versao.after_cancel(timer)
                setattr(self, nome, None)

    def restaurar(self):
        self.limpar()
        self.cliques = 0
        self.versao.config(text=self.texto_original, fg=self.cor)
        self.frase.config(text="", fg=self.cor)
