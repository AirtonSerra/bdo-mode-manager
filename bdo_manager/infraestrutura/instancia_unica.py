"""Uma única janela do app por sessão do Windows."""

import ctypes
from ctypes import wintypes
import time

# Repetido em AppMutex, no instalador.
NOME_MUTEX = "Local\\BDOModeManager.SingleInstance"
MENSAGEM_ATIVAR = 0x8001


def adquirir_instancia_unica(nome=NOME_MUTEX):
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
            user32.PostMessageW(hwnd, MENSAGEM_ATIVAR, 0, 0)
            user32.SetForegroundWindow(hwnd)
            return True
        time.sleep(0.1)
    return False
