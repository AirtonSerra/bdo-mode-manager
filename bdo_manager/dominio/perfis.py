"""Perfis DXVK: nomes, ordem, leitura da configuração e identificação do perfil em uso."""

from typing import NamedTuple, Optional

from .textos import tr

ORIGINAL = "Original"  # Ausência de DXVK; não é uma pasta em game_modes.
ARQUIVO_PERFIL = "dxvk.conf"
_NOMES = {"batata": "Batata", "semi batata": "Semi Batata", "normal": "DXVK - Normal"}
_ORDEM = {nome: posicao for posicao, nome in enumerate(_NOMES)}


class Deteccao(NamedTuple):
    nome: Optional[str]
    situacao: str


def eh_original(nome):
    return nome.casefold() == ORIGINAL.casefold()


def nome_exibicao(nome):
    """Só os perfis do app são traduzidos; os do usuário aparecem como ele os nomeou."""
    return tr(_NOMES[nome.casefold()]) if nome.casefold() in _NOMES else nome


def ordenar_perfis(nomes):
    return sorted(nomes, key=lambda nome: (_ORDEM.get(nome.casefold(), len(_ORDEM)), nome.casefold()))


def interpretar_configuracao(linhas):
    """Opções ativas de um dxvk.conf, ou None se o arquivo for inválido ou ambíguo."""
    configuracao = {}
    for linha in linhas:
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        chave, separador, valor = linha.partition("=")
        chave, valor = chave.strip(), valor.strip()
        if not separador or not chave or not valor:
            return None
        # Textos permanecem sensíveis a maiúsculas; só os literais são normalizados.
        if valor.lower() in {"true", "false", "auto"}:
            valor = valor.lower()
        # Não presume qual definição prevalece em arquivos ambíguos.
        if configuracao.get(chave, valor) != valor:
            return None
        configuracao[chave] = valor
    return configuracao


def identificar_perfil(instalada, perfis):
    """Compara a configuração do jogo com {nome: configuração}, sem escolher entre iguais."""
    if instalada is None:
        return Deteccao(None, tr("Configuração ilegível ou inválida"))
    iguais = [nome for nome, configuracao in perfis.items()
              if configuracao is not None and configuracao == instalada]
    if len(iguais) == 1:
        return Deteccao(iguais[0], tr("Reconhecido"))
    if iguais:
        return Deteccao(None, tr(
            "Perfis equivalentes: {nomes}", nomes=", ".join(map(nome_exibicao, iguais))))
    return Deteccao(None, tr("Configuração personalizada ou desconhecida"))
