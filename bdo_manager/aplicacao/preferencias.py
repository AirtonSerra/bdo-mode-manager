"""Preferências do usuário, com valores padrão para o que faltar ou for inválido."""

from ..dominio.textos import IDIOMAS

TEMAS = ("sistema", "claro", "escuro")
_NOMES = ("tema", "idioma", "verificar_atualizacoes", "abrir_launcher", "minimizar_ao_aplicar",
          "minimizar_para_bandeja")


class ServicoPreferencias:
    def __init__(self, configuracao):
        self._configuracao = configuracao
        dados = configuracao.ler()
        self.tema = dados.get("tema") if dados.get("tema") in TEMAS else "sistema"
        self.idioma = dados.get("idioma") if dados.get("idioma") in list(IDIOMAS) else "sistema"
        self.verificar_atualizacoes = self._booleano(dados, "verificar_atualizacoes", True)
        self.abrir_launcher = self._booleano(dados, "abrir_launcher", True)
        self.minimizar_ao_aplicar = self._booleano(dados, "minimizar_ao_aplicar", True)
        self.minimizar_para_bandeja = self._booleano(dados, "minimizar_para_bandeja", False)

    @staticmethod
    def _booleano(dados, nome, padrao):
        return dados[nome] if isinstance(dados.get(nome), bool) else padrao

    def mudar(self, nome, valor):
        if nome not in _NOMES:
            raise ValueError(f"Preferência desconhecida: {nome}")
        setattr(self, nome, valor)
        self._configuracao.salvar(**{nome: valor})
