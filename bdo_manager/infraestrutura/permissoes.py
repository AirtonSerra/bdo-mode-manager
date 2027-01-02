"""Permissões de arquivos do Windows, para o que é criado como administrador continuar acessível a todos."""

import ctypes
from ctypes import wintypes
from pathlib import Path
import secrets

_ARQUIVO = 1  # SE_FILE_OBJECT
_DACL = 4  # DACL_SECURITY_INFORMATION


def criar_pasta(destino, prefixo):
    """Cria uma pasta de nome único que herda as permissões de `destino`.

    `tempfile.mkdtemp` não serve aqui: no Windows ele restringe a pasta a quem a criou, e os
    arquivos movidos de dentro dela levam essa restrição junto.
    """
    pasta = Path(destino) / f"{prefixo}{secrets.token_hex(8)}"
    pasta.mkdir()
    return pasta


def ler(caminho):
    """Lista de acesso do arquivo, no formato de texto do Windows (SDDL)."""
    advapi32 = ctypes.WinDLL("advapi32")
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32.GetNamedSecurityInfoW.argtypes = [
        wintypes.LPCWSTR, ctypes.c_int, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
        ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    advapi32.GetNamedSecurityInfoW.restype = wintypes.DWORD
    converter = advapi32.ConvertSecurityDescriptorToStringSecurityDescriptorW
    converter.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
                          ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
    converter.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    descritor, texto = ctypes.c_void_p(), ctypes.c_void_p()
    erro = advapi32.GetNamedSecurityInfoW(str(caminho), _ARQUIVO, _DACL, None, None, None, None,
                                          ctypes.byref(descritor))
    if erro:
        raise ctypes.WinError(erro)
    try:
        if not converter(descritor, 1, _DACL, ctypes.byref(texto), None):
            raise OSError("Não foi possível ler as permissões do arquivo.")
        return ctypes.wstring_at(texto)
    finally:
        kernel32.LocalFree(texto)
        kernel32.LocalFree(descritor)


def iguais_as_da_pasta(arquivos, pasta):
    """Compara com um arquivo recém-criado em `pasta`, que recebe as permissões normais dela."""
    modelo = Path(pasta) / f"{secrets.token_hex(8)}.tmp"
    modelo.touch(exist_ok=False)
    try:
        esperadas = ler(modelo)
    finally:
        modelo.unlink()
    return all(ler(arquivo) == esperadas for arquivo in arquivos)
