import os
import sys
import ctypes
from ctypes import wintypes
import json
import shutil
import tkinter as tk
from tkinter import filedialog
import winreg
import atexit
import time
import subprocess
import uuid
import threading
import queue
import colorsys
from tkinter import ttk
from game_installation import apply_profile, remove_dxvk, cleanup_for_uninstall
import app_update


def adquirir_instancia_unica(nome="Local\\BDOModeManager.SingleInstance"):
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    ctypes.set_last_error(0)
    handle = kernel32.CreateMutexW(None, False, nome)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        liberar_instancia_unica(handle)
        return None
    return handle


def liberar_instancia_unica(handle):
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.CloseHandle(handle)


def ativar_janela_existente(titulo="BDO Mode Manager"):
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.AllowSetForegroundWindow.argtypes = [wintypes.DWORD]
    user32.AllowSetForegroundWindow.restype = wintypes.BOOL
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.PostMessageW.restype = wintypes.BOOL
    user32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindowAsync.restype = wintypes.BOOL
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    # Dá tempo para a primeira abertura criar a janela em cliques consecutivos.
    for _ in range(30):
        hwnd = user32.FindWindowW(None, titulo)
        if hwnd:
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            user32.AllowSetForegroundWindow(pid.value)
            user32.ShowWindowAsync(hwnd, 9)  # SW_RESTORE
            user32.PostMessageW(hwnd, 0x8001, 0, 0)
            user32.SetForegroundWindow(hwnd)
            return True
        time.sleep(0.1)
    return False


_mutex_instancia = adquirir_instancia_unica()
if _mutex_instancia is None:
    if "--uninstall-cleanup" in sys.argv:
        raise SystemExit(3)
    ativar_janela_existente()
    raise SystemExit(0)
atexit.register(liberar_instancia_unica, _mutex_instancia)

if "--uninstall-cleanup" in sys.argv:
    raise SystemExit(cleanup_for_uninstall())


# ============================================================
# BDO MODE MANAGER
# ============================================================

NOME_ARQUIVO = "dxvk.conf"

# Pasta onde o script está localizado.
PASTA_PROGRAMA = os.path.dirname(os.path.abspath(__file__))

# Pasta dos modos de jogo
PASTA_MODOS = os.path.join(
    PASTA_PROGRAMA,
    "game_modes"
)

# Pasta bin64 da raiz do programa
PASTA_BIN64_PROGRAMA = os.path.join(
    PASTA_PROGRAMA,
    "bin64"
)

# Caminho do BDO
PASTA_BDO = ""
BUSCA_EM_ANDAMENTO = False

# Arquivo de configuração onde o path do BDO é salvo, para não
# precisar procurar/selecionar de novo a cada abertura.
# Dados do usuário separados dos arquivos instalados, preservados nas atualizações.
PASTA_DADOS = os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local"),
    "BDOModeManager")
ARQUIVO_CONFIG = os.path.join(PASTA_DADOS, "config.json")

try:
    with open(os.path.join(PASTA_PROGRAMA, "VERSION"), encoding="utf-8-sig") as arquivo_versao:
        VERSAO_APLICATIVO = arquivo_versao.read().strip()
    app_update.version_tuple(VERSAO_APLICATIVO)
except (OSError, app_update.UpdateError):
    VERSAO_APLICATIVO = "indisponível"

ESTADO_ATUALIZACAO = {"ocupado": False, "release": None, "download": None}


# ============================================================
# CONFIGURAÇÃO SALVA (PATH DO BDO)
# ============================================================

def carregar_pasta_bdo_salva():
    """
    Lê o path do BDO salvo anteriormente no arquivo de config.
    Retorna string vazia se não existir ou estiver corrompido.
    """
    try:
        caminho = ARQUIVO_CONFIG
        # Compatibilidade com a distribuição antiga, sem sobrescrever dados atuais.
        if not os.path.exists(caminho):
            pasta_antiga = (os.path.dirname(sys.executable)
                            if getattr(sys, "frozen", False) else PASTA_PROGRAMA)
            caminho = os.path.join(pasta_antiga, "config.json")
        with open(caminho, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        pasta = dados.get("pasta_bdo", "")
        if not isinstance(pasta, str):
            return ""
        if caminho != ARQUIVO_CONFIG:
            salvar_pasta_bdo(pasta)
        return pasta
    except (OSError, IOError, ValueError, AttributeError):
        return ""


def salvar_pasta_bdo(pasta):
    """
    Salva o path do BDO nos dados do usuário para a próxima abertura.
    """
    try:
        os.makedirs(PASTA_DADOS, exist_ok=True)
        with open(ARQUIVO_CONFIG, "w", encoding="utf-8") as arquivo:
            json.dump({"pasta_bdo": pasta}, arquivo, ensure_ascii=False, indent=2)
    except (OSError, IOError):
        # Falha ao salvar (ex.: pasta somente leitura) não deve
        # impedir o uso do programa.
        pass


# ============================================================
# TEMA DO WINDOWS
# ============================================================

def windows_usa_tema_escuro():
    """
    Verifica o tema de aplicativos do Windows.

    AppsUseLightTheme:
        0 = modo escuro
        1 = modo claro
    """
    try:
        chave = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        )

        valor, _ = winreg.QueryValueEx(
            chave,
            "AppsUseLightTheme"
        )

        winreg.CloseKey(chave)

        return valor == 0

    except (FileNotFoundError, OSError, PermissionError):
        return False


# ============================================================
# CORES
# ============================================================

TEMA_ESCURO = windows_usa_tema_escuro()

if TEMA_ESCURO:
    COR_FUNDO = "#202020"
    COR_FUNDO_SECUNDARIO = "#252525"
    COR_TEXTO = "#ffffff"
    COR_TEXTO_SECUNDARIO = "#c8c8c8"
    COR_ENTRADA = "#303030"
    COR_BOTAO = "#333333"
    COR_BOTAO_ATIVO = "#444444"
    COR_BOTAO_TEXTO = "#ffffff"
    COR_BORDA = "#444444"
    COR_HOVER_MINIMIZAR = "#0078d4"
else:
    COR_FUNDO = "#f0f0f0"
    COR_FUNDO_SECUNDARIO = "#ffffff"
    COR_TEXTO = "#202020"
    COR_TEXTO_SECUNDARIO = "#555555"
    COR_ENTRADA = "#ffffff"
    COR_BOTAO = "#e5e5e5"
    COR_BOTAO_ATIVO = "#d5d5d5"
    COR_BOTAO_TEXTO = "#202020"
    COR_BORDA = "#cccccc"
    COR_HOVER_MINIMIZAR = "#0078d4"

COR_HOVER_FECHAR = "#c42b1c"


# ============================================================
# CORES DE STATUS
# ============================================================

if TEMA_ESCURO:
    COR_SUCESSO = "#4ade80"
    COR_ERRO = "#ff5555"
else:
    COR_SUCESSO = "#008000"
    COR_ERRO = "#cc0000"


# ============================================================
# VALIDAÇÃO DO BDO
# ============================================================

def bdo_valido(pasta):
    if not pasta:
        return False

    pasta = os.path.normpath(pasta)
    pasta_bin64 = os.path.join(pasta, "bin64")

    return (
        os.path.isdir(pasta)
        and os.path.isdir(pasta_bin64)
    )


def obter_bin64_bdo():
    if not PASTA_BDO:
        return ""

    return os.path.join(PASTA_BDO, "bin64")


# ============================================================
# PROCURA AUTOMÁTICA DO BDO
# ============================================================

def procurar_bdo():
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
        if bdo_valido(candidato):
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
                    if bdo_valido(pasta_atual):
                        return os.path.normpath(pasta_atual)

        except (PermissionError, OSError):
            continue

    return ""


# ============================================================
# SELEÇÃO MANUAL DO BDO
# ============================================================

def selecionar_bdo():
    global PASTA_BDO

    pasta_inicial = PASTA_BDO
    if not pasta_inicial or not os.path.isdir(pasta_inicial):
        pasta_inicial = PASTA_PROGRAMA

    pasta = filedialog.askdirectory(
        title="Selecione a pasta do Black Desert",
        initialdir=pasta_inicial
    )

    if not pasta:
        return

    pasta = os.path.normpath(pasta)

    if not bdo_valido(pasta):
        messagebox.showerror(
            "BDO Mode Manager - Caminho inválido",
            "A pasta selecionada não é uma instalação "
            "válida do Black Desert.\n\n"
            "A pasta precisa conter:\n\n"
            "bin64\n\n"
            f"Pasta selecionada:\n{pasta}"
        )
        return

    PASTA_BDO = pasta
    salvar_pasta_bdo(PASTA_BDO)
    atualizar_status()
    atualizar_modo_instalado()


