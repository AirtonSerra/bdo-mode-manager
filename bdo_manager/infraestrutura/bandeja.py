"""Ícone do app na bandeja do Windows, ao lado do relógio."""

import ctypes
from ctypes import wintypes

from ..dominio.textos import tr

MENSAGEM_BANDEJA = 0x8002  # WM_APP + 2; WM_APP + 1 é MENSAGEM_ATIVAR.
ABRIR, FECHAR = 1, 2
_ADICIONAR, _REMOVER = 0, 2
_CLIQUE, _CLIQUE_DIREITO = 0x0202, 0x0205


class _DadosIcone(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128), ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD), ("szInfo", wintypes.WCHAR * 256),
        ("uVersion", wintypes.UINT), ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD), ("guidItem", ctypes.c_ubyte * 16),
        ("hBalloonIcon", wintypes.HICON)]


class _Identificador(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
                ("guidItem", ctypes.c_ubyte * 16)]


class IconeBandeja:
    """Somente Win32: os métodos rodam dentro do procedimento da janela."""

    def __init__(self):
        self.visivel = False
        self._dados = None
        self._user32 = user32 = ctypes.WinDLL("user32")
        shell32 = ctypes.WinDLL("shell32")
        self._notificar, self._localizar = shell32.Shell_NotifyIconW, shell32.Shell_NotifyIconGetRect
        for funcao, argumentos, retorno in (
                (self._notificar, [wintypes.DWORD, ctypes.POINTER(_DadosIcone)], wintypes.BOOL),
                (self._localizar, [ctypes.POINTER(_Identificador), ctypes.POINTER(wintypes.RECT)],
                 ctypes.c_long),
                (user32.FindWindowW, [wintypes.LPCWSTR, wintypes.LPCWSTR], wintypes.HWND),
                (user32.FindWindowExW, [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR,
                                        wintypes.LPCWSTR], wintypes.HWND),
                (user32.GetWindowRect, [wintypes.HWND, ctypes.POINTER(wintypes.RECT)], wintypes.BOOL),
                (user32.RegisterWindowMessageW, [wintypes.LPCWSTR], wintypes.UINT),
                (user32.GetCursorPos, [ctypes.POINTER(wintypes.POINT)], wintypes.BOOL),
                (user32.CreatePopupMenu, [], wintypes.HMENU),
                (user32.AppendMenuW, [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t,
                                      wintypes.LPCWSTR], wintypes.BOOL),
                (user32.TrackPopupMenu, [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
                                         ctypes.c_int, wintypes.HWND, ctypes.c_void_p], ctypes.c_int),
                (user32.DestroyMenu, [wintypes.HMENU], wintypes.BOOL),
                (user32.SetForegroundWindow, [wintypes.HWND], wintypes.BOOL),
                (user32.PostMessageW, [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                                       wintypes.LPARAM], wintypes.BOOL)):
            funcao.argtypes, funcao.restype = argumentos, retorno
        # O Explorer avisa com esta mensagem quando reinicia e perde os ícones.
        self._barra_recriada = user32.RegisterWindowMessageW("TaskbarCreated")

    def mostrar(self, hwnd, icone):
        # NIF_MESSAGE, NIF_ICON e NIF_TIP.
        self._dados = _DadosIcone(cbSize=ctypes.sizeof(_DadosIcone), hWnd=hwnd, uID=1, uFlags=7,
                                  uCallbackMessage=MENSAGEM_BANDEJA, hIcon=icone,
                                  szTip="BDO Mode Manager")
        self.visivel = bool(self._notificar(_ADICIONAR, ctypes.byref(self._dados)))
        return self.visivel

    def posicao(self):
        """Centro do ícone na tela; se o Windows não souber, o centro da bandeja, ou None."""
        area = wintypes.RECT()
        alvo = _Identificador(cbSize=ctypes.sizeof(_Identificador), hWnd=self._dados.hWnd, uID=1)
        if self._localizar(ctypes.byref(alvo), ctypes.byref(area)) or area.right <= area.left:
            barra = self._user32.FindWindowW("Shell_TrayWnd", None)
            bandeja = barra and self._user32.FindWindowExW(barra, None, "TrayNotifyWnd", None)
            if not bandeja or not self._user32.GetWindowRect(bandeja, ctypes.byref(area)):
                return None
        return (area.left + area.right) // 2, (area.top + area.bottom) // 2

    def remover(self):
        if self.visivel:
            self.visivel = False
            self._notificar(_REMOVER, ctypes.byref(self._dados))

    def tratar(self, mensagem, evento):
        """Retorna ABRIR ou FECHAR quando o usuário pede uma dessas ações."""
        if mensagem == self._barra_recriada and self.visivel:
            self._notificar(_ADICIONAR, ctypes.byref(self._dados))
        elif mensagem == MENSAGEM_BANDEJA and self.visivel:
            if evento == _CLIQUE:
                return ABRIR
            if evento == _CLIQUE_DIREITO:
                return self._escolher_no_menu()
        return None

    def _escolher_no_menu(self):
        user32, hwnd = self._user32, self._dados.hWnd
        ponto = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(ponto))
        menu = user32.CreatePopupMenu()
        try:
            user32.AppendMenuW(menu, 0, ABRIR, tr("Abrir"))
            user32.AppendMenuW(menu, 0, FECHAR, tr("Fechar"))
            # Sem o primeiro plano, o menu não some ao clicar fora dele.
            user32.SetForegroundWindow(hwnd)
            escolha = user32.TrackPopupMenu(menu, 0x0182, ponto.x, ponto.y, 0, hwnd, None)
            user32.PostMessageW(hwnd, 0, 0, 0)
        finally:
            user32.DestroyMenu(menu)
        return escolha or None
