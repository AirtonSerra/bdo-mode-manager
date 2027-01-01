"""Consulta de processos do Windows."""

import ctypes
from ctypes import wintypes


def listar_processos():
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
