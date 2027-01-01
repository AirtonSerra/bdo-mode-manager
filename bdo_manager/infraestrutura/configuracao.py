"""config.json do usuário."""

import json
import os


class RepositorioConfiguracao:
    def __init__(self, pasta_dados, pasta_legada):
        self._pasta = pasta_dados
        self._arquivo = os.path.join(pasta_dados, "config.json")
        # Distribuições antigas guardavam o arquivo ao lado do app.
        self._arquivo_legado = os.path.join(pasta_legada, "config.json")

    @staticmethod
    def _carregar(arquivo):
        try:
            with open(arquivo, "r", encoding="utf-8") as origem:
                dados = json.load(origem)
            return dados if isinstance(dados, dict) else {}
        except (OSError, ValueError):
            return {}

    def ler(self):
        return self._carregar(self._arquivo)

    def salvar(self, **alteracoes):
        """Atualiza somente os campos informados, preservando as demais configurações."""
        try:
            dados = {**self.ler(), **alteracoes}
            os.makedirs(self._pasta, exist_ok=True)
            with open(self._arquivo, "w", encoding="utf-8") as destino:
                json.dump(dados, destino, ensure_ascii=False, indent=2)
        except OSError:
            pass  # Uma pasta somente leitura não deve impedir o uso do app.

    def pasta_jogo(self):
        """Pasta salva do jogo; migra a configuração antiga quando não há uma atual."""
        if os.path.exists(self._arquivo):
            pasta = self.ler().get("pasta_bdo", "")
            return pasta if isinstance(pasta, str) else ""
        pasta = self._carregar(self._arquivo_legado).get("pasta_bdo", "")
        if not isinstance(pasta, str):
            return ""
        if pasta:
            self.salvar(pasta_bdo=pasta)
        return pasta