# ============================================================
# STATUS DO BDO
# ============================================================

def atualizar_status():
    if PASTA_BDO and bdo_valido(PASTA_BDO):
        texto_path.set(PASTA_BDO)
        status_var.set("✓  Black Desert encontrado")
        status_label.config(fg=COR_SUCESSO)
    else:
        texto_path.set("")
        status_var.set("✕  Black Desert não encontrado")
        status_label.config(fg=COR_ERRO)


# ============================================================
# LEITURA DAS CONFIGURAÇÕES DOS PERFIS
# ============================================================

def ler_configuracao_perfil(caminho):
    """Compara opções ativas, preservando diferenças reais de configuração."""
    try:
        with open(caminho, "r", encoding="utf-8-sig") as arquivo:
            configuracao = {}
            for linha in arquivo:
                linha = linha.strip()
                if not linha or linha.startswith("#"):
                    continue
                chave, separador, valor = linha.partition("=")
                chave, valor = chave.strip(), valor.strip()
                if not separador or not chave or not valor:
                    return None
                # Valores de texto permanecem sensíveis a maiúsculas;
                # somente os literais booleanos e Auto são normalizados.
                if valor.lower() in {"true", "false", "auto"}:
                    valor = valor.lower()
                # Não presume qual definição prevalece em arquivos ambíguos.
                if chave in configuracao and configuracao[chave] != valor:
                    return None
                configuracao[chave] = valor
            return configuracao
    except (OSError, UnicodeError):
        return None


# ============================================================
# LISTAR MODOS
# ============================================================

def listar_modos():
    if not os.path.isdir(PASTA_MODOS):
        return []

    modos = []
    try:
        for nome in os.listdir(PASTA_MODOS):
            caminho = os.path.join(PASTA_MODOS, nome)
            if os.path.isdir(caminho):
                modos.append(nome)
    except (PermissionError, OSError):
        return []

    ordem = {"batata": 0, "semi batata": 1, "normal": 2}
    return sorted(modos, key=lambda nome: (ordem.get(nome.casefold(), 3), nome.casefold()))


# ============================================================
# IDENTIFICAR MODO INSTALADO
# ============================================================

def detectar_perfil_instalado():
    """Retorna (nome, situação), sem escolher entre perfis equivalentes."""
    if not PASTA_BDO or not bdo_valido(PASTA_BDO):
        return None, "Jogo não selecionado"

    arquivo_bdo = os.path.join(obter_bin64_bdo(), NOME_ARQUIVO)
    if not os.path.isfile(arquivo_bdo):
        if os.path.lexists(arquivo_bdo):
            return None, "Configuração ilegível ou inválida"
        if not any(os.path.lexists(os.path.join(obter_bin64_bdo(), nome))
                   for nome in listar_dlls_programa()):
            return "Original", "Reconhecido"
        return None, "Sem configuração instalada"

    configuracao_bdo = ler_configuracao_perfil(arquivo_bdo)
    if configuracao_bdo is None:
        return None, "Configuração ilegível ou inválida"

    correspondencias = []
    for modo in listar_modos():
        arquivo_modo = os.path.join(PASTA_MODOS, modo, NOME_ARQUIVO)
        if not os.path.isfile(arquivo_modo):
            continue

        configuracao_modo = ler_configuracao_perfil(arquivo_modo)
        if configuracao_modo is not None and configuracao_modo == configuracao_bdo:
            correspondencias.append(modo)

    if len(correspondencias) == 1:
        return correspondencias[0], "Reconhecido"
    if correspondencias:
        return None, "Perfis equivalentes: " + ", ".join(correspondencias)
    return None, "Configuração personalizada ou desconhecida"


def identificar_modo_instalado():
    return detectar_perfil_instalado()[0]


# ============================================================
# ATUALIZAR LABEL DO MODO
# ============================================================

def atualizar_modo_instalado():
    modo, situacao = detectar_perfil_instalado()

    if modo:
        modo_var.set(f"Perfil identificado: {nome_perfil_exibicao(modo)}")
        modo_label.config(fg=COR_SUCESSO)
    else:
        modo_var.set(situacao)
        modo_label.config(fg=COR_TEXTO_SECUNDARIO)
    criar_botoes_modos()


# ============================================================
# DLLs DO PROGRAMA
# ============================================================

def listar_dlls_programa():
    if not os.path.isdir(PASTA_BIN64_PROGRAMA):
        return []

    try:
        dlls = []
        for nome in os.listdir(PASTA_BIN64_PROGRAMA):
            caminho = os.path.join(PASTA_BIN64_PROGRAMA, nome)
            if os.path.isfile(caminho) and nome.lower().endswith(".dll"):
                dlls.append(nome)
        return sorted(dlls, key=str.lower)
    except (PermissionError, OSError):
        return []


# ============================================================
# VALIDAR BIN64 DO PROGRAMA
# ============================================================

def validar_bin64_programa():
    if not os.path.isdir(PASTA_BIN64_PROGRAMA):
        return (
            False,
            "A pasta bin64 da raiz do programa não foi encontrada.\n\n"
            f"Pasta esperada:\n{PASTA_BIN64_PROGRAMA}"
        )

    dlls = listar_dlls_programa()
    if not dlls:
        return (
            False,
            "A pasta bin64 da raiz do programa não possui nenhuma DLL diretamente nela.\n\n"
            f"Pasta verificada:\n{PASTA_BIN64_PROGRAMA}"
        )

    return (True, "")


# ============================================================
# APLICAR DLLs
# ============================================================

def aplicar_dlls(pasta_bin64_bdo):
    valido, erro = validar_bin64_programa()
    if not valido:
        raise Exception(erro)

    dlls = listar_dlls_programa()
    aplicadas = []
    existentes = []

    for nome_dll in dlls:
        origem = os.path.join(PASTA_BIN64_PROGRAMA, nome_dll)
        destino = os.path.join(pasta_bin64_bdo, nome_dll)

        if not os.path.isfile(origem):
            raise FileNotFoundError(
                "A DLL não foi encontrada.\n\n"
                f"DLL:\n{nome_dll}\n\n"
                f"Caminho esperado:\n{origem}"
            )

        if os.path.isfile(destino):
            existentes.append(nome_dll)
        else:
            shutil.copy2(origem, destino)
            aplicadas.append(nome_dll)

    return (aplicadas, existentes)


# ============================================================
# APLICAR MODO
# ============================================================

def listar_processos_windows():
    """Consulta processos sem encerrar ou modificar nenhum deles."""
    class EntradaProcesso(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260),
        ]
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(EntradaProcesso)]
    kernel32.Process32FirstW.restype = wintypes.BOOL
    kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(EntradaProcesso)]
    kernel32.Process32NextW.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    snapshot = kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
    if snapshot == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        entrada = EntradaProcesso()
        entrada.dwSize = ctypes.sizeof(entrada)
        nomes = set()
        disponivel = kernel32.Process32FirstW(snapshot, ctypes.byref(entrada))
        while disponivel:
            nomes.add(entrada.szExeFile.casefold())
            disponivel = kernel32.Process32NextW(snapshot, ctypes.byref(entrada))
        erro = ctypes.get_last_error()
        if erro != 18:  # ERROR_NO_MORE_FILES: término normal da enumeração.
            raise ctypes.WinError(erro)
        return nomes
    finally:
        kernel32.CloseHandle(snapshot)


def permitir_alteracao_com_jogo_fechado():
    try:
        processos = listar_processos_windows()
    except OSError:
        messagebox.showerror(
            "Não foi possível verificar o jogo",
            "Não foi possível verificar se o Black Desert está aberto.\n\n"
            "Nenhum arquivo foi alterado. Tente novamente antes de continuar.")
        return False
    nomes_jogo = {
        "blackdesert.exe", "blackdesert.bin", "blackdesert64.exe",
        "blackdesert64.bin", "blackdesert32.exe", "blackdesert32.bin",
    }
    if nomes_jogo.intersection(nome.casefold() for nome in processos):
        messagebox.showwarning(
            "Black Desert está aberto",
            "Feche o Black Desert antes de aplicar um perfil ou remover o DXVK.\n\n"
            "Nenhum arquivo foi alterado.")
        return False
    return True


def nome_perfil_exibicao(nome):
    return "DXVK - Normal" if nome.casefold() == "normal" else nome


