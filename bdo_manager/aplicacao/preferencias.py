"""Preferências do usuário, com valores padrão para o que faltar ou for inválido."""

from ..dominio.textos import IDIOMAS

TEMAS = ("sistema", "claro", "escuro")
AO_APLICAR = ("nada", "minimizar", "fechar")
ABRIR_JOGO = ("nao", "launcher", "arquivo")
_NOMES = ("tema", "idioma", "verificar_atualizacoes", "abrir_jogo", "arquivo_inicializacao",
          "ao_aplicar", "minimizar_para_bandeja")


class ServicoPreferencias:
    def __init__(self, configuracao):
        self._configuracao = configuracao
        dados = configuracao.ler()
        self.tema = dados.get("tema") if dados.get("tema") in TEMAS else "sistema"
        self.idioma = dados.get("idioma") if dados.get("idioma") in list(IDIOMAS) else "sistema"
        self.verificar_atualizacoes = self._booleano(dados, "verificar_atualizacoes", True)
        arquivo = dados.get("arquivo_inicializacao")
        self.arquivo_inicializacao = arquivo if isinstance(arquivo, str) else ""
        self.abrir_jogo = self._ler_abrir_jogo(dados)
        self.ao_aplicar = self._ler_ao_aplicar(dados)
        self.minimizar_para_bandeja = self._booleano(dados, "minimizar_para_bandeja", False)

    def _ler_abrir_jogo(self, dados):
        escolha = dados.get("abrir_jogo")
        if escolha in ABRIR_JOGO and (escolha != "arquivo" or self.arquivo_inicializacao):
            return escolha
        # Na 1.4.0 era ligado ou desligado, e só ficava gravado se o usuário mexesse na opção.
        return "launcher" if dados.get("abrir_launcher") is True else "nao"

    @staticmethod
    def _ler_ao_aplicar(dados):
        if dados.get("ao_aplicar") in AO_APLICAR:
            return dados["ao_aplicar"]
        # Na 1.4.0 era ligado ou desligado, e só ficava gravado se o usuário mexesse na opção.
        return "minimizar" if dados.get("minimizar_ao_aplicar") is True else "nada"

    @staticmethod
    def _booleano(dados, nome, padrao):
        return dados[nome] if isinstance(dados.get(nome), bool) else padrao

    def mudar(self, nome, valor):
        if nome not in _NOMES:
            raise ValueError(f"Preferência desconhecida: {nome}")
        setattr(self, nome, valor)
        self._configuracao.salvar(**{nome: valor})
