"""Qual instalação do Black Desert o app usa."""


class ServicoJogo:
    def __init__(self, configuracao, pasta_valida, procurar):
        self._configuracao, self._procurar = configuracao, procurar
        self.pasta_valida = pasta_valida
        self.pasta = ""
        self.buscando = False

    @property
    def encontrado(self):
        return bool(self.pasta) and self.pasta_valida(self.pasta)

    def pasta_salva(self):
        """Pasta da última sessão, ou vazio se ela não serve mais."""
        pasta = self._configuracao.pasta_jogo()
        return pasta if pasta and self.pasta_valida(pasta) else ""

    def localizar(self):
        """Pode varrer discos: execute fora da thread da interface. Não altera o estado."""
        return self.pasta_salva() or self._procurar()

    def definir(self, pasta):
        self.buscando = False
        self.pasta = pasta
        if pasta:
            self._configuracao.salvar(pasta_bdo=pasta)