def dados_visuais_perfil(nome):
    return {
        "batata": ("🥔", "Texturas simplificadas para priorizar o desempenho"),
        "semi batata": (None, "Simplificação mais moderada das texturas, priorizando o desempenho e preservando alguns detalhes"),
        "normal": ("🖼", "Texturas sem simplificação, usando DXVK/Vulkan"),
        "original": (None, "Visual original do BDO, usando DirectX sem DXVK ou simplificação das texturas"),
    }.get(nome.casefold(), ("⚙", "Perfil personalizado do DXVK"))


def criar_icone_perfil(pai, nome, fundo, tamanho=28):
    icone, _ = dados_visuais_perfil(nome)
    fonte = ("Segoe UI", 18, "bold")
    if icone is not None:
        return tk.Label(pai, text=icone, font=fonte,
                        bg=fundo, fg=COR_TEXTO)
    # Preserva o glifo da batata e recorta uma mordida na borda direita.
    desenho = tk.Canvas(pai, width=tamanho, height=tamanho, bg=fundo,
                        highlightthickness=0)
    if nome.casefold() == "original":
        # Black Spirit arredondado, inspirado na referencia, em preto e branco.
        escala = tamanho / 28
        pontos = (14, 2, 20, 3, 23, 8, 25, 17, 25, 22,
                  22, 25, 16, 27, 9, 26, 4, 23, 3, 19, 5, 8, 8, 3)
        desenho.create_polygon(*(valor * escala for valor in pontos), smooth=True,
                               fill="", outline=COR_TEXTO, width=1)
        # Marca angular em espiral na testa, olhos pontuais e boca discreta.
        marca = (14, 3.5, 17.8, 7.3, 14, 11.1, 10.2, 7.3,
                 12.1, 5.4, 14.4, 7.7, 15.3, 6.8, 13, 4.5)
        desenho.create_line(*(valor * escala for valor in marca),
                            fill=COR_TEXTO, width=1.15 * escala,
                            capstyle="butt", joinstyle="miter")
        for x in (9, 19):
            desenho.create_oval((x - 0.8) * escala, 12 * escala,
                                (x + 0.8) * escala, 13.6 * escala,
                                fill=COR_TEXTO, outline="")
        desenho.create_line(13.4 * escala, 15 * escala, 14.6 * escala, 15 * escala,
                            fill=COR_TEXTO, width=escala)
        return desenho
    desenho.create_text(tamanho / 2, tamanho / 2, text="🥔", font=fonte,
                        fill=COR_TEXTO)
    escala = tamanho / 28
    for x, y, raio in ((22, 10, 3.5), (21, 14, 3.5), (22, 18, 3.5)):
        desenho.create_oval((x - raio) * escala, (y - raio) * escala,
                            (x + raio) * escala, (y + raio) * escala,
                            fill=fundo, outline="")
    # Limpa tambem a borda externa entre os recortes para nao deixar restos do glifo.
    limpeza = (23.5, 6.8, 21, 6.8, 19, 8.2, 18.5, 10,
               19.2, 11.1, 17.8, 12.4, 17.5, 14,
               18.4, 15.4, 18.5, 17.3, 19.6, 19.8, 22, 21.3,
               28, 21.3, 28, 6.8)
    desenho.create_polygon(*(valor * escala for valor in limpeza),
                           fill=fundo, outline="")
    # Contornos internos recortados em pequenos arcos, como marcas de dentes.
    for pontos_mordida in (
        (23.5, 6.8, 21, 6.8, 19, 8.2, 18.5, 10,
         19.2, 11.1, 17.8, 12.4, 17.5, 14,
         18.4, 15.4, 18.5, 17.3, 19.6, 19.8, 22, 21.3),
    ):
        desenho.create_line(*(valor * escala for valor in pontos_mordida),
                            fill=COR_TEXTO, width=1.2 * escala,
                            smooth=True, splinesteps=16, capstyle="round")
    return desenho


