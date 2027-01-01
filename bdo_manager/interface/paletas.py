"""Fontes e cores dos temas claro e escuro."""

FONTE = "Segoe UI"
FONTE_FORTE = "Segoe UI Semibold"
FONTE_SIMBOLOS = "Segoe MDL2 Assets"

CLARO = {
    "topo": "#e3e7ee", "topo_ativo": "#c9d0dc", "fundo": "#f3f4f7", "cartao": "#ffffff", "realce": "#e9ecf2",
    "texto": "#181a20", "texto_secundario": "#525866", "borda": "#c9ced8",
    "botao": "#f3f4f7", "botao_ativo": "#e1e5ec", "botao_borda": "#7a8190",
    "botao_inativo_texto": "#6a707d",
    "primario": "#ffc233", "primario_ativo": "#ffae00", "primario_borda": "#9a6200",
    "primario_texto": "#1d1600",
    "destaque": "#a86200", "selo": "#fff2cf", "selo_ativo": "#ffe6a6", "selo_texto": "#6f4200",
    "sucesso": "#0d7038", "erro": "#b3201a", "aviso": "#8a5200",
}
ESCURO = {
    "topo": "#0e0f12", "topo_ativo": "#33363f", "fundo": "#17181c", "cartao": "#212329", "realce": "#2c2f37",
    "texto": "#f3f4f6", "texto_secundario": "#b4b9c4", "borda": "#3a3e48",
    "botao": "#2c2f37", "botao_ativo": "#3b3f4a", "botao_borda": "#767d8c",
    "botao_inativo_texto": "#9298a5",
    "primario": "#ffc233", "primario_ativo": "#ffd262", "primario_borda": "#ffc233",
    "primario_texto": "#1d1600",
    "destaque": "#ffc233", "selo": "#3b3016", "selo_ativo": "#4d3e1b", "selo_texto": "#ffd57a",
    "sucesso": "#5ad08a", "erro": "#ff7b74", "aviso": "#ffc760",
}


def rgb(cor):
    return tuple(int(cor[i:i + 2], 16) for i in (1, 3, 5))


def contraste(cor_a, cor_b):
    """Razão de contraste WCAG entre duas cores #rrggbb."""
    def luminancia(cor):
        canais = [valor / 255 for valor in rgb(cor)]
        canais = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canais]
        return 0.2126 * canais[0] + 0.7152 * canais[1] + 0.0722 * canais[2]
    maior, menor = sorted((luminancia(cor_a), luminancia(cor_b)), reverse=True)
    return (maior + 0.05) / (menor + 0.05)
