"""Validação e busca da pasta do Black Desert nos discos."""

import os
import time


def pasta_valida(pasta):
    if not pasta:
        return False

    pasta = os.path.normpath(pasta)
    pasta_bin64 = os.path.join(pasta, "bin64")

    return (
        os.path.isdir(pasta)
        and os.path.isdir(pasta_bin64)
    )


def procurar_jogo():
    # A busca ampla é limitada para não varrer discos indefinidamente sem o jogo.
    limite = time.monotonic() + 10
    candidatos = []

    pastas_base = [
        os.environ.get("ProgramFiles"),
        os.environ.get("ProgramFiles(x86)"),
        os.environ.get("ProgramData"),
        os.environ.get("LOCALAPPDATA"),
        os.environ.get("APPDATA"),
        os.environ.get("USERPROFILE")
    ]

    nomes = [
        "Black Desert",
        "BlackDesert",
        "Black Desert Online",
        os.path.join("Pearl Abyss", "Black Desert"),
        os.path.join("Pearl Abyss", "BlackDesert"),
        os.path.join("Steam", "steamapps", "common", "Black Desert"),
        os.path.join("Steam", "steamapps", "common", "BlackDesert"),
        # Nome real da pasta na versão Steam do BDO
        os.path.join("Steam", "steamapps", "common", "Black Desert Online")
    ]

    for base in pastas_base:
        if not base:
            continue
        for nome in nomes:
            candidatos.append(os.path.join(base, nome))

    for letra in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        raiz = f"{letra}:\\"
        if not os.path.isdir(raiz):
            continue

        candidatos.extend([
            os.path.join(raiz, "BlackDesert"),
            os.path.join(raiz, "Black Desert"),
            os.path.join(raiz, "Black Desert Online"),
            os.path.join(raiz, "Jogos", "BlackDesert"),
            os.path.join(raiz, "Jogos", "Black Desert"),
            os.path.join(raiz, "Jogos", "Black Desert Online"),
            os.path.join(raiz, "Games", "BlackDesert"),
            os.path.join(raiz, "Games", "Black Desert"),
            os.path.join(raiz, "Games", "Black Desert Online"),
            os.path.join(raiz, "Program Files", "BlackDesert"),
            os.path.join(raiz, "Program Files", "Black Desert"),
            os.path.join(raiz, "Program Files", "Black Desert Online"),
            os.path.join(raiz, "Program Files (x86)", "BlackDesert"),
            os.path.join(raiz, "Program Files (x86)", "Black Desert"),
            os.path.join(raiz, "Program Files (x86)", "Black Desert Online"),
            # Bibliotecas Steam em outras unidades (padrão mais comum na versão Steam)
            os.path.join(raiz, "Steam", "steamapps", "common", "Black Desert"),
            os.path.join(raiz, "Steam", "steamapps", "common", "BlackDesert"),
            os.path.join(raiz, "Steam", "steamapps", "common", "Black Desert Online"),
            os.path.join(raiz, "SteamLibrary", "steamapps", "common", "Black Desert"),
            os.path.join(raiz, "SteamLibrary", "steamapps", "common", "BlackDesert"),
            os.path.join(raiz, "SteamLibrary", "steamapps", "common", "Black Desert Online")
        ])

    vistos = set()
    candidatos_unicos = []

    for candidato in candidatos:
        candidato = os.path.normpath(candidato)
        chave = candidato.lower()
        if chave not in vistos:
            vistos.add(chave)
            candidatos_unicos.append(candidato)

    for candidato in candidatos_unicos:
        if time.monotonic() >= limite:
            return ""
        if pasta_valida(candidato):
            return candidato

    nomes_alvo = {"blackdesert", "black desert", "black desert online"}
    ignorar = {
        "$recycle.bin",
        "system volume information",
        "windows",
        "programdata",
        "appdata"
    }

    for letra in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        raiz = f"{letra}:\\"
        if not os.path.isdir(raiz):
            continue

        try:
            for pasta_atual, diretorios, arquivos in os.walk(
                raiz,
                topdown=True,
                onerror=lambda erro: None
            ):
                if time.monotonic() >= limite:
                    return ""
                diretorios[:] = [
                    d for d in diretorios
                    if d.lower() not in ignorar
                ]

                nome = os.path.basename(pasta_atual).lower()
                if nome in nomes_alvo:
                    if pasta_valida(pasta_atual):
                        return os.path.normpath(pasta_atual)

        except (PermissionError, OSError):
            continue

    return ""