def exibir_popup(titulo, mensagem, tipo="info", perfil=None):
    """Janela modal independente, com o tema e a barra personalizada do app."""
    fundo, barra, texto = COR_FUNDO, COR_FUNDO_SECUNDARIO, COR_TEXTO
    resultado = False if tipo == "confirmacao" else "ok"
    foco_anterior = janela.focus_get()
    dialogo = tk.Toplevel(janela, bg=fundo)
    dialogo.attributes("-alpha", 0.0)
    dialogo.withdraw()
    dialogo.title(titulo)
    dialogo.transient(janela)
    dialogo.overrideredirect(True)
    dialogo.resizable(False, False)
    dialogo.configure(bg=fundo, highlightbackground=COR_BORDA, highlightthickness=1)

    def fechar(valor=None):
        nonlocal resultado
        if valor is not None:
            resultado = valor
        dialogo.grab_release()
        dialogo.destroy()

    topo = tk.Frame(dialogo, bg=barra, height=34)
    topo.pack(fill="x")
    topo.pack_propagate(False)
    legenda = tk.Label(topo, text=titulo, font=("Segoe UI", 10),
                       bg=barra, fg=texto, anchor="w")
    legenda.pack(side="left", fill="x", expand=True, padx=10)
    fechar_botao = tk.Button(topo, text="×", font=("Segoe UI", 16),
                            bg=barra, fg=texto, activebackground=COR_HOVER_FECHAR,
                            activeforeground="#ffffff", relief="flat", bd=0,
                            width=3, command=fechar)
    fechar_botao.pack(side="right", fill="y")
    fechar_botao.bind("<Enter>", lambda evento: fechar_botao.config(bg=COR_HOVER_FECHAR))
    fechar_botao.bind("<Leave>", lambda evento: fechar_botao.config(bg=barra))
    arraste = [0, 0]

    def iniciar_arraste(evento):
        arraste[:] = [evento.x_root - dialogo.winfo_rootx(), evento.y_root - dialogo.winfo_rooty()]

    def mover(evento):
        x = max(0, evento.x_root - arraste[0])
        y = max(0, evento.y_root - arraste[1])
        dialogo.geometry(f"+{x}+{y}")

    for widget in (topo, legenda):
        widget.bind("<ButtonPress-1>", iniciar_arraste)
        widget.bind("<B1-Motion>", mover)

    conteudo = tk.Frame(dialogo, bg=fundo, padx=24, pady=20)
    conteudo.pack(fill="both", expand=True)
    simbolo, cor = {"sucesso": ("✓", COR_SUCESSO), "erro": ("⊗", COR_ERRO),
                    "aviso": ("⚠", "#f0cb70" if TEMA_ESCURO else "#805500"),
                    "confirmacao": ("⚠", texto)
                    }.get(tipo, ("ⓘ", texto))
    cabecalho = tk.Frame(conteudo, bg=fundo)
    cabecalho.pack(fill="x", pady=(0, 14))
    tk.Label(cabecalho, text=simbolo, font=("Segoe UI Symbol", 18),
             bg=fundo, fg=cor).pack(side="left", padx=(0, 10))
    tk.Label(cabecalho, text=titulo, font=("Segoe UI", 12, "bold"),
             bg=fundo, fg=cor, wraplength=380, justify="left").pack(side="left")
    if perfil is not None:
        linha_perfil = tk.Frame(conteudo, bg=fundo)
        linha_perfil.pack(fill="x", pady=(0, 12))
        criar_icone_perfil(linha_perfil, perfil, fundo).pack(side="left")
        tk.Label(linha_perfil, text=f"Perfil: {nome_perfil_exibicao(perfil)}", font=("Segoe UI", 11),
                 fg=texto, bg=fundo).pack(side="left", padx=(8, 0))
    # Mensagens longas continuam acessiveis sem ultrapassar a altura da tela.
    largura = min(420, max(220, janela.winfo_screenwidth() - 100))
    import textwrap
    linhas = sum(max(1, len(textwrap.wrap(linha, width=48))) for linha in mensagem.split("\n"))
    limite_linhas = max(3, min(16, (min(janela.winfo_screenheight(), janela.winfo_height()) - 280) // 22))
    if linhas > limite_linhas:
        area = tk.Frame(conteudo, bg=fundo)
        area.pack(fill="both", expand=True, pady=(0, 20))
        corpo = tk.Text(area, width=48, height=limite_linhas, wrap="word",
                        font=("Segoe UI", 10), bg=fundo, fg=texto, relief="flat",
                        highlightthickness=0, selectbackground=COR_BOTAO_ATIVO,
                        selectforeground=texto)
        rolagem = tk.Scrollbar(area, command=corpo.yview, bg=barra, troughcolor=fundo)
        corpo.configure(yscrollcommand=rolagem.set)
        rolagem.pack(side="right", fill="y")
        corpo.pack(side="left", fill="both", expand=True)
        corpo.insert("1.0", mensagem)
        corpo.configure(state="disabled")
    else:
        tk.Label(conteudo, text=mensagem, font=("Segoe UI", 11), fg=texto, bg=fundo,
                 justify="left", wraplength=largura).pack(anchor="w", pady=(0, 20))
    botoes = tk.Frame(conteudo, bg=fundo)
    botoes.pack(fill="x")

    def botao(texto_botao, valor):
        controle = tk.Button(botoes, text=texto_botao, command=lambda: fechar(valor),
                             font=("Segoe UI", 10), bg=COR_BOTAO, fg=COR_BOTAO_TEXTO,
                             activebackground=COR_BOTAO_ATIVO, activeforeground=texto,
                             relief="flat", bd=0, padx=18, pady=7, cursor="hand2")
        controle.pack(side="right", padx=(8, 0))
        return controle

    if tipo == "confirmacao":
        foco = botao("Não", False)
        botao("Sim", True)
    else:
        foco = botao("OK", "ok")
    def tecla_confirmar(evento):
        (evento.widget if isinstance(evento.widget, tk.Button) else foco).invoke()
        return "break"

    def tecla_fechar(evento):
        fechar()
        return "break"

    controles = []

    def proximo_controle(evento, direcao):
        indice = controles.index(evento.widget) if evento.widget in controles else 0
        controles[(indice + direcao) % len(controles)].focus_set()
        return "break"

    def vincular_teclas(widget):
        if isinstance(widget, (tk.Button, tk.Text)):
            controles.append(widget)
        widget.bind("<Return>", tecla_confirmar)
        widget.bind("<Escape>", tecla_fechar)
        widget.bind("<Alt-F4>", tecla_fechar)
        widget.bind("<Tab>", lambda evento: proximo_controle(evento, 1))
        widget.bind("<Shift-Tab>", lambda evento: proximo_controle(evento, -1))
        widget.bind("<ISO_Left_Tab>", lambda evento: proximo_controle(evento, -1))
        for filho in widget.winfo_children():
            vincular_teclas(filho)

    vincular_teclas(dialogo)
    dialogo.protocol("WM_DELETE_WINDOW", fechar)
    dialogo.update_idletasks()
    x = janela.winfo_rootx() + (janela.winfo_width() - dialogo.winfo_reqwidth()) // 2
    y = janela.winfo_rooty() + (janela.winfo_height() - dialogo.winfo_reqheight()) // 2
    x = max(0, min(x, janela.winfo_screenwidth() - dialogo.winfo_reqwidth()))
    y = max(0, min(y, janela.winfo_screenheight() - dialogo.winfo_reqheight() - 40))
    dialogo.geometry(f"+{x}+{y}")
    dialogo.deiconify()
    dialogo.wait_visibility()
    dialogo.update_idletasks()
    dialogo.attributes("-alpha", 1.0)
    dialogo.lift()
    dialogo.grab_set()
    foco.focus_set()
    janela.wait_window(dialogo)
    if foco_anterior is not None and foco_anterior.winfo_exists():
        foco_anterior.focus_set()
    else:
        janela.focus_set()
    return resultado


class DialogosApp:
    @staticmethod
    def showinfo(titulo, mensagem):
        return exibir_popup(titulo, mensagem)

    @staticmethod
    def showerror(titulo, mensagem):
        return exibir_popup(titulo, mensagem, "erro")

    @staticmethod
    def showwarning(titulo, mensagem):
        return exibir_popup(titulo, mensagem, "aviso")

    @staticmethod
    def askyesno(titulo, mensagem):
        return exibir_popup(titulo, mensagem, "confirmacao")


messagebox = DialogosApp()


def mostrar_sucesso_perfil(nome_modo):
    exibir_popup("Perfil aplicado com sucesso", "Você já pode abrir o Black Desert.",
                 "sucesso", perfil=nome_modo)


def executar_tarefa_atualizacao(tipo, resultados):
    """A thread de trabalho faz I/O e publica resultados; nunca acessa widgets."""
    try:
        if tipo == "consulta":
            resultado = app_update.check_update(VERSAO_APLICATIVO)
        elif tipo == "download":
            resultado = app_update.download_update(
                ESTADO_ATUALIZACAO["release"], PASTA_DADOS,
                progress=lambda valor: resultados.put(("progresso", valor)))
        else:
            destino = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else None
            app_update.launch_installer(ESTADO_ATUALIZACAO["download"], destino)
            resultado = None
        resultados.put(("concluido", resultado))
    except Exception as erro:
        mensagem = str(erro) if isinstance(erro, app_update.UpdateError) else (
            "Não foi possível concluir a atualização. Verifique a conexão e tente novamente.")
        resultados.put(("erro", mensagem))


def texto_botao_atualizacao():
    release = ESTADO_ATUALIZACAO["release"]
    if ESTADO_ATUALIZACAO["download"] is not None:
        return "Instalar atualização"
    if release is not None:
        return f"Atualizar para {release.version}"
    return "Verificar atualização"


def atualizar_visual_botao_atualizacao():
    disponivel = ESTADO_ATUALIZACAO["release"] is not None
    fundo = ("#4ade80" if TEMA_ESCURO else "#16733c") if disponivel else COR_BOTAO
    texto = "#000000" if disponivel else COR_TEXTO
    hover = ("#86efac" if TEMA_ESCURO else "#115e30") if disponivel else COR_BOTAO_ATIVO
    botao_atualizar.config(
        text=texto_botao_atualizacao(), bg=fundo, fg=texto,
        activebackground=hover, activeforeground=texto, disabledforeground=texto,
        font=("Segoe UI", 9, "bold" if disponivel else "normal"),
        highlightbackground=COR_SUCESSO if disponivel else COR_BORDA,
        highlightcolor=COR_SUCESSO if disponivel else COR_BORDA,
        highlightthickness=1)


def acompanhar_atualizacao(tipo, resultados, manual):
    # Nao fecha o app nem abre outro modal durante uma confirmacao em andamento.
    if janela.grab_current() is not None:
        janela.after(100, acompanhar_atualizacao, tipo, resultados, manual)
        return
    while True:
        try:
            evento, valor = resultados.get_nowait()
        except queue.Empty:
            janela.after(100, acompanhar_atualizacao, tipo, resultados, manual)
            return
        if evento == "progresso":
            atualizacao_var.set(f"Baixando atualização… {valor}%")
            continue
        break
    ESTADO_ATUALIZACAO["ocupado"] = False
    botao_atualizar.config(state="normal")
    if evento == "erro":
        if tipo == "instalacao":
            # O arquivo pode ter sido removido ou modificado: a nova tentativa baixa de novo.
            ESTADO_ATUALIZACAO["download"] = None
        atualizacao_var.set("Não foi possível atualizar. Tente novamente.")
        atualizar_visual_botao_atualizacao()
        if manual:
            messagebox.showerror("Atualização não concluída", valor)
        return
    if tipo == "consulta":
        ESTADO_ATUALIZACAO["release"] = valor
        atualizacao_var.set(f"Nova versão disponível: {valor.version}" if valor else "Você está na versão mais recente.")
        atualizar_visual_botao_atualizacao()
        if manual and valor is None:
            messagebox.showinfo("Aplicativo atualizado", "Você já está usando a versão mais recente disponível.")
    elif tipo == "download":
        ESTADO_ATUALIZACAO["download"] = valor
        iniciar_tarefa_atualizacao("instalacao", True)
    else:
        # O Windows aceitou a abertura; o instalador assume o restante da instalacao.
        fechar_janela()


def iniciar_tarefa_atualizacao(tipo, manual):
    if ESTADO_ATUALIZACAO["ocupado"]:
        return
    ESTADO_ATUALIZACAO["ocupado"] = True
    botao_atualizar.config(state="disabled")
    atualizacao_var.set({"consulta": "Verificando atualizações…", "download": "Baixando atualização…",
                        "instalacao": "Abrindo instalador…"}[tipo])
    resultados = queue.Queue()
    threading.Thread(target=executar_tarefa_atualizacao,
                     args=(tipo, resultados), daemon=True).start()
    janela.after(100, acompanhar_atualizacao, tipo, resultados, manual)


class VersaoEasterEgg:
    def __init__(self, versao, frase):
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
        rgb = colorsys.hsv_to_rgb(self.tom, 0.8, 1.0 if TEMA_ESCURO else 0.7)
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
        self.versao.config(text=self.texto_original, fg=COR_TEXTO_SECUNDARIO)
        self.frase.config(text="", fg=COR_TEXTO_SECUNDARIO)


def verificar_atualizacao_automatica():
    if VERSAO_APLICATIVO != "indisponível":
        iniciar_tarefa_atualizacao("consulta", False)


def acionar_atualizacao():
    if ESTADO_ATUALIZACAO["ocupado"]:
        return
    if VERSAO_APLICATIVO == "indisponível":
        messagebox.showerror("Versão indisponível", "Reinstale o gerenciador para recuperar a identificação da versão.")
        return
    if ESTADO_ATUALIZACAO["download"] is not None:
        iniciar_tarefa_atualizacao("instalacao", True)
    elif ESTADO_ATUALIZACAO["release"] is not None:
        versao = ESTADO_ATUALIZACAO["release"].version
        if messagebox.askyesno("Atualizar aplicativo",
                              f"Deseja baixar e instalar a versão {versao}?\n\n"
                              "O gerenciador será fechado quando o instalador abrir. "
                              "Suas configurações serão preservadas. Conclua a atualização "
                              "no assistente e autorize o Windows quando solicitado."):
            iniciar_tarefa_atualizacao("download", True)
    else:
        iniciar_tarefa_atualizacao("consulta", True)


def aplicar_perfil_gerenciado(pasta_bin64, arquivo_origem):
    return apply_profile(pasta_bin64, arquivo_origem, PASTA_BIN64_PROGRAMA)


def remover_perfil_gerenciado(pasta_bin64):
    return remove_dxvk(pasta_bin64)


def trocar_modo(nome_modo):
    if nome_modo.casefold() == "original":
        desinstalar()
        return
    try:
        if not PASTA_BDO:
            raise Exception(
                "A pasta do Black Desert não foi definida.\n\n"
                "Selecione a pasta do BDO antes de aplicar um modo de jogo."
            )

        if not bdo_valido(PASTA_BDO):
            raise Exception(
                "A pasta do Black Desert configurada é inválida.\n\n"
                "Ela precisa conter uma pasta chamada:\n\nbin64"
            )

        pasta_bin64_bdo = obter_bin64_bdo()

        pasta_modo = os.path.join(PASTA_MODOS, nome_modo)
        if not os.path.isdir(pasta_modo):
            raise Exception(f"A pasta do modo '{nome_modo}' não foi encontrada.")

        arquivo_origem = os.path.join(pasta_modo, NOME_ARQUIVO)
        if not os.path.isfile(arquivo_origem):
            raise Exception(
                f"O modo '{nome_modo}' não possui o arquivo '{NOME_ARQUIVO}'.\n\n"
                f"Arquivo esperado:\n{arquivo_origem}"
            )

        valido, erro = validar_bin64_programa()
        if not valido:
            raise Exception(erro)

        arquivo_destino = os.path.join(pasta_bin64_bdo, NOME_ARQUIVO)

        if not permitir_alteracao_com_jogo_fechado():
            return

        aplicar_perfil_gerenciado(pasta_bin64_bdo, arquivo_origem)

        mostrar_sucesso_perfil(nome_modo)

    except PermissionError:
        messagebox.showerror(
            "BDO Mode Manager - Erro de permissão",
            "O Windows não permitiu alterar os arquivos.\n\n"
            "Possíveis causas:\n\n"
            "• O Black Desert está aberto.\n"
            "• A pasta bin64 não permite gravação.\n"
            "• Execute o programa como administrador."
        )
    except Exception as erro:
        messagebox.showerror(
            "BDO Mode Manager - Erro",
            f"Não foi possível aplicar o modo '{nome_modo}'.\n\n"
            f"Detalhes do erro:\n\n{erro}"
        )
    finally:
        atualizar_modo_instalado()


# ============================================================
# DESINSTALAR
# ============================================================

def desinstalar():
    atualizar_painel = True
    try:
        if not PASTA_BDO:
            raise Exception("A pasta do Black Desert não foi definida.")

        if not bdo_valido(PASTA_BDO):
            raise Exception("A pasta do Black Desert configurada é inválida.")

        pasta_bin64_bdo = obter_bin64_bdo()

        if not permitir_alteracao_com_jogo_fechado():
            return

        confirmar = messagebox.askyesno(
            "Aplicar perfil Original",
            "Deseja voltar ao visual original do Black Desert?\n\n"
            "O DXVK e o perfil aplicado serão removidos. "
            "O jogo voltará a usar o DirectX original. Você poderá aplicar "
            "um perfil novamente quando quiser."
        )

        if not confirmar:
            atualizar_painel = False
            return

        # Verifica novamente caso o jogo tenha aberto durante a confirmação.
        if not permitir_alteracao_com_jogo_fechado():
            return

        removidos = remover_perfil_gerenciado(pasta_bin64_bdo)

        if removidos:
            titulo = "Perfil Original aplicado com sucesso"
            mensagem = (
                "O DXVK e o perfil aplicado foram removidos.\n\n"
                "Você já pode abrir o Black Desert com o DirectX original."
            )
        else:
            titulo = "O jogo já está no modo Original"
            mensagem = (
                "Não foi encontrada uma configuração do DXVK para remover.\n\n"
                "Você já pode abrir o Black Desert."
            )

        messagebox.showinfo(titulo, mensagem)

    except PermissionError:
        messagebox.showerror(
            "BDO Mode Manager - Erro de permissão",
            "O Windows não permitiu remover os arquivos.\n\n"
            "Verifique se o Black Desert está fechado e tente novamente."
        )
    except Exception as erro:
        messagebox.showerror(
            "BDO Mode Manager - Erro",
            f"Não foi possível desinstalar.\n\nDetalhes do erro:\n\n{erro}"
        )
    finally:
        if atualizar_painel:
            atualizar_modo_instalado()


# ============================================================
# CRIAR BOTÕES DOS MODOS
# ============================================================

def criar_botoes_modos():
    for widget in frame_modos.winfo_children():
        widget.destroy()

    modos = ["Original"] + [nome for nome in listar_modos() if nome.casefold() != "original"]
    atual = identificar_modo_instalado()
    if not modos:
        tk.Label(frame_modos, text="Nenhum perfil encontrado em game_modes/.",
                 bg=COR_FUNDO, fg=COR_TEXTO_SECUNDARIO).pack(pady=12)
        return

    for nome in modos:
        ativo = nome == atual
        _, descricao = dados_visuais_perfil(nome)
        cor = COR_FUNDO_SECUNDARIO
        borda = COR_SUCESSO if ativo else COR_BORDA
        card = tk.Frame(frame_modos, bg=cor, highlightbackground=borda,
                        highlightcolor=borda, highlightthickness=1)
        card.pack(fill="x", pady=(0, 10))
        card.columnconfigure(0, weight=1)
        cabecalho = tk.Frame(card, bg=cor)
        cabecalho.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 3))
        criar_icone_perfil(cabecalho, nome, cor).pack(side="left", padx=(0, 8))
        titulo_card = tk.Label(cabecalho, text=nome_perfil_exibicao(nome), font=("Segoe UI", 13, "bold"),
                               bg=cor, fg=COR_TEXTO, anchor="w")
        titulo_card.pack(side="left", fill="x", expand=True)
        resumo = tk.Label(card, text=descricao, font=("Segoe UI", 9),
                          bg=cor, fg=COR_TEXTO_SECUNDARIO, anchor="w",
                          justify="left", wraplength=310)
        resumo.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 12))
        acao = tk.Button(card, text="✓ Ativo" if ativo else "Aplicar",
                         state="disabled" if BUSCA_EM_ANDAMENTO or not PASTA_BDO else "normal",
                         font=("Segoe UI", 10), bg=COR_BOTAO,
                         fg=COR_SUCESSO if ativo else COR_TEXTO,
                         activebackground=COR_BOTAO_ATIVO,
                         activeforeground=COR_TEXTO, relief="flat", bd=0,
                         padx=10, pady=7, cursor="hand2",
                         command=lambda modo=nome: trocar_modo(modo))
        acao.grid(row=0, column=1, rowspan=2, padx=(0, 14))
    tk.Label(frame_modos,
             text="Batata, Semi Batata e DXVK - Normal usam Vulkan.\nOriginal usa o DirectX do jogo, sem DXVK.",
             font=("Segoe UI", 9), bg=COR_FUNDO, fg=COR_TEXTO_SECUNDARIO,
             anchor="w", justify="left").pack(fill="x", pady=(0, 4))
    janela.after_idle(ajustar_altura_perfis)


