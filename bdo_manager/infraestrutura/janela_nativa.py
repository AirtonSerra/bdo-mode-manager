"""Comportamento Win32 da janela sem bordas: animações, barra de tarefas e ícones."""

import ctypes
from ctypes import wintypes
import os

from .animacao_bandeja import AnimacaoBandeja
from .atalho_janela import configurar_atalho
from .bandeja import ABRIR, FECHAR, IconeBandeja
from .instancia_unica import MENSAGEM_ATIVAR

GWL_WNDPROC, GWL_STYLE, GWL_EXSTYLE = -4, -16, -20
SW_HIDE, SW_MINIMIZE, SW_RESTORE = 0, 6, 9
WM_DESTROY, WM_CLOSE, WM_SYSCOMMAND, SC_MINIMIZE = 0x0002, 0x0010, 0x0112, 0xF020
WM_TIMER = 0x0113
# Tempo para o Tk pintar a janela reaberta, ainda coberta pela imagem da animação.
TEMPO_PINTURA_MS, TEMPORIZADOR_PINTURA = 120, 0xBD0


class JanelaNativa:
    def __init__(self, id_tk, icone, comando, usar_bandeja=lambda: False):
        self._id_tk, self._icone, self._comando = id_tk, icone, comando
        self._usar_bandeja, self._bandeja = usar_bandeja, IconeBandeja()
        self._animacao = AnimacaoBandeja()
        self.hwnd = None
        self._procedimento = self._procedimento_original = None
        self._icones = []
        self._hwnd_atalho = None
        self._user32 = self._carregar_user32()

    @staticmethod
    def _carregar_user32():
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        set_long_ptr = (user32.SetWindowLongPtrW if ctypes.sizeof(ctypes.c_void_p) == 8
                        else user32.SetWindowLongW)
        mensagem = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        # SetWindowLongPtrW por último: em 32 bits é a mesma função que SetWindowLongW.
        for funcao, argumentos, retorno in (
                (user32.GetParent, [wintypes.HWND], wintypes.HWND),
                (user32.ShowWindow, [wintypes.HWND, ctypes.c_int], wintypes.BOOL),
                (user32.SetForegroundWindow, [wintypes.HWND], wintypes.BOOL),
                (user32.IsIconic, [wintypes.HWND], wintypes.BOOL),
                (user32.SetTimer, [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p],
                 ctypes.c_size_t),
                (user32.KillTimer, [wintypes.HWND, ctypes.c_size_t], wintypes.BOOL),
                (user32.GetWindow, [wintypes.HWND, wintypes.UINT], wintypes.HWND),
                (user32.PostMessageW, mensagem, wintypes.BOOL),
                (user32.GetWindowLongW, [wintypes.HWND, ctypes.c_int], wintypes.LONG),
                (user32.SetWindowLongW, [wintypes.HWND, ctypes.c_int, wintypes.LONG], wintypes.LONG),
                (user32.CallWindowProcW, [ctypes.c_void_p, *mensagem], ctypes.c_ssize_t),
                (user32.SendMessageW, mensagem, ctypes.c_ssize_t),
                (user32.LoadImageW, [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                     ctypes.c_int, ctypes.c_int, wintypes.UINT], wintypes.HANDLE),
                (user32.SetWindowPos, [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                       ctypes.c_int, ctypes.c_int, wintypes.UINT], wintypes.BOOL),
                (user32.SetLayeredWindowAttributes, [wintypes.HWND, wintypes.COLORREF,
                                                     ctypes.c_ubyte, wintypes.DWORD], wintypes.BOOL),
                (set_long_ptr, [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t], ctypes.c_ssize_t)):
            funcao.argtypes, funcao.restype = argumentos, retorno
        return user32

    def _hwnd_atual(self):
        return self._user32.GetParent(self._id_tk) or self._id_tk

    def configurar(self):
        """Mantém a janela sem bordas visível na barra de tarefas. Pode ser repetido."""
        hwnd = self._hwnd_atual()
        estilo = self._user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        # WS_EX_APPWINDOW inclui na barra; WS_EX_TOOLWINDOW exclui da barra.
        novo_estilo = (estilo | 0x00040000) & ~0x00000080
        if novo_estilo != estilo:
            ctypes.set_last_error(0)
            resultado = self._user32.SetWindowLongW(hwnd, GWL_EXSTYLE, novo_estilo)
            if resultado == 0 and ctypes.get_last_error():
                raise ctypes.WinError(ctypes.get_last_error())
        self._configurar_moldura(hwnd)
        self._configurar_icones(hwnd)
        if self._hwnd_atalho != hwnd:
            configurar_atalho(hwnd, self._comando, self._icone)
            self._hwnd_atalho = hwnd

    def minimizar(self):
        if not self._esconder_na_bandeja():
            # Minimiza sem recriar o estilo da janela ou perder o botão na barra.
            self._user32.ShowWindow(self._hwnd_atual(), SW_MINIMIZE)

    def _esconder_na_bandeja(self):
        """Só esconde a janela se o ícone existir: sem ele, não haveria como reabri-la."""
        if not self._usar_bandeja() or not self._icones:
            return False
        if self._user32.GetWindow(self.hwnd, 6) not in (None, self.hwnd):  # GW_ENABLEDPOPUP
            return False  # Há uma mensagem aberta, que ficaria sozinha na tela.
        if not self._bandeja.visivel and not self._bandeja.mostrar(self.hwnd, self._icones[0]):
            return False
        self._user32.KillTimer(self.hwnd, TEMPORIZADOR_PINTURA)
        self._animacao.recolher(self.hwnd, self._bandeja.posicao(),
                                lambda: self._user32.ShowWindow(self.hwnd, SW_HIDE))
        return True

    def reexibir(self):
        """Traz a janela de volta se ela estiver minimizada ou na bandeja."""
        if self._bandeja.visivel or self._user32.IsIconic(self.hwnd):
            self.trazer_para_frente()

    def trazer_para_frente(self):
        if self.hwnd:
            if self._bandeja.visivel:
                self._animacao.expandir(self._bandeja.posicao())
                self._user32.SetTimer(self.hwnd, TEMPORIZADOR_PINTURA, TEMPO_PINTURA_MS, None)
            self._user32.ShowWindow(self.hwnd, SW_RESTORE)
            self._user32.SetForegroundWindow(self.hwnd)
            self._bandeja.remover()

    def tornar_opaca(self):
        """Usa somente Win32: pode ser chamada fora da thread do Tk."""
        self._user32.SetLayeredWindowAttributes(self.hwnd, 0, 255, 2)  # LWA_ALPHA

    def _configurar_icones(self, hwnd):
        if not os.path.isfile(self._icone):
            return
        if not self._icones:
            # Usa fontes maiores para evitar ampliar um bitmap de apenas 16 px.
            for tamanho in (32, 256):
                icone = self._user32.LoadImageW(None, self._icone, 1, tamanho, tamanho, 0x0010)
                if not icone:
                    raise ctypes.WinError(ctypes.get_last_error())
                self._icones.append(icone)
        for tipo, icone in enumerate(self._icones):
            self._user32.SendMessageW(hwnd, 0x0080, tipo, icone)  # WM_SETICON

    def _configurar_moldura(self, hwnd):
        """Preserva as animações nativas sem desenhar a barra de título padrão."""
        if self.hwnd == hwnd:
            return
        user32 = self._user32
        tipo = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT,
                                  wintypes.WPARAM, wintypes.LPARAM)
        # O atributo mantém o callback vivo enquanto o Windows o utiliza.
        self._procedimento = tipo(self._tratar_mensagem)
        set_long_ptr = (user32.SetWindowLongPtrW if ctypes.sizeof(ctypes.c_void_p) == 8
                        else user32.SetWindowLongW)
        ctypes.set_last_error(0)
        self._procedimento_original = set_long_ptr(
            hwnd, GWL_WNDPROC, ctypes.cast(self._procedimento, ctypes.c_void_p).value)
        if not self._procedimento_original:
            raise ctypes.WinError(ctypes.get_last_error())
        self.hwnd = hwnd
        estilo = user32.GetWindowLongW(hwnd, GWL_STYLE)
        # WS_CAPTION e WS_MINIMIZEBOX permitem ao Windows animar a transição.
        user32.SetWindowLongW(hwnd, GWL_STYLE, estilo | 0x00C00000 | 0x00020000)
        user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x0037)  # FRAMECHANGED, sem mover.

    def _tratar_mensagem(self, hwnd, mensagem, wparam, lparam):
        # Somente Win32 aqui: chamadas Tk neste callback podem reentrar no interpretador Tcl.
        if mensagem == MENSAGEM_ATIVAR:  # Pedido de uma segunda abertura.
            self.trazer_para_frente()
            return 0
        if mensagem == WM_SYSCOMMAND and wparam & 0xFFF0 == SC_MINIMIZE:  # Clique na barra de tarefas.
            if self._esconder_na_bandeja():
                return 0
        if mensagem == WM_TIMER and wparam == TEMPORIZADOR_PINTURA:
            self._user32.KillTimer(hwnd, TEMPORIZADOR_PINTURA)
            self._animacao.encerrar()
            return 0
        if mensagem == WM_DESTROY:
            self._animacao.encerrar()
            self._bandeja.remover()
        pedido = self._bandeja.tratar(mensagem, lparam)
        if pedido == ABRIR:
            self.trazer_para_frente()
        elif pedido == FECHAR:
            self._user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)  # O Tk fecha o app fora deste callback.
        if mensagem == 0x0083:  # WM_NCCALCSIZE: toda a janela é área de conteúdo.
            return 0
        if mensagem == 0x0086 and not self._user32.IsIconic(hwnd):  # WM_NCACTIVATE
            # A abertura de um popup muda o foco. lParam=-1 preserva a ativação sem
            # redesenhar a moldura nativa sobre a barra Tk.
            lparam = -1
        return self._user32.CallWindowProcW(
            self._procedimento_original, hwnd, mensagem, wparam, lparam)
