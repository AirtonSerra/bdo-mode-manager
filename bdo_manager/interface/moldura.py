"""Cantos e borda das janelas no Windows 11."""

import ctypes
from ctypes import wintypes

from .paletas import rgb


def arredondar_janela(widget, cor_borda):
    """Cantos e borda do Windows 11. Retorna False quando o sistema não oferece o recurso."""
    user32, dwmapi = ctypes.WinDLL("user32"), ctypes.WinDLL("dwmapi")
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    dwmapi.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD,
                                             ctypes.c_void_p, wintypes.DWORD]
    dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long
    hwnd = user32.GetAncestor(widget.winfo_id(), 2)  # GA_ROOT
    vermelho, verde, azul = rgb(cor_borda)
    # DWMWA_WINDOW_CORNER_PREFERENCE = DWMWCP_ROUND; DWMWA_BORDER_COLOR = COLORREF.
    resultados = []
    for atributo, valor in ((33, 2), (34, vermelho | verde << 8 | azul << 16)):
        dado = wintypes.DWORD(valor)
        resultados.append(dwmapi.DwmSetWindowAttribute(hwnd, atributo, ctypes.byref(dado), 4))
    return all(resultado == 0 for resultado in resultados)