def ajustar_altura_perfis():
    """Reserva espaco para quatro cards, mantendo rolagem para perfis adicionais."""
    janela.update_idletasks()
    altura_cards = frame_modos.winfo_reqheight()
    if len(listar_modos()) > 3:
        return
    altura = janela.winfo_height() + max(0, altura_cards + 8 - canvas_modos.winfo_height())
    altura = min(altura, janela.winfo_screenheight() - 80)
    if altura > janela.winfo_height():
        y = max(0, min(janela.winfo_y(), janela.winfo_screenheight() - altura - 60))
        janela.geometry(f"{janela.winfo_width()}x{altura}+{janela.winfo_x()}+{y}")

def minimizar_janela():
    # Minimiza sem recriar o estilo da janela ou perder o botão na barra.
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetParent.argtypes = [wintypes.HWND]
    user32.GetParent.restype = wintypes.HWND
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    hwnd = user32.GetParent(janela.winfo_id()) or janela.winfo_id()
    user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE


def restaurar_janela(event=None):
    if event is not None and event.widget is not janela:
        return
    try:
        if janela.state() == "normal":
            janela.after_idle(configurar_barra_de_tarefas)
    except tk.TclError:
        pass


_procedimento_janela = None
_procedimento_original = None
_hwnd_personalizado = None
_icones_nativos = []
_hwnd_atalho = None


def configurar_atalho_da_janela(hwnd):
    """Informa ao Windows como reabrir o app ao fixar sua janela."""
    global _hwnd_atalho
    if _hwnd_atalho == hwnd:
        return

    class GUID(ctypes.Structure):
        _fields_ = [("dados", ctypes.c_ubyte * 16)]

    class PROPERTYKEY(ctypes.Structure):
        _fields_ = [("fmtid", GUID), ("pid", wintypes.DWORD)]

    class PROPVARIANT(ctypes.Structure):
        _fields_ = [("vt", ctypes.c_ushort),
                    ("reservados", ctypes.c_ushort * 3),
                    ("valor", ctypes.c_void_p * 2)]

    def guid(texto):
        return GUID((ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(texto).bytes_le))

    shell32 = ctypes.WinDLL("shell32")
    shell32.SHGetPropertyStoreForWindow.argtypes = [
        wintypes.HWND, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
    shell32.SHGetPropertyStoreForWindow.restype = ctypes.c_long

    def verificar(resultado):
        if resultado < 0:
            raise OSError(resultado, "Não foi possível configurar o atalho da janela")

    interface = guid("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99")
    armazenamento = ctypes.c_void_p()
    verificar(shell32.SHGetPropertyStoreForWindow(
        hwnd, ctypes.byref(interface), ctypes.byref(armazenamento)))
    tabela = ctypes.cast(armazenamento, ctypes.POINTER(
        ctypes.POINTER(ctypes.c_void_p))).contents
    liberar = ctypes.WINFUNCTYPE(wintypes.ULONG, ctypes.c_void_p)(tabela[2])
    definir = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p,
                                ctypes.POINTER(PROPERTYKEY),
                                ctypes.POINTER(PROPVARIANT))(tabela[6])
    comando = subprocess.list2cmdline([sys.executable] if getattr(sys, "frozen", False) else [
        os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "wscript.exe"),
        os.path.join(PASTA_PROGRAMA, "launch.vbs")])
    # As propriedades de reabertura devem preceder o AppUserModel.ID.
    propriedades = [(2, comando), (3, CAMINHO_ICONE + ",0"),
                    (4, "BDO Mode Manager"), (5, "BDOModeManager.App")]
    try:
        for identificador, texto in propriedades:
            chave = PROPERTYKEY(guid("9f4c2855-9f79-4b39-a8d0-e1d42de1d5f3"), identificador)
            valor = PROPVARIANT()
            # SetValue copia o texto; o buffer permanece vivo durante a chamada.
            buffer = ctypes.create_unicode_buffer(texto)
            valor.vt = 31  # VT_LPWSTR
            valor.valor[0] = ctypes.cast(buffer, ctypes.c_void_p).value
            verificar(definir(armazenamento, ctypes.byref(chave), ctypes.byref(valor)))
    finally:
        liberar(armazenamento)
    _hwnd_atalho = hwnd


def configurar_icone_nativo(user32, hwnd):
    if not os.path.isfile(CAMINHO_ICONE):
        return
    user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR,
                                 wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.LoadImageW.restype = wintypes.HANDLE
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT,
                                   wintypes.WPARAM, wintypes.LPARAM]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    if not _icones_nativos:
        # Usa fontes maiores para evitar ampliar um bitmap de apenas 16 px.
        for tamanho in (32, 256):
            icone = user32.LoadImageW(None, CAMINHO_ICONE, 1, tamanho, tamanho, 0x0010)
            if not icone:
                raise ctypes.WinError(ctypes.get_last_error())
            _icones_nativos.append(icone)
    for tipo, icone in enumerate(_icones_nativos):
        user32.SendMessageW(hwnd, 0x0080, tipo, icone)  # WM_SETICON


def configurar_moldura_nativa(user32, hwnd):
    """Preserva as animações nativas sem desenhar a barra de título padrão."""
    global _procedimento_janela, _procedimento_original, _hwnd_personalizado
    if _hwnd_personalizado == hwnd:
        return

    resultado_tipo = ctypes.c_ssize_t
    procedimento_tipo = ctypes.WINFUNCTYPE(
        resultado_tipo, wintypes.HWND, wintypes.UINT,
        wintypes.WPARAM, wintypes.LPARAM)
    set_long = (user32.SetWindowLongPtrW if ctypes.sizeof(ctypes.c_void_p) == 8
                else user32.SetWindowLongW)
    set_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    set_long.restype = ctypes.c_ssize_t
    user32.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND,
                                      wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.CallWindowProcW.restype = resultado_tipo
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.IsIconic.restype = wintypes.BOOL

    def procedimento(hwnd_atual, mensagem, wparam, lparam):
        if mensagem == 0x8001:  # Pedido de ativação de uma segunda abertura.
            # Usa somente Win32 aqui: chamadas Tk dentro deste callback
            # podem reentrar no interpretador Tcl durante eventos nativos.
            trazer_janela_para_frente()
            return 0
        if mensagem == 0x0083:  # WM_NCCALCSIZE: toda a janela é área de conteúdo.
            return 0
        if mensagem == 0x0086 and not user32.IsIconic(hwnd_atual):  # WM_NCACTIVATE
            # A abertura de um popup muda o foco da janela principal. lParam=-1
            # preserva a ativacao sem redesenhar a moldura nativa sobre a barra Tk.
            return user32.CallWindowProcW(
                _procedimento_original, hwnd_atual, mensagem, wparam, -1)
        return user32.CallWindowProcW(
            _procedimento_original, hwnd_atual, mensagem, wparam, lparam)

    # A referência global mantém o callback vivo enquanto o Windows o utiliza.
    _procedimento_janela = procedimento_tipo(procedimento)
    ctypes.set_last_error(0)
    _procedimento_original = set_long(
        hwnd, -4, ctypes.cast(_procedimento_janela, ctypes.c_void_p).value)
    if not _procedimento_original:
        raise ctypes.WinError(ctypes.get_last_error())
    _hwnd_personalizado = hwnd

    estilo = user32.GetWindowLongW(hwnd, -16)  # GWL_STYLE
    # WS_CAPTION e WS_MINIMIZEBOX permitem ao Windows animar a transição.
    user32.SetWindowLongW(hwnd, -16, estilo | 0x00C00000 | 0x00020000)
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, wintypes.UINT]
    user32.SetWindowPos.restype = wintypes.BOOL
    user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x0037)  # FRAMECHANGED, sem mover.


def configurar_barra_de_tarefas():
    """Mantém a janela sem bordas visível na barra de tarefas do Windows."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetParent.argtypes = [wintypes.HWND]
    user32.GetParent.restype = wintypes.HWND
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = wintypes.LONG
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.LONG]
    user32.SetWindowLongW.restype = wintypes.LONG

    hwnd = user32.GetParent(janela.winfo_id()) or janela.winfo_id()
    estilo = user32.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
    # WS_EX_APPWINDOW inclui na barra; WS_EX_TOOLWINDOW exclui da barra.
    novo_estilo = (estilo | 0x00040000) & ~0x00000080
    if novo_estilo != estilo:
        ctypes.set_last_error(0)
        resultado = user32.SetWindowLongW(hwnd, -20, novo_estilo)
        if resultado == 0 and ctypes.get_last_error():
            raise ctypes.WinError(ctypes.get_last_error())
    configurar_moldura_nativa(user32, hwnd)
    configurar_icone_nativo(user32, hwnd)
    configurar_atalho_da_janela(hwnd)


def trazer_janela_para_frente():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    if _hwnd_personalizado:
        user32.ShowWindow(_hwnd_personalizado, 9)
        user32.SetForegroundWindow(_hwnd_personalizado)


def mostrar_janela():
    janela.update_idletasks()
    configurar_barra_de_tarefas()
    # O Windows registra o estilo na próxima exibição da janela.
    janela.withdraw()
    janela.after(10, janela.deiconify)


def fechar_janela():
    janela.destroy()


# ============================================================
# EFEITOS DE HOVER DOS BOTÕES DA BARRA
# ============================================================

def minimizar_entrar(event):
    botao_minimizar.config(bg=COR_HOVER_MINIMIZAR, fg="#ffffff")


def minimizar_sair(event):
    botao_minimizar.config(bg=COR_FUNDO_SECUNDARIO, fg=COR_TEXTO)


def fechar_entrar(event):
    botao_fechar.config(bg=COR_HOVER_FECHAR, fg="#ffffff")


def fechar_sair(event):
    botao_fechar.config(bg=COR_FUNDO_SECUNDARIO, fg=COR_TEXTO)


# ============================================================
# ARRASTAR JANELA
# ============================================================

posicao_x = 0
posicao_y = 0


def iniciar_movimento(event):
    global posicao_x
    global posicao_y
    posicao_x = event.x_root
    posicao_y = event.y_root


def mover_janela(event):
    global posicao_x
    global posicao_y

    deslocamento_x = event.x_root - posicao_x
    deslocamento_y = event.y_root - posicao_y

    novo_x = janela.winfo_x() + deslocamento_x
    novo_y = janela.winfo_y() + deslocamento_y

    janela.geometry(f"+{novo_x}+{novo_y}")

    posicao_x = event.x_root
    posicao_y = event.y_root


# ============================================================
# JANELA PRINCIPAL (CENTRALIZADA)
# ============================================================

shell32 = ctypes.WinDLL("shell32", use_last_error=True)
shell32.SetCurrentProcessExplicitAppUserModelID.argtypes = [wintypes.LPCWSTR]
shell32.SetCurrentProcessExplicitAppUserModelID.restype = ctypes.c_long
shell32.SetCurrentProcessExplicitAppUserModelID("BDOModeManager.App")

janela = tk.Tk()
janela.title("BDO Mode Manager")
CAMINHO_ICONE = os.path.join(PASTA_PROGRAMA, "assets", "bdo-mode-manager-spirit-outline.ico")
if os.path.isfile(CAMINHO_ICONE):
    janela.iconbitmap(default=CAMINHO_ICONE)

largura_janela = 520
altura_janela = 800

largura_tela = janela.winfo_screenwidth()
altura_tela = janela.winfo_screenheight()
altura_janela = min(altura_janela, altura_tela - 80)

pos_x = (largura_tela - largura_janela) // 2
pos_y = (altura_tela - altura_janela) // 2

janela.geometry(f"{largura_janela}x{altura_janela}+{pos_x}+{pos_y}")

janela.resizable(True, True)
janela.minsize(520, min(800, altura_tela - 80))
janela.overrideredirect(True)
janela.configure(bg=COR_FUNDO)


# ============================================================
# BARRA DE TÍTULO
# ============================================================

barra_titulo = tk.Frame(
    janela,
    bg=COR_FUNDO_SECUNDARIO,
    height=34
)
barra_titulo.pack(fill="x", side="top")
barra_titulo.pack_propagate(False)


# ============================================================
# TÍTULO DA BARRA
# ============================================================

CAMINHO_ICONE_TOPO = os.path.join(PASTA_PROGRAMA, "assets", "bdo-mode-manager-title.png")
if os.path.isfile(CAMINHO_ICONE_TOPO):
    icone_topo = tk.PhotoImage(file=CAMINHO_ICONE_TOPO)
    label_icone_barra = tk.Label(barra_titulo, image=icone_topo,
                                 bg=COR_FUNDO_SECUNDARIO, bd=0)
    label_icone_barra.pack(side="left", padx=(8, 0))
    label_icone_barra.bind("<Button-1>", iniciar_movimento)
    label_icone_barra.bind("<B1-Motion>", mover_janela)

label_titulo_barra = tk.Label(
    barra_titulo,
    text="BDO Mode Manager",
    font=("Arial", 10, "bold"),
    bg=COR_FUNDO_SECUNDARIO,
    fg=COR_TEXTO
)
label_titulo_barra.pack(side="left", padx=(10, 0))


# ============================================================
# BOTÃO FECHAR
# ============================================================

botao_fechar = tk.Button(
    barra_titulo,
    text="×",
    font=("Arial", 16),
    width=3,
    height=1,
    bg=COR_FUNDO_SECUNDARIO,
    fg=COR_TEXTO,
    activebackground=COR_HOVER_FECHAR,
    activeforeground="#ffffff",
    relief="flat",
    bd=0,
    cursor="hand2",
    command=fechar_janela
)
botao_fechar.pack(side="right", fill="y")
botao_fechar.bind("<Enter>", fechar_entrar)
botao_fechar.bind("<Leave>", fechar_sair)


# ============================================================
# BOTÃO MINIMIZAR
# ============================================================

botao_minimizar = tk.Button(
    barra_titulo,
    text="−",
    font=("Arial", 14),
    width=3,
    height=1,
    bg=COR_FUNDO_SECUNDARIO,
    fg=COR_TEXTO,
    activebackground=COR_HOVER_MINIMIZAR,
    activeforeground="#ffffff",
    relief="flat",
    bd=0,
    cursor="hand2",
    command=minimizar_janela
)
botao_minimizar.pack(side="right", fill="y")
botao_minimizar.bind("<Enter>", minimizar_entrar)
botao_minimizar.bind("<Leave>", minimizar_sair)


# ============================================================
# EVENTOS DA BARRA
# ============================================================

barra_titulo.bind("<ButtonPress-1>", iniciar_movimento)
barra_titulo.bind("<B1-Motion>", mover_janela)

label_titulo_barra.bind("<ButtonPress-1>", iniciar_movimento)
label_titulo_barra.bind("<B1-Motion>", mover_janela)

janela.bind("<Map>", restaurar_janela)


# ============================================================
# TÍTULO PRINCIPAL
# ============================================================

# Layout da interface: instalação, perfil atual, opções e remoção.
conteudo = tk.Frame(janela, bg=COR_FUNDO)
conteudo.pack(fill="both", expand=True, padx=24, pady=18)

tk.Label(conteudo, text="BDO Mode Manager", font=("Segoe UI", 20, "bold"),
         bg=COR_FUNDO, fg=COR_TEXTO, anchor="w").pack(fill="x")
tk.Label(conteudo, text="Configure o DXVK e escolha a qualidade gráfica",
         font=("Segoe UI", 10), bg=COR_FUNDO,
         fg=COR_TEXTO_SECUNDARIO, anchor="w").pack(fill="x", pady=(4, 18))

instalacao = tk.Frame(conteudo, bg=COR_FUNDO_SECUNDARIO,
                      highlightbackground=COR_BORDA, highlightthickness=1)
instalacao.pack(fill="x")
tk.Label(instalacao, text="Instalação do jogo", font=("Segoe UI", 10, "bold"),
         bg=COR_FUNDO_SECUNDARIO, fg=COR_TEXTO, anchor="w").pack(
             fill="x", padx=12, pady=(10, 8))
frame_path = tk.Frame(instalacao, bg=COR_FUNDO_SECUNDARIO)
frame_path.pack(fill="x", padx=12)
texto_path = tk.StringVar()
entrada_path = tk.Entry(frame_path, textvariable=texto_path, state="readonly",
                        font=("Segoe UI", 10), readonlybackground=COR_ENTRADA,
                        fg=COR_TEXTO, relief="flat", bd=0)
entrada_path.pack(side="left", fill="x", expand=True, ipady=8)
botao_selecionar = tk.Button(frame_path, text="Alterar pasta", command=selecionar_bdo, state="disabled",
                             font=("Segoe UI", 9), bg=COR_BOTAO, fg=COR_TEXTO,
                             activebackground=COR_BOTAO_ATIVO,
                             activeforeground=COR_TEXTO, relief="flat", bd=0,
                             padx=10, pady=7, cursor="hand2")
botao_selecionar.pack(side="right", padx=(8, 0))
status_var = tk.StringVar()
status_label = tk.Label(instalacao, textvariable=status_var, font=("Segoe UI", 9),
                        bg=COR_FUNDO_SECUNDARIO, anchor="w")
status_label.pack(fill="x", padx=12, pady=(8, 10))
loader_busca = ttk.Progressbar(instalacao, mode="indeterminate")

modo_var = tk.StringVar()
modo_label = tk.Label(conteudo, textvariable=modo_var,
                      font=("Segoe UI", 10, "bold"), bg=COR_FUNDO, anchor="w")
modo_label.pack(fill="x", pady=(18, 10))

# O rodapé fica visível mesmo quando há vários perfis.
rodape = tk.Frame(conteudo, bg=COR_FUNDO)
rodape.pack(side="bottom", fill="x", pady=(8, 0))
linha_atualizacao = tk.Frame(rodape, bg=COR_FUNDO)
linha_atualizacao.pack(fill="x")
informacoes_versao = tk.Frame(linha_atualizacao, bg=COR_FUNDO)
informacoes_versao.pack(side="left", fill="x", expand=True)
linha_versao = tk.Frame(informacoes_versao, bg=COR_FUNDO)
linha_versao.pack(fill="x")
label_versao = tk.Label(linha_versao, text=f"Versão {VERSAO_APLICATIVO}",
                        font=("Segoe UI", 9), bg=COR_FUNDO, fg=COR_TEXTO_SECUNDARIO)
label_versao.pack(side="left")
frase_versao = tk.Label(linha_versao, text="", font=("Segoe UI", 9, "bold"),
                        bg=COR_FUNDO, fg=COR_TEXTO_SECUNDARIO)
frase_versao.pack(side="left", padx=(14, 0))
easter_egg_versao = VersaoEasterEgg(label_versao, frase_versao)

atualizacao_var = tk.StringVar(value="")
tk.Label(informacoes_versao, textvariable=atualizacao_var, font=("Segoe UI", 9),
         bg=COR_FUNDO, fg=COR_TEXTO_SECUNDARIO, anchor="w", wraplength=260).pack(
             fill="x")
botao_atualizar = tk.Button(linha_atualizacao, text="Verificar atualização",
                            command=acionar_atualizacao, font=("Segoe UI", 9),
                            bg=COR_BOTAO, fg=COR_TEXTO, relief="flat", bd=0,
                            activebackground=COR_BOTAO_ATIVO, activeforeground=COR_TEXTO,
                            padx=10, pady=7, cursor="hand2")
botao_atualizar.pack(side="right", padx=(8, 0))


class Tooltip:
    def __init__(self, widget, texto):
        self.widget = widget
        self.texto = texto
        self.agendamento = None
        self.popup = None
        widget.bind("<Enter>", self.agendar, add="+")
        widget.bind("<Leave>", self.ocultar, add="+")
        widget.bind("<ButtonPress>", self.ocultar, add="+")
        widget.bind("<FocusIn>", self.agendar, add="+")
        widget.bind("<FocusOut>", self.ocultar, add="+")
        widget.bind("<Destroy>", self.ocultar, add="+")

    def agendar(self, event=None):
        self.ocultar()
        self.agendamento = self.widget.after(500, self.mostrar)

    def mostrar(self):
        self.agendamento = None
        self.popup = tk.Toplevel(self.widget, bg=COR_FUNDO_SECUNDARIO)
        self.popup.attributes("-alpha", 0.0)
        self.popup.withdraw()
        self.popup.overrideredirect(True)
        tk.Label(self.popup, text=self.texto, justify="left", wraplength=310,
                 font=("Segoe UI", 9), bg=COR_FUNDO_SECUNDARIO, fg=COR_TEXTO,
                 padx=12, pady=10, relief="solid", bd=1).pack()
        self.popup.update_idletasks()
        x = max(0, min(self.widget.winfo_rootx(),
                       self.widget.winfo_screenwidth() - self.popup.winfo_reqwidth()))
        y = max(0, self.widget.winfo_rooty() - self.popup.winfo_reqheight() - 8)
        self.popup.geometry(f"+{x}+{y}")
        self.popup.deiconify()
        self.popup.update_idletasks()
        self.popup.attributes("-alpha", 1.0)

    def ocultar(self, event=None):
        if self.agendamento is not None:
            self.widget.after_cancel(self.agendamento)
            self.agendamento = None
        if self.popup is not None:
            self.popup.destroy()
            self.popup = None



# Lista rolável para acomodar perfis personalizados.
lista = tk.Frame(conteudo, bg=COR_FUNDO)
lista.pack(fill="both", expand=True)
canvas_modos = tk.Canvas(lista, bg=COR_FUNDO, highlightthickness=0)
scroll_modos = tk.Scrollbar(lista, orient="vertical", command=canvas_modos.yview)
def atualizar_barra_perfis(inicio, fim):
    scroll_modos.set(inicio, fim)
    precisa_rolagem = float(inicio) > 0.0 or float(fim) < 1.0
    if precisa_rolagem and not scroll_modos.winfo_manager():
        scroll_modos.pack(side="right", fill="y", before=canvas_modos)
    elif not precisa_rolagem and scroll_modos.winfo_manager():
        scroll_modos.pack_forget()


canvas_modos.configure(yscrollcommand=atualizar_barra_perfis)
canvas_modos.pack(side="left", fill="both", expand=True)
frame_modos = tk.Frame(canvas_modos, bg=COR_FUNDO)
janela_modos = canvas_modos.create_window((0, 0), window=frame_modos, anchor="nw")
frame_modos.bind("<Configure>", lambda event: canvas_modos.configure(
    scrollregion=canvas_modos.bbox("all")))
canvas_modos.bind("<Configure>", lambda event: canvas_modos.itemconfigure(
    janela_modos, width=event.width))
def rolar_perfis(event):
    if scroll_modos.winfo_manager():
        canvas_modos.yview_scroll(int(-event.delta / 120), "units")
janela.bind("<MouseWheel>", rolar_perfis)

# INICIA PROGRAMA
# ============================================================

def executar_busca_bdo(resultados):
    """Somente I/O em segundo plano; widgets são atualizados pela thread Tk."""
    try:
        pasta = carregar_pasta_bdo_salva()
        if not bdo_valido(pasta):
            pasta = procurar_bdo()
        resultados.put((pasta, False))
    except Exception:
        resultados.put(("", True))


def concluir_busca_bdo(pasta, falhou=False):
    global PASTA_BDO, BUSCA_EM_ANDAMENTO
    BUSCA_EM_ANDAMENTO = False
    PASTA_BDO = pasta
    loader_busca.stop()
    loader_busca.pack_forget()
    botao_selecionar.config(state="normal")
    if pasta:
        salvar_pasta_bdo(pasta)
    atualizar_status()
    if not pasta:
        status_var.set("Não foi possível concluir a busca. Selecione a pasta do jogo."
                       if falhou else "BDO não encontrado. Clique em Alterar pasta para selecionar.")
    criar_botoes_modos()
    atualizar_modo_instalado()


def acompanhar_busca_bdo(resultados, limite):
    try:
        pasta, falhou = resultados.get_nowait()
    except queue.Empty:
        if time.monotonic() >= limite:
            # Um disco indisponível pode bloquear uma chamada de I/O. Não bloqueia a UI.
            concluir_busca_bdo("", True)
            return
        janela.after(100, acompanhar_busca_bdo, resultados, limite)
        return
    concluir_busca_bdo(pasta, falhou)


def iniciar_busca_bdo():
    global BUSCA_EM_ANDAMENTO
    BUSCA_EM_ANDAMENTO = True
    botao_selecionar.config(state="disabled")
    status_var.set("Localizando a instalação do Black Desert…")
    status_label.config(fg=COR_TEXTO_SECUNDARIO)
    modo_var.set("Aguardando a localização do jogo…")
    criar_botoes_modos()
    loader_busca.pack(fill="x", padx=12, pady=(0, 10))
    loader_busca.start(15)
    resultados = queue.Queue()
    threading.Thread(target=executar_busca_bdo, args=(resultados,), daemon=True).start()
    acompanhar_busca_bdo(resultados, time.monotonic() + 12)


def inicializar_bdo():
    # Validar somente o caminho salvo não exige uma nova varredura dos discos.
    pasta = carregar_pasta_bdo_salva()
    if pasta and bdo_valido(pasta):
        concluir_busca_bdo(pasta)
    else:
        iniciar_busca_bdo()

janela.after(0, mostrar_janela)
janela.after(20, inicializar_bdo)
janela.after(1500, verificar_atualizacao_automatica)
janela.mainloop()
